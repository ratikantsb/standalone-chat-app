"""Run from the repository root with port 8000 free and Chrome installed."""
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing, contextmanager
from pathlib import Path

import httpx
from websockets.sync.client import connect

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
URL = "http://127.0.0.1:8000/"
PASSWORD = "synthetic-only-030-password"


def wait(check, label):
    for _ in range(100):
        if check():
            return
        time.sleep(0.1)
    raise TimeoutError(label)


@contextmanager
def worker(root, logs):
    process = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "accounts:app", "--host", "127.0.0.1",
        "--port", "8000", "--workers", "1", "--no-access-log",
    ], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    startup = bytearray()
    try:
        # Confirm this worker owns the port before sending any requests.
        for line in process.stdout:
            startup.extend(line)
            if b"Uvicorn running" in line:
                break
        else:
            raise RuntimeError("Worker failed to start. Check port 8000.")
        with httpx.Client(base_url=URL, trust_env=False) as client:
            assert client.get("/").status_code == 200
            assert client.get("/accounts/lookup?handle=alice").status_code == 401
            yield
    finally:
        process.terminate()
        logs.append(bytes(startup) + process.communicate(timeout=5)[0])


@contextmanager
def browser(root):
    profile = root / "chrome"
    process = subprocess.Popen([
        CHROME, "--headless", "--no-first-run", "--remote-debugging-port=0",
        f"--user-data-dir={profile}", "about:blank",
    ], stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        port_file = profile / "DevToolsActivePort"
        wait(port_file.exists, "Chrome startup")
        port, path = port_file.read_text().splitlines()
        with connect(f"ws://127.0.0.1:{port}{path}", proxy=None) as socket:
            command(socket, "Browser.getVersion")
            yield socket
            command(socket, "Browser.close")
            process.wait(timeout=5)
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)


def command(socket, method, tab=None, **params):
    # Send one DevTools command at a time, skipping asynchronous notifications.
    request = dict(id=1, method=method, params=params)
    if tab:
        request["sessionId"] = tab
    socket.send(json.dumps(request))
    while True:
        reply = json.loads(socket.recv(timeout=5))
        if reply.get("id") == 1:
            if "error" in reply:
                raise RuntimeError(method)
            return reply["result"]


class Profile:
    def __init__(self, socket, handle):
        self.socket = socket
        self.handle = handle
        context = command(socket, "Target.createBrowserContext")["browserContextId"]
        target = command(socket, "Target.createTarget", url=URL, browserContextId=context)
        self.tab = command(socket, "Target.attachToTarget", flatten=True,
                           targetId=target["targetId"])["sessionId"]
        self.wait_for_login()

    def evaluate(self, expression):
        response = command(self.socket, "Runtime.evaluate", self.tab, expression=expression,
                           awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in response:
            raise RuntimeError("Page evaluation failed")
        return response["result"].get("value")

    def wait_for_login(self):
        wait(lambda: self.evaluate("document.querySelector('#credentials')?.hidden === false"),
             "Sign-in form")

    def credentials(self, register=False):
        if register:
            self.evaluate("byId('switch').click()")
        self.evaluate(f"byId('handle').value={json.dumps(self.handle)};"
                      f"byId('password').value={json.dumps(PASSWORD)};byId('submit').click()")
        if register:
            wait(lambda: self.evaluate("statusLine.textContent.includes('Account created')"),
                 "Registration")
        else:
            wait(lambda: self.evaluate("!byId('account').hidden"), "Sign-in")

    def cookie(self):
        cookies = command(self.socket, "Network.getCookies", self.tab, urls=[URL])["cookies"]
        session, = [c for c in cookies if c["name"] == "chat_session"]
        assert session["httpOnly"] and session["sameSite"] == "Strict"
        return session["value"]

    def select(self, peer, expected_id):
        self.evaluate(f"byId('peer').value={json.dumps(peer)};byId('lookup').requestSubmit()")
        wait(lambda: self.evaluate("byId('name').textContent") == "@" + peer, "Selection")
        result = self.evaluate(f"fetch('/accounts/lookup?handle={peer}').then(r=>r.json())")
        assert result == {"handle": peer, "account_id": expected_id}


def rows(root):
    with closing(sqlite3.connect(root / "accounts.sqlite3")) as db:
        return dict(db.execute("SELECT handle, account_id FROM accounts"))


def replay(root, socket):
    logs = []
    tokens = set()
    with worker(root, logs):
        assert rows(root) == {}
        profiles = [Profile(socket, name) for name in ("alice", "bobby")]
        for profile in profiles:
            profile.credentials(register=True)
        duplicate = httpx.post(URL + "accounts", headers={"Origin": URL.rstrip("/")},
                               json={"handle": "ALICE", "password": PASSWORD}, trust_env=False)
        assert duplicate.status_code == 409
        ids = rows(root)
        assert set(ids) == {"alice", "bobby"} and len(set(ids.values())) == 2
        for profile in profiles:
            profile.credentials()
            tokens.add(profile.cookie())
            assert profile.evaluate("identity") == ids[profile.handle]
        assert len(tokens) == 2
        profiles[0].select("bobby", ids["bobby"])
        profiles[1].select("alice", ids["alice"])
        print("Empty store, anonymous 401, duplicate 409 and reciprocal selection passed.")

    with worker(root, logs):
        assert rows(root) == ids
        for profile in profiles:
            assert profile.cookie() in tokens
            assert profile.evaluate("fetch('/session').then(r=>r.status)") == 401
            profile.evaluate("refresh()")
            profile.wait_for_login()
            assert profile.evaluate("byId('name').textContent") == ""
            profile.credentials()
            tokens.add(profile.cookie())
            assert profile.evaluate("identity") == ids[profile.handle]
        assert len(tokens) == 4
        print("Restart rejected both cookies. Both IDs survived sign-in with fresh cookies.")

    for log in logs:
        assert b"Uvicorn running" in log
        for marker in [PASSWORD, "$argon2id$", "chat_session=", *tokens]:
            if marker.encode() in log:
                raise AssertionError("Sensitive marker in diagnostics")
    print("Both worker logs passed marker checks.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for filename in ("accounts.py", "accounts.html", "account_store.py"):
            shutil.copy(filename, root)
        with browser(root) as socket:
            replay(root, socket)
