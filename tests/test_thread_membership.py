from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI, Request, Response
from fastapi.testclient import TestClient

import accounts
from account_store import connection
from accounts import COOKIE, ORIGIN, private_operation


@pytest.fixture
def pair(tmp_path, monkeypatch):
    path = tmp_path / "private.sqlite3"
    monkeypatch.setattr(accounts, "DATABASE", path)
    clock = SimpleNamespace(now=0)
    monkeypatch.setattr(accounts, "monotonic", lambda: clock.now)
    # Isolate probe routes while using the real lifespan and account handlers.
    app = FastAPI()
    app.include_router(accounts.app.router)
    calls = []

    def append(db, thread_id, caller_id):
        assert db.in_transaction
        calls.append(caller_id)
        db.execute(
            """INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)""",
            (uuid4().hex, thread_id, caller_id, len(calls), "2027-01-02T00:00:00Z", "private"),
        )
        return caller_id

    def read(db, thread_id, caller_id):
        assert db.in_transaction
        calls.append(caller_id)
        return db.execute(
            "SELECT sender_id, text FROM messages WHERE thread_id=? ORDER BY position",
            (thread_id,),
        ).fetchall()

    @app.api_route("/probe/{thread_id}", methods=["GET", "POST"])
    async def probe(thread_id: str, request: Request, response: Response):
        operation = app.state.read if request.method == "GET" else append
        return await private_operation(request, response, thread_id, operation)

    app.state.read = read
    ids, auth = {}, {}
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        assert client.get("/").status_code == 200
        for handle in ("alice", "bob", "cara"):
            data = {"handle": handle, "password": "synthetic-only-034"}
            ids[handle] = client.post("/accounts", json=data).json()["account_id"]
            login = client.post("/session", json=data)
            auth[handle] = {"Cookie": f"{COOKIE}={login.cookies[COOKIE]}"}
            client.cookies.clear()
        result = client.post("/threads", headers=auth["alice"], json={"peer_id": ids["bob"]})
        url = "/probe/" + result.json()["thread_id"]
        yield SimpleNamespace(client=client, url=url, auth=auth, ids=ids, calls=calls,
                              clock=clock, path=path, state=app.state, append=append)


def snapshot(path):
    with connection(path) as db:
        return [db.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                for table in ("accounts", "threads", "messages")]


def test_membership_matrix(pair):
    client, url, auth = pair.client, pair.url, pair.auth
    for name in ("alice", "bob"):
        result = client.post(url, headers=auth[name])
        assert result.status_code == 200
        assert result.json() == pair.ids[name]
    for name in ("alice", "bob"):
        result = client.get(url, headers=auth[name])
        assert result.headers["cache-control"] == "no-store"
        assert result.json() == [[pair.ids[n], "private"] for n in ("alice", "bob")]

    before = snapshot(pair.path)
    pair.calls.clear()

    def denied(method, target, headers, status, detail):
        result = client.request(method, target, headers=headers)
        assert result.status_code == status
        assert result.json() == {"detail": detail}
        assert result.headers["cache-control"] == "no-store"
        return result.content

    for method in ("GET", "POST"):
        outsider = denied(method, url, auth["cara"], 404, "thread_not_found")
        missing = denied(method, "/probe/" + "0" * 32, auth["cara"], 404, "thread_not_found")
        assert outsider == missing
        denied(method, "/probe/bad", auth["alice"], 422, "invalid_input")
        denied(method, url, {}, 401, "invalid_session")
    denied("POST", url, auth["bob"] | {"Origin": "null"}, 403, "invalid_origin")
    pair.clock.now = accounts.SESSION_SECONDS
    for method, name in (("GET", "alice"), ("POST", "bob")):
        denied(method, url, auth[name], 401, "invalid_session")
    assert not pair.calls
    assert snapshot(pair.path) == before


def test_expiry_before_releasing_read(pair):
    read = pair.state.read

    def expire(db, thread_id, caller_id):
        rows = read(db, thread_id, caller_id)
        assert rows
        pair.clock.now = accounts.SESSION_SECONDS
        return rows

    pair.state.read = expire
    assert pair.client.post(pair.url, headers=pair.auth["alice"]).status_code == 200
    before = snapshot(pair.path)
    result = pair.client.get(pair.url, headers=pair.auth["bob"])
    assert result.status_code == 401
    assert result.json() == {"detail": "invalid_session"}
    assert snapshot(pair.path) == before


def test_read_cannot_mutate_storage(pair):
    pair.state.read = pair.append
    before = snapshot(pair.path)
    result = pair.client.get(pair.url, headers=pair.auth["alice"])
    assert result.status_code == 503
    assert result.json() == {"detail": "storage_unavailable"}
    assert snapshot(pair.path) == before
