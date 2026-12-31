import json
import logging
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from main import app
from room import Message, Room

client = TestClient(app)


def test_request_diagnostics(room, caplog):
    headers = {
        "Authorization": "Bearer probe-auth",
        "Cookie": "sid=probe-cookie",
        "X-Request-ID": "probe-caller",
    }
    seen = set()
    caplog.set_level(logging.INFO, logger="uvicorn.chat")
    for method, path, body, status, operation in [
        ("POST", "/message/send/", {"message": "probe-message"}, 201, "send"),
        ("POST", "/message/send/", {"extra": "probe-body"}, 422, "send"),
        ("GET", "/message/fetch-new/", None, 200, "poll"),
        ("GET", "/message/fetch-new/?after=probe-query", None, 400, "poll"),
        ("GET", "/probe-path", None, 404, "other"),
    ]:
        caplog.clear()
        response = client.request(method, path, headers=headers, json=body)
        assert response.status_code == status
        request_id = response.headers["x-request-id"]
        assert UUID(request_id).version == 4
        assert request_id not in seen
        seen.add(request_id)
        events = [json.loads(r.message) for r in caplog.records if r.name == "uvicorn.chat"]
        assert events == [{"request_id": request_id, "operation": operation, "status": status}]
        assert "probe-" not in caplog.text


def test_home_page():
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "text/html"
    assert "<h1>Standalone Chat</h1>" in response.text


def test_missing_route_returns_404():
    response = client.get("/missing")

    assert response.status_code == 404


def test_home_has_accessible_send_form():
    page = client.get("/").text
    assert '<form' in page
    assert '<label for="message">' in page
    assert '<textarea id="message"' in page
    assert '<button type="submit">' in page
    assert 'role="status"' in page


@pytest.fixture
def room():
    original = app.state.room
    app.state.room = Room()
    try:
        yield app.state.room
    finally:
        app.state.room = original


def assert_reply(response, status, body):
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == body


@pytest.mark.parametrize("text", ["x", " e\u0301\t", "😀" * 500])
def test_shared_room_preserves_each_send(room, text):
    for number, sender in enumerate((client, TestClient(app)), 1):
        reply = sender.post("/message/send/", json={"message": text})
        assert_reply(reply, 201, {"message_id": number})
        assert type(reply.json()["message_id"]) is int
    assert room.snapshot() == (Message(1, text), Message(2, text))


@pytest.mark.parametrize("request_args,status,error", [
    ({"content": "Hi", "headers": {"Content-Type": "text/plain"}}, 415, "unsupported_media_type"),
    *[({"content": raw, "headers": {"Content-Type": "application/json"}}, 400, "invalid_json")
      for raw in (b"", b'{"message":', b"\xff", b'{"message":NaN}')],
    *[({"json": value}, 422, "invalid_message") for value in (
        [], {}, {"message": "Hi", "extra": True}, {"message": None},
        {"message": 7}, {"message": ""}, {"message": "\t\u2003"}, {"message": " " * 501},
    )],
    *[({"content": raw, "headers": {"Content-Type": "application/json"}}, 422, "invalid_message")
      for raw in (rb'{"message":"\ud800"}', b'{"message":"a","message":"b"}')],
    *[({"json": {"message": value}}, 422, "message_too_long")
      for value in ("😀" * 500 + "x", "a" * 500 + " ")],
])
def test_rejection_preserves_full_room_and_next_id(room, request_args, status, error):
    for number in range(100):
        room.append(str(number))
    before = room.snapshot()
    assert_reply(client.post("/message/send/", **request_args), status, {"error": error})
    assert room.snapshot() == before
    reply = client.post("/message/send/", json={"message": "next"})
    assert_reply(reply, 201, {"message_id": 101})
    assert room.snapshot() == before[1:] + (Message(101, "next"),)


POLL = "/message/fetch-new/"


def test_home_has_room_and_poll_controls():
    page = client.get("/").text
    assert 'href="/?mode=live"' in page
    assert 'id="poll-controls"' in page
    assert '<ol id="messages"' in page
    assert '<label for="interval">' in page
    assert '<option value="2000" selected>' in page
    assert 'id="poll-status" role="status"' in page
    assert 'id="recover"' in page


def check_poll(reader, after, expected, latest):
    response = reader.get(POLL, params={} if after is None else {"after": after})
    records = [{"message_id": number, "message": text} for number, text in expected]
    assert_reply(response, 200, {"messages": records, "next_after": latest})
    body = response.json()
    assert type(body["next_after"]) is int
    assert all(type(record["message_id"]) is int for record in body["messages"])
    return body["next_after"]


def test_empty_room(room):
    check_poll(client, None, [], 0)
    check_poll(client, 0, [], 0)
    assert_reply(client.get(POLL + "?after=1"), 409, {"error": "future_cursor"})


def test_independent_readers(room):
    with TestClient(app) as other:
        a = check_poll(client, None, [], 0)
        b = check_poll(other, None, [], 0)
        text = " Hi 😀 "
        assert_reply(client.post("/message/send/", json={"message": text}), 201, {"message_id": 1})
        b = check_poll(other, b, [(1, text)], 1)
        assert_reply(other.post("/message/send/", json={"message": text}), 201, {"message_id": 2})
        both = [(1, text), (2, text)]
        a = check_poll(client, a, both, 2)
        check_poll(client, 0, both, 2)
        check_poll(client, a, [], 2)
        check_poll(other, b, [(2, text)], 2)


@pytest.mark.parametrize("query", [
    "after", "after=", "after=-1", "after=01", "after=1.0", "after=%201",
    "after=١", "other=1", "after=0&other=1", "after=2&after=2",
])
def test_invalid_cursor(room, query):
    assert_reply(client.get(POLL + "?" + query), 400, {"error": "invalid_cursor"})
    assert room.snapshot() == ()
    assert room.append("first") == 1


def test_large_future_cursor(room):
    response = client.get(POLL + "?after=" + "9" * 5000)
    assert_reply(response, 409, {"error": "future_cursor"})


def test_first_eviction_and_recovery(room):
    entries = [(i, f"M{i}") for i in range(1, 102)]
    for _, text in entries[:-1]:
        room.append(text)
    check_poll(client, 0, entries[:-1], 100)
    room.append("M101")
    before = room.snapshot()
    assert_reply(client.get(POLL + "?after=0"), 410, {"error": "expired_cursor"})
    check_poll(client, 1, entries[1:], 101)
    check_poll(client, 100, entries[-1:], 101)
    check_poll(client, 101, [], 101)
    check_poll(client, None, entries[1:], 101)
    assert room.snapshot() == before
    assert_reply(client.post("/message/send/", json={"message": "next"}), 201, {"message_id": 102})


def test_append_during_poll_does_not_skip_a_message(room, monkeypatch):
    room.append("M1")
    snapshot = room.snapshot

    def append_after_capture():
        records = snapshot()
        room.append("M2")
        return records

    with monkeypatch.context() as patch:
        patch.setattr(room, "snapshot", append_after_capture)
        position = check_poll(client, 0, [(1, "M1")], 1)
    check_poll(client, position, [(2, "M2")], 2)
