import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from threading import Barrier
from uuid import UUID

import pytest
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import account_store
from accounts import COOKIE, app

ORIGIN = "http://127.0.0.1:8000"
PASSWORD = "synthetic-secret-024"


@pytest.fixture
def registered():
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        signup = client.post("/accounts", json={"handle": "Alice", "password": PASSWORD})
        assert signup.status_code == 201
        yield client, signup.json()


LOGIN = {"handle": "ALICE", "password": PASSWORD}


def test_open_thread_opposite_requests(registered, database, monkeypatch):
    client, alice = registered
    assert client.get("/").status_code == 200
    bob_login = dict(LOGIN, handle="bob")
    bob = client.post("/accounts", json=bob_login).json()
    callers = []
    for login, peer in ((LOGIN, bob), (bob_login, alice)):
        token = client.post("/session", json=login).cookies[COOKIE]
        client.cookies.clear()
        callers.append((token, peer["account_id"]))

    ready = Barrier(2)
    connect = account_store.connection

    @contextmanager
    def synchronized(path):
        with connect(path) as db:
            ready.wait(timeout=5)
            yield db

    def request_thread(caller):
        token, peer_id = caller
        result = client.post("/threads", headers={"Cookie": f"{COOKIE}={token}"},
                             json={"peer_id": peer_id})
        assert result.status_code == 200
        assert result.headers["cache-control"] == "no-store"
        body = result.json()
        assert body == {"peer_id": peer_id, "thread_id": body["thread_id"]}
        assert UUID(body["thread_id"]).hex == body["thread_id"]
        return body["thread_id"]

    with monkeypatch.context() as patch, ThreadPoolExecutor(max_workers=2) as pool:
        patch.setattr(account_store, "connection", synchronized)
        first, second = pool.map(request_thread, callers)
    assert first == second == request_thread(callers[0])
    with connect(database) as db:
        pair = sorted((alice["account_id"], bob["account_id"]))
        assert db.execute("SELECT thread_id, account_low, account_high FROM threads").fetchall() == [
            (first, *pair)
        ]


def test_open_thread_rejections(registered, database):
    client, alice = registered
    bob = client.post("/accounts", json=dict(LOGIN, handle="bob")).json()["account_id"]
    payload = {"peer_id": bob}

    def rejected(code, detail, url="/threads", **kwargs):
        response = client.post(url, **kwargs)
        assert response.status_code == code
        assert response.json() == {"detail": detail}
        assert response.headers["cache-control"] == "no-store"

    rejected(401, "invalid_session", json=payload)
    assert client.post("/session", json=LOGIN).status_code == 200
    rejected(403, "invalid_origin", headers={"Origin": "null"}, json=payload)
    rejected(404, "peer_not_found", json={"peer_id": "0" * 32})
    rejected(422, "invalid_input", "/threads?caller=bob", json=payload)
    for value in (alice["account_id"], None, 123, "A" * 32, "bad", [bob]):
        rejected(422, "invalid_input", json={"peer_id": value})
    rejected(422, "invalid_input", json=dict(payload, caller_id=bob))
    headers = {"Content-Type": "application/json"}
    rejected(422, "invalid_input", headers=headers,
             content='{"peer_id":"%s","peer_id":"%s"}' % (bob, bob))
    rejected(415, "unsupported_media_type", content=b"{}")
    rejected(413, "body_too_large", headers=headers, content=b" " * 4097)
    with account_store.connection(database) as db:
        assert db.execute("SELECT count(*) FROM threads").fetchone() == (0,)
        db.execute("""CREATE TRIGGER fail_open AFTER INSERT ON threads
                      BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END""")
    rejected(503, "storage_unavailable", json=payload)
    with account_store.connection(database) as db:
        assert db.execute("SELECT count(*) FROM threads").fetchone() == (0,)


def test_three_account_lookup_and_socket_identity():
    headers = {"Origin": ORIGIN}
    identities = {}
    cookies = {}
    with TestClient(app, base_url=ORIGIN, headers=headers) as client:
        assert client.get("/").status_code == 200
        for handle in ("alice", "bob", "cara"):
            client.cookies.clear()
            data = {"handle": handle, "password": PASSWORD}
            created = client.post("/accounts", json=data)
            assert created.status_code == 201
            identities[handle] = created.json()["account_id"]
            login = client.post("/session", json=data)
            assert login.status_code == 200
            cookies[handle] = f"{COOKIE}={login.cookies[COOKIE]}"
        assert len(set(identities.values())) == 3
        client.cookies.clear()

        for handle, cookie in cookies.items():
            auth = {"Cookie": cookie}
            assert client.get("/session", headers=auth).json() == {
                "account_id": identities[handle]
            }
            peer = "alice" if handle == "bob" else "bob"
            result = client.get("/accounts/lookup", params={"handle": peer}, headers=auth)
            assert result.status_code == 200
            assert result.json() == {"account_id": identities[peer], "handle": peer}

        cara = {"Cookie": cookies["cara"]}
        with client.websocket_connect("/ws", headers={**headers, **cara}) as socket:
            assert identities["cara"] in app.state.sockets
            # The current socket has no private history operation.
            socket.send_json({"type": "history", "thread_id": "a" * 32})
            assert socket.receive()["code"] == 1008

    with TestClient(app, base_url=ORIGIN, headers=headers) as restarted:
        assert restarted.get("/accounts/lookup?handle=bob", headers=cara).status_code == 401
        with pytest.raises(WebSocketDisconnect) as denied:
            with restarted.websocket_connect("/ws", headers={**headers, **cara}):
                pytest.fail("Old session accepted")
        assert denied.value.code == 1008
        login = restarted.post("/session", json={"handle": "cara", "password": PASSWORD})
        assert login.json() == {"account_id": identities["cara"]}


def test_lookup_only_one_exact_peer(registered):
    client, _ = registered
    signup = client.post("/accounts", json=dict(LOGIN, handle="Bobby"))
    assert signup.status_code == 201
    assert client.post("/session", json=LOGIN).status_code == 200
    result = client.get("/accounts/lookup?handle=BoBbY")
    assert result.status_code == 200
    assert result.json() == {"account_id": signup.json()["account_id"], "handle": "bobby"}
    assert result.headers["cache-control"] == "no-store"
    assert "set-cookie" not in result.headers
    assert client.get("/accounts").status_code == 405
    for handle in ("bob", "missing", "b_bb_", "alice"):
        response = client.get("/accounts/lookup", params={"handle": handle})
        assert response.status_code == 404
        assert response.json() == {"detail": "peer_not_found"}
        assert response.headers["cache-control"] == "no-store"
    for query in ("", "handle=", "handle=bo", "handle=bob*", "handle=bobby&handle=alice",
                  "handle=bobby&limit=10", "handle=bob%25"):
        response = client.get("/accounts/lookup?" + query)
        assert response.status_code == 422
        assert response.json() == {"detail": "invalid_input"}


def test_lookup_requires_live_session(registered, monkeypatch):
    client, _ = registered
    url = "/accounts/lookup?handle=alice"
    assert client.get("/accounts/lookup").status_code == 401
    assert client.get(url).status_code == 401
    assert client.get(url, headers={"Cookie": "chat_session=unknown"}).status_code == 401
    monkeypatch.setattr("accounts.monotonic", lambda: 0)
    old = client.post("/session", json=LOGIN).cookies["chat_session"]
    assert client.post("/session", json=LOGIN).status_code == 200
    assert client.get(url, headers={"Cookie": f"chat_session={old}"}).status_code == 401
    # The session expires between validation and returning the selected row.
    ticks = iter([1799, 1800])
    monkeypatch.setattr("accounts.monotonic", lambda: next(ticks))
    monkeypatch.setattr("accounts.find_peer", lambda *args: ("private", "bobby"))
    denied = client.get("/accounts/lookup?handle=bobby")
    assert denied.status_code == 401
    assert denied.json() == {"detail": "invalid_session"}
    assert client.get(url).status_code == 401


def test_lookup_storage_error_is_generic(registered, monkeypatch):
    client, _ = registered
    client.post("/session", json=LOGIN)

    def unavailable(*args):
        raise sqlite3.OperationalError("private diagnostic")

    monkeypatch.setattr("accounts.find_peer", unavailable)
    result = client.get("/accounts/lookup?handle=bobby")
    assert result.status_code == 503
    assert result.json() == {"detail": "lookup_unavailable"}


def test_rotation_and_independent_profile(registered, caplog):
    client, identity = registered
    caplog.set_level(logging.INFO)
    assert client.get("/session").status_code == 401
    first = client.post("/session", json=LOGIN)
    assert first.status_code == 200 and first.json() == identity
    cookie = first.headers["set-cookie"].lower()
    for flag in ("httponly", "samesite=strict", "path=/", "max-age=1800"):
        assert flag in cookie
    assert "domain=" not in cookie and "secure" not in cookie.split(";", 1)[1]
    assert first.headers["cache-control"] == "no-store"
    old = first.cookies["chat_session"]
    assert client.get("/session").json() == identity
    client.cookies.clear()
    other = client.post("/session", json=LOGIN).cookies["chat_session"]
    rotated = client.post("/session", json=LOGIN)
    current = rotated.cookies["chat_session"]
    assert len({old, other, current}) == 3
    assert rotated.json() == client.get("/session").json() == identity
    assert client.get("/session", headers={"Cookie": f"chat_session={other}"}).status_code == 401
    assert client.get("/session", headers={"Cookie": f"chat_session={old}"}).json() == identity
    for marker in (PASSWORD, old, other, current, "$argon2id$"):
        assert marker not in caplog.text


def test_failed_login_preserves_session(registered):
    client, identity = registered
    client.post("/session", json=LOGIN)
    for body in (dict(LOGIN, password=PASSWORD + "x"), dict(LOGIN, handle="unknown")):
        result = client.post("/session", json=body)
        assert result.status_code == 401 and result.json() == {"detail": "invalid_credentials"}
        assert "set-cookie" not in result.headers
    for origin in ("https://example.org", "null", [ORIGIN, ORIGIN]):
        values = origin if isinstance(origin, list) else [origin]
        response = client.post("/session", headers=[("Origin", v) for v in values], json=LOGIN)
        assert response.status_code == 403 and "set-cookie" not in response.headers
    del client.headers["origin"]
    assert client.post("/session", json=LOGIN).status_code == 403
    assert client.get("/session").json() == identity


def test_expiry_and_capacity(registered, monkeypatch):
    client, identity = registered
    monkeypatch.setattr("accounts.MAX_SESSIONS", 1)
    monkeypatch.setattr("accounts.monotonic", lambda: 100)
    client.post("/session", json=LOGIN)
    token = client.post("/session", json=LOGIN).cookies["chat_session"]
    client.cookies.clear()
    assert client.post("/session", json=LOGIN).status_code == 503
    headers = {"Cookie": f"chat_session={token}"}
    monkeypatch.setattr("accounts.monotonic", lambda: 1899)
    assert client.get("/session", headers=headers).json() == identity
    monkeypatch.setattr("accounts.monotonic", lambda: 1900)
    assert client.get("/session", headers=headers).status_code == 401
    assert client.post("/session", json=LOGIN).json() == identity


def test_restart_drops_session_and_preserves_account():
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        identity = client.post("/accounts", json=LOGIN).json()
        token = client.post("/session", json=LOGIN).cookies["chat_session"]
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        assert client.get("/session", headers={"Cookie": f"chat_session={token}"}).status_code == 401
        assert client.post("/session", json=LOGIN).json() == identity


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
            tables = db.execute("SELECT name FROM sqlite_schema WHERE type='table'")
            assert set(tables) == {("accounts",), ("threads",), ("messages",)}
            for table in ("accounts", "threads", "messages"):
                assert db.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)


def test_account_landing_ignores_room_mode():
    with TestClient(app) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert page.headers["content-type"].startswith("text/html")
        assert "<h1>Local accounts</h1>" in page.text
        assert client.get("/?mode=live").text == page.text
        assert 'id="credentials"' in page.text and 'id="lookup"' in page.text
        assert 'type="password"' in page.text
        assert "innerHTML" not in page.text
        assert "/message/" not in page.text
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
    assert denied.value.code == 1008
