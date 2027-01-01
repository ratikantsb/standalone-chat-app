import logging
import sqlite3
from contextlib import closing

import pytest
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from accounts import app

ORIGIN = "http://127.0.0.1:8000"
PASSWORD = "synthetic-secret-024"


def test_registration_and_conflict(database, caplog):
    caplog.set_level(logging.INFO)
    headers = {"Origin": ORIGIN, "Authorization": "Bearer marker024", "Cookie": "sid=cookie024"}
    with TestClient(app, headers=headers) as client:
        responses = [
            client.post("/accounts", json={"handle": name, "password": PASSWORD})
            for name in ("Alice", "Bob")
        ]
        conflict = client.post("/accounts", json={"handle": "ALICE", "password": PASSWORD + "x"})
        assert conflict.status_code == 409 and conflict.json() == {"detail": "handle_taken"}
        invalid = client.post("/accounts", json={"handle": "!", "password": PASSWORD})
        assert invalid.status_code == 422
    with closing(sqlite3.connect(database)) as db:
        rows = db.execute("SELECT account_id, handle, password_hash FROM accounts ORDER BY handle").fetchall()
    assert [row[1] for row in rows] == ["alice", "bob"]
    assert rows[0][2] != rows[1][2]
    verifier = PasswordHasher()
    for response, (account_id, _, encoded) in zip(responses, rows, strict=True):
        assert response.status_code == 201 and response.json() == {"account_id": account_id}
        assert encoded.startswith("$argon2id$") and verifier.verify(encoded, PASSWORD)
        with pytest.raises(VerifyMismatchError):
            verifier.verify(encoded, PASSWORD + "x")
    assert PASSWORD.encode() not in database.read_bytes()
    assert caplog.records
    output = caplog.text + "".join(r.text for r in [*responses, conflict, invalid])
    for marker in (PASSWORD, "marker024", "cookie024", "$argon2id$"):
        assert marker not in output


@pytest.mark.parametrize("origins", [[], ["null"], ["https://example.org"], [ORIGIN, ORIGIN]])
def test_registration_requires_one_local_origin(origins):
    with TestClient(app) as client:
        response = client.post("/accounts", headers=[("Origin", o) for o in origins],
                               json={"handle": "alice", "password": PASSWORD})
        assert response.status_code == 403


def test_registration_input_limits():
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        assert client.post("/accounts", data={"handle": "alice"}).status_code == 415
        for body, status in [
            (b"x" * 4097, 413), (b"x" * 4096, 422), (b"\xff", 422),
            (b'{"handle":"one","handle":"two","password":"duplicate-input"}', 422),
        ]:
            response = client.post("/accounts", content=body, headers={"Content-Type": "application/json"})
            assert response.status_code == status
        for value in (None, 123, " " * 20, "a" * 14, "a" * 129):
            response = client.post("/accounts", json={"handle": "alice", "password": value})
            assert response.status_code == 422 and response.json() == {"detail": "invalid_input"}
        for length in (15, 128):
            data = {"handle": f"user{length}", "password": "é" * length}
            assert client.post("/accounts", json=data).status_code == 201


def test_registration_store_failure(monkeypatch):
    def unavailable(*args):
        raise sqlite3.OperationalError("private diagnostic")

    monkeypatch.setattr("accounts.create_account", unavailable)
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        response = client.post("/accounts", json={"handle": "alice", "password": PASSWORD})
        assert response.status_code == 503
        assert response.json() == {"detail": "registration_unavailable"}


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch):
    path = tmp_path / "accounts.sqlite3"
    monkeypatch.setattr("accounts.DATABASE", path)
    return path


def test_startup_creates_empty_store(database):
    with TestClient(app) as client:
        assert client.post("/accounts").status_code == 403
        assert database.is_file()
        with closing(sqlite3.connect(database)) as db:
            assert db.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall() == [
                ("accounts",)
            ]
            assert db.execute("SELECT count(*) FROM accounts").fetchone() == (0,)


def test_account_landing_ignores_room_mode():
    with TestClient(app) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert page.headers["content-type"].startswith("text/html")
        assert "<h1>Local accounts</h1>" in page.text
        assert client.get("/?mode=live").text == page.text
        assert "<form" not in page.text and "<script" not in page.text
        assert not hasattr(app.state, "room")


@pytest.mark.parametrize("method,path", [
    ("POST", "/message/send/"),
    ("GET", "/message/fetch-new/"),
    ("GET", "/message/fetch-new/?after=0"),
    ("GET", "/missing"),
])
def test_room_requests_are_unroutable(method, path):
    with TestClient(app) as client:
        response = client.request(method, path, json={"message": "probe"} if method == "POST" else None)
        assert response.status_code == 404
        assert response.json() == {"detail": "Not Found"}


@pytest.mark.parametrize("headers", [{}, {"Origin": "http://127.0.0.1:8000"}])
def test_no_anonymous_room_socket(headers):
    with TestClient(app) as client, pytest.raises(WebSocketDisconnect) as denied:
        with client.websocket_connect("/ws", headers=headers):
            pytest.fail("Unexpected room connection")
    assert denied.value.code == 1000
