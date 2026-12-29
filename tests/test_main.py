import pytest
from fastapi.testclient import TestClient

from main import app
from room import Message, Room

client = TestClient(app)


def test_home_page():
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "text/html"
    assert "<h1>Standalone Chat</h1>" in response.text


def test_missing_route_returns_404():
    response = client.get("/missing")

    assert response.status_code == 404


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
