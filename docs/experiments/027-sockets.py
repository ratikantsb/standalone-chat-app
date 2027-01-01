"""Run from the repository root with port 8000 free. Uses a disposable worker."""
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from websockets.exceptions import ConnectionClosedError, InvalidStatus
from websockets.sync.client import connect

ORIGIN = "http://127.0.0.1:8000"
PASSWORD = "synthetic-only-027"
FRAME = '{"v":1,"type":"send","text":"probe-027-frame"}'


def open_socket(token, origin=ORIGIN):
    headers = {"Cookie": f"chat_session={token}"} if token else {}
    return connect("ws://127.0.0.1:8000/ws", origin=origin, additional_headers=headers,
                   proxy=None, open_timeout=3, close_timeout=3)


def denied(token, origin=ORIGIN):
    try:
        with open_socket(token, origin):
            raise AssertionError("Unexpected upgrade")
    except InvalidStatus as exc:
        assert exc.response.status_code == 403


def exercise(client):
    def login(name):
        result = client.post("/session", json={"handle": name, "password": PASSWORD})
        assert result.status_code == 200
        return result.cookies["chat_session"]

    for name in ("alice", "bob"):
        assert client.post("/accounts", json={"handle": name, "password": PASSWORD}).status_code == 201
    stale = login("alice")
    first = login("alice")
    client.cookies.clear()
    second = login("alice")
    client.cookies.clear()
    bob = login("bob")
    denied(None)
    denied(stale)
    denied(first, "https://example.org")
    with open_socket(first) as a:
        with open_socket(first):
            denied(second)
            b = open_socket(bob)
        with b, open_socket(second) as replacement:
            replacement.send(FRAME)
            try:
                replacement.recv(timeout=2)
                raise AssertionError("Unexpected application response")
            except ConnectionClosedError as exc:
                assert exc.rcvd and exc.rcvd.code == 1008
            for peer in (a, b):
                try:
                    peer.recv(timeout=0.3)
                    raise AssertionError("Unexpected broadcast")
                except TimeoutError:
                    assert peer.ping().wait(2)
    return [first, second, bob, stale]


def session_trial(client, reason):
    def login(name):
        data = {"handle": name, "password": PASSWORD}
        client.cookies.clear()
        assert client.post("/accounts", json=data).status_code == 201
        result = client.post("/session", json=data)
        assert result.status_code == 200
        return result.cookies["chat_session"]

    first = login("alice")
    with open_socket(first) as a, open_socket(first) as b:
        if reason == "expiry":
            time.sleep(2)
        other = login("bob")
        with open_socket(other) as survivor:
            replay = {"Cookie": f"chat_session={first}"}
            if reason == "logout":
                assert client.delete("/session", headers=replay).status_code == 204
            for peer in (a, b):
                try:
                    peer.recv(timeout=6)
                    raise AssertionError("Unexpected application data")
                except ConnectionClosedError as exc:
                    assert exc.rcvd and exc.rcvd.code == 1008
            assert survivor.ping().wait(1)
            assert client.get("/session", headers=replay).status_code == 401
            denied(first)
    return [first, other]


def main(reason=None):
    with tempfile.TemporaryDirectory() as directory:
        for name in ("accounts.py", "account_store.py", "accounts.html"):
            shutil.copy(name, directory)
        target = "accounts:app"
        if reason == "expiry":
            Path(directory, "trial.py").write_text(
                "import accounts\naccounts.SESSION_SECONDS = 5\napp = accounts.app\n"
            )
            target = "trial:app"
        worker = subprocess.Popen([
            sys.executable, "-m", "uvicorn", target, "--host", "127.0.0.1",
            "--port", "8000", "--workers", "1", "--ws", "websockets-sansio",
            "--ws-max-size", "8192", "--ws-per-message-deflate", "false", "--no-access-log",
        ], cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                line = worker.stdout.readline()
                if not line:
                    raise RuntimeError("Worker startup failed. Check port 8000.")
                if b"Uvicorn running" in line:
                    break
            else:
                raise RuntimeError("Worker did not report readiness")
            with httpx.Client(base_url=ORIGIN, headers={"Origin": ORIGIN}, trust_env=False) as client:
                assert client.get("/").status_code == 200
                tokens = session_trial(client, reason) if reason else exercise(client)
        finally:
            worker.terminate()
            logs = worker.communicate(timeout=5)[0]
        if not logs:
            raise AssertionError("No runtime diagnostics captured")
        for marker in [*tokens, PASSWORD, "probe-027-frame", "$argon2id$"]:
            if marker.encode() in logs:
                raise AssertionError("Sensitive marker in worker output")
        print(f"{reason or 'admission'} socket and diagnostic checks passed.")


if __name__ == "__main__":
    main()
    main("logout")
    main("expiry")
