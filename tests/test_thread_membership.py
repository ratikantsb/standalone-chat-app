import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI, Request, Response
from fastapi.testclient import TestClient

import account_store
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
        thread_id = result.json()["thread_id"]
        url = "/probe/" + thread_id
        yield SimpleNamespace(client=client, url=url, auth=auth, ids=ids, calls=calls,
                              thread_id=thread_id, send_url=f"/threads/{thread_id}/messages",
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


def test_private_send_committed_order(pair, monkeypatch):
    stamp = "2027-01-02T08:30:00.000Z"
    monkeypatch.setattr("account_store.message_time", lambda: stamp)
    other = pair.client.post("/threads", headers=pair.auth["alice"],
                             json={"peer_id": pair.ids["cara"]}).json()["thread_id"]
    seen = set()
    for thread, name, position, text in [
        (pair.thread_id, "alice", 1, "  '); DROP TABLE messages; --\n"),
        (other, "cara", 1, "x"),
        (pair.thread_id, "bob", 2, "😀" * 500),
    ]:
        result = pair.client.post(f"/threads/{thread}/messages", headers=pair.auth[name],
                                  json={"text": text})
        assert result.status_code == 201
        assert result.headers["cache-control"] == "no-store"
        message = result.json()
        key = message["message_id"]
        assert UUID(key).hex == key and key not in seen
        seen.add(key)
        assert message == {"message_id": key, "thread_id": thread, "sender_id": pair.ids[name],
                           "position": position, "created_at": stamp, "text": text}
        with connection(pair.path) as db:
            row = db.execute("SELECT * FROM messages WHERE message_id = ?", (key,))
            assert dict(zip([col[0] for col in row.description], row.fetchone())) == message
            assert db.execute("SELECT count(*) FROM messages").fetchone() == (len(seen),)


def test_private_send_denials(pair):
    before = snapshot(pair.path)
    valid = {"text": "private marker"}

    def denied(status, detail, *, auth="alice", url=pair.send_url, headers=None, **kwargs):
        merged = {**pair.auth.get(auth, {}), **(headers or {})}
        result = pair.client.post(url, headers=merged, **(kwargs or {"json": valid}))
        assert result.status_code == status
        assert result.json() == {"detail": detail}
        assert result.headers["cache-control"] == "no-store"

    denied(401, "invalid_session", auth=None)
    denied(403, "invalid_origin", headers={"Origin": "https://example.org"})
    denied(404, "thread_not_found", auth="cara")
    denied(404, "thread_not_found", url="/threads/" + "0" * 32 + "/messages")
    denied(422, "invalid_input", url=pair.send_url + "?sender_id=alice")
    denied(422, "invalid_input", json={**valid, "sender_id": pair.ids["bob"]})
    for text in ("", " \t\n", "a\0b", "x" * 501, 42, None, []):
        denied(422, "invalid_input", json={"text": text})
    headers = {"Content-Type": "application/json"}
    for body in (b'{"text":"a","text":"b"}', b'{"text":"\\ud800"}', b'{"text":"\xff"}'):
        denied(422, "invalid_input", headers=headers, content=body)
    denied(413, "body_too_large", headers=headers, content=b" " * 4097)
    denied(415, "unsupported_media_type", content=b"{}")
    pair.clock.now = accounts.SESSION_SECONDS
    denied(401, "invalid_session")
    assert snapshot(pair.path) == before


def test_history_pages(pair):
    def page(query="", who="alice", url=pair.send_url):
        result = pair.client.get(url + query, headers=pair.auth[who])
        assert result.status_code == 200
        assert result.headers["cache-control"] == "no-store"
        return result.json()

    empty = {"messages": [], "next_before": None}
    assert page() == empty
    other = pair.client.post("/threads", headers=pair.auth["alice"],
                             json={"peer_id": pair.ids["cara"]}).json()["thread_id"]
    other_url = f"/threads/{other}/messages"
    sent = []
    for i in range(1, 22):
        if i == 10:
            private = pair.client.post(other_url, headers=pair.auth["cara"], json={"text": "other"})
            assert private.status_code == 201
        result = pair.client.post(pair.send_url, headers=pair.auth["bob"], json={"text": str(i)})
        assert result.status_code == 201
        sent.append(result.json())
        if i == 20:
            assert page() == {"messages": sent[::-1], "next_before": None}

    assert page() == {"messages": sent[:0:-1], "next_before": 2}
    assert page("?before=2", "bob") == {"messages": sent[:1], "next_before": None}
    assert page("?before=1") == empty
    assert page("?before=8&limit=1") == {"messages": [sent[6]], "next_before": 7}
    assert page("?limit=50&before=9007199254740991") == {
        "messages": sent[::-1], "next_before": None,
    }
    assert page(url=other_url) == {"messages": [private.json()], "next_before": None}


def test_history_denials(pair):
    assert pair.client.post(pair.send_url, headers=pair.auth["alice"],
                            json={"text": "private"}).status_code == 201
    before = snapshot(pair.path)

    def denied(status, detail, who="alice", url=pair.send_url):
        result = pair.client.get(url, headers=pair.auth.get(who, {}))
        assert result.status_code == status
        assert result.json() == {"detail": detail}
        assert result.headers["cache-control"] == "no-store"

    denied(401, "invalid_session", None)
    denied(404, "thread_not_found", "cara")
    denied(404, "thread_not_found", url="/threads/" + "0" * 32 + "/messages")
    denied(422, "invalid_input", url="/threads/bad/messages")
    for query in ("before=", "before=0", "before=01", "before=-1", "before=%2B1",
                  "before=1.5", "before=9007199254740992", "before=" + "9" * 100,
                  "before=1&before=2", "limit=1&limit=1", "limit=0", "limit=51",
                  "limit=02", "offset=1"):
        denied(422, "invalid_input", url=pair.send_url + "?" + query)
    pair.clock.now = accounts.SESSION_SECONDS
    denied(401, "invalid_session")
    assert snapshot(pair.path) == before


def stored_messages(path):
    with connection(path) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM messages ORDER BY position")]


def test_rollback_isolation(pair, monkeypatch):
    before = snapshot(pair.path)
    attempted = []

    def fail_after_insert(db, thread_id, caller_id, *, text):
        message = account_store.insert_message(db, thread_id, caller_id, text=text)
        assert db.in_transaction
        assert db.execute("SELECT message_id FROM messages").fetchall() == [(message["message_id"],)]
        assert snapshot(pair.path) == before
        attempted.append(message)
        raise sqlite3.OperationalError("injected before commit")

    with monkeypatch.context() as patch:
        patch.setattr(accounts, "insert_message", fail_after_insert)
        result = pair.client.post(pair.send_url, headers=pair.auth["alice"], json={"text": "fail"})
    assert result.status_code == 503
    assert result.json() == {"detail": "storage_unavailable"}
    assert snapshot(pair.path) == before

    retry = pair.client.post(pair.send_url, headers=pair.auth["alice"], json={"text": "recover"})
    assert retry.status_code == 201
    assert retry.json()["position"] == attempted[0]["position"] == 1
    assert retry.json()["message_id"] != attempted[0]["message_id"]
    assert stored_messages(pair.path) == [retry.json()]


def test_concurrent_write_isolation(pair, monkeypatch):
    ready = Barrier(2, timeout=10)

    @contextmanager
    def synchronized(path):
        with connection(path) as db:
            # Both connections must arrive before either takes the write lock.
            ready.wait()
            yield db

    def send(handle, index):
        text = f"{handle} {index}"
        result = pair.client.post(pair.send_url, headers=pair.auth[handle], json={"text": text})
        assert result.status_code == 201
        message = result.json()
        assert message["sender_id"] == pair.ids[handle]
        assert message["thread_id"] == pair.thread_id
        assert message["text"] == text
        return message

    replies = []
    with monkeypatch.context() as patch, ThreadPoolExecutor(max_workers=2) as pool:
        patch.setattr(account_store, "connection", synchronized)
        for index in range(30):
            requests = [pool.submit(send, handle, index) for handle in ("alice", "bob")]
            replies.extend(request.result() for request in requests)

    rows = stored_messages(pair.path)
    assert len({reply["message_id"] for reply in replies}) == 60
    assert [row["position"] for row in rows] == list(range(1, 61))
    assert rows == sorted(replies, key=lambda reply: reply["position"])


def test_private_send_commit_failure(pair):
    # This foreign key is checked only at COMMIT, after insert_message returns.
    with connection(pair.path) as db:
        db.executescript("""
            CREATE TABLE deferred_check (
                id TEXT REFERENCES accounts(account_id) DEFERRABLE INITIALLY DEFERRED
            );
            CREATE TRIGGER fail_commit AFTER INSERT ON messages BEGIN
                INSERT INTO deferred_check VALUES ('missing');
            END;
        """)
    before = snapshot(pair.path)
    result = pair.client.post(pair.send_url, headers=pair.auth["alice"], json={"text": "private"})
    assert result.status_code == 503
    assert result.json() == {"detail": "storage_unavailable"}
    assert snapshot(pair.path) == before
