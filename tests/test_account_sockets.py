import asyncio
import time
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocket, WebSocketDisconnect

from accounts import COOKIE, ORIGIN, account_socket, app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("accounts.DATABASE", tmp_path / "accounts.sqlite3")
    with TestClient(app, base_url=ORIGIN) as client:
        yield client
        assert app.state.sockets == {}


def sign_in(client, name="alice", *, new=True):
    data = {"handle": name, "password": "synthetic-only-027"}
    headers = {"Origin": ORIGIN}
    if new:
        assert client.post("/accounts", headers=headers, json=data).status_code == 201
    result = client.post("/session", headers=headers, json=data)
    assert result.status_code == 200
    return result.json()["account_id"], result.cookies[COOKIE]


def connect(client, token, origins=(ORIGIN,)):
    headers = [("cookie", f"{COOKIE}={token}"), *(("origin", o) for o in origins)]
    return client.websocket_connect("/ws", headers=httpx.Headers(headers))


def denied(client, token, origins=(ORIGIN,)):
    with pytest.raises(WebSocketDisconnect) as error:
        with connect(client, token, origins):
            pytest.fail("Unexpected acceptance")
    assert error.value.code == 1008


def test_rejected_handshakes_never_reserve(client, monkeypatch):
    monkeypatch.setattr("accounts.monotonic", lambda: 0)
    _, old = sign_in(client)
    _, current = sign_in(client, new=False)
    for origins in ((), ("null",), ("http://localhost:8000",), (ORIGIN, ORIGIN)):
        denied(client, current, origins)
    denied(client, old)
    denied(client, "unknown")
    monkeypatch.setattr("accounts.monotonic", lambda: 1800)
    denied(client, current)
    assert not app.state.sockets


def test_logout_requires_exact_origin(client):
    _, token = sign_in(client)
    for origins in ((), ("null",), ("https://example.org",), (ORIGIN, ORIGIN)):
        result = client.delete("/session", headers=[("Origin", o) for o in origins])
        assert result.status_code == 403
        assert "set-cookie" not in result.headers
        assert client.cookies[COOKIE] == token
        assert client.get("/session").status_code == 200


@pytest.mark.parametrize("reason", ["logout", "expiry", "rotation"])
def test_idle_session_closure(client, monkeypatch, reason):
    now = 0
    monkeypatch.setattr("accounts.monotonic", lambda: now)
    alice, token = sign_in(client)
    client.cookies.clear()
    now = 60
    bob, other = sign_in(client, "bob")
    client.cookies.clear()
    client.cookies.set(COOKIE, token, domain="127.0.0.1", path="/")
    headers = {"Origin": ORIGIN}
    with connect(client, token) as a, connect(client, token) as b, connect(client, other):
        registry = app.state.sockets
        assert len(registry[alice][token]) == 2
        if reason == "logout":
            result = client.delete("/session", headers=headers)
            assert result.status_code == 204 and not result.content
            assert result.headers["cache-control"] == "no-store"
            assert COOKIE not in client.cookies
        elif reason == "expiry":
            now = 1800
        else:
            assert sign_in(client, new=False)[0] == alice

        deadline = time.monotonic() + 3
        while alice in registry and time.monotonic() < deadline:
            time.sleep(0.01)
        assert set(registry) == {bob}
        assert len(registry[bob][other]) == 1
        for peer in (a, b):
            assert peer.receive()["code"] == 1008
        assert token not in app.state.sessions
        client.cookies.clear()
        headers["Cookie"] = f"{COOKIE}={token}"
        assert client.get("/session", headers=headers).status_code == 401
        assert client.delete("/session", headers=headers).status_code == 401
        denied(client, token)


def test_account_capacity_and_slot_reuse(client):
    alice, first = sign_in(client)
    client.cookies.clear()
    _, second = sign_in(client, new=False)
    client.cookies.clear()
    bob, other = sign_in(client, "bob")
    client.cookies.clear()
    registry = app.state.sockets
    with connect(client, first):
        with connect(client, first):
            denied(client, second)
            assert len(registry[alice][first]) == 2
            with connect(client, other):
                assert set(registry) == {alice, bob}
        with connect(client, second) as peer:
            assert set(registry[alice]) == {first, second}
            peer.send_json({"v": 1, "type": "send", "text": "synthetic-frame"})
            assert peer.receive()["code"] == 1008
        assert set(registry[alice]) == {first}


def test_pending_accept_race_failure_and_cancellation():
    async def run():
        state = SimpleNamespace(sockets={}, sessions={
            token: ("alice", float("inf")) for token in ("one", "two")
        })
        pending = asyncio.Queue()
        release = asyncio.Event()

        async def receive():
            return {"type": "websocket.connect"}

        async def send(event):
            await pending.put(event["type"])
            if event["type"] == "websocket.accept":
                await release.wait()
                raise OSError("simulated failed accept")

        def attempt(token):
            scope = {"type": "websocket", "app": SimpleNamespace(state=state),
                     "headers": [(b"origin", ORIGIN.encode()),
                                 (b"cookie", f"{COOKIE}={token}".encode())]}
            return asyncio.create_task(account_socket(WebSocket(scope, receive, send)))

        first = attempt("one")
        assert await pending.get() == "websocket.accept"
        attempts = [attempt("one"), attempt("two")]
        assert sorted([await pending.get(), await pending.get()]) == [
            "websocket.accept", "websocket.close"
        ]
        assert sum(map(len, state.sockets["alice"].values())) == 2
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        release.set()
        results = await asyncio.gather(*attempts, return_exceptions=True)
        assert sum(isinstance(result, OSError) for result in results) == 1
        assert not state.sockets

    asyncio.run(asyncio.wait_for(run(), timeout=5))
