"""Run against the single loopback worker configured in item 015."""
import json

from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect


def open_peer():
    return connect("ws://127.0.0.1:8000/ws", origin="http://127.0.0.1:8000",
                   proxy=None, open_timeout=3, close_timeout=2)


def silent(peer):
    try:
        peer.recv(timeout=0.25)
    except TimeoutError:
        return
    raise AssertionError("unexpected broadcast")


valid = '{"v":1,"type":"send","text":"secret-015"}'
with open_peer() as b:
    with open_peer() as a:
        a.send(valid.ljust(8192))
        a.send([valid, " " * (8192 - len(valid))])
        for _ in range(2):
            chat = json.loads(a.recv(timeout=3))
            assert chat["type"] == "chat" and chat["text"] == "secret-015"
            assert json.loads(b.recv(timeout=3)) == chat
        for raw, code in [
            ("secret-015{", "invalid_json"),
            (valid.replace('"v":1', '"v":2'), "unsupported_version"),
            (valid.replace("secret-015", "x" * 501), "invalid_text"),
        ]:
            a.send(raw)
            assert json.loads(a.recv(timeout=3)) == {"v": 1, "type": "error", "code": code}
            print(code)
        silent(a)

    for payload, text, expected in [
        (b"secret-015", False, 1003),
        (b"secret-015\xff", True, 1007),
        (valid.ljust(8193), True, 1009),
        ([valid.ljust(4096), " " * 4097], True, 1009),
    ]:
        with open_peer() as a:
            try:
                a.send(payload, text=text)
                a.recv(timeout=3)
            except ConnectionClosed as exc:
                assert exc.rcvd and exc.rcvd.code == expected, exc
                print(expected)
            else:
                raise AssertionError("expected close")
    silent(b)
    print("Two valid broadcasts, no rejected broadcasts")
