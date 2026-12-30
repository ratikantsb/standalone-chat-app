import json
import logging

import pytest
from fastapi.testclient import TestClient

from main import app

HEADERS = {"Origin": "http://127.0.0.1:8000"}


def send(text):
    return json.dumps({"v": 1, "type": "send", "text": text}, ensure_ascii=False)


@pytest.mark.parametrize(("raw", "code"), [
    ("secret-015{", "invalid_json"),
    ('{"v":NaN}', "invalid_json"),
    ("[" * 2000, "invalid_json"),
    ("[]", "invalid_envelope"),
    ('{"v":1,"v":1,"type":"send","text":"secret-015"}', "invalid_envelope"),
    ('{"v":true}', "invalid_envelope"),
    ('{"v":1.0}', "invalid_envelope"),
    ('{"v":1,"type":1}', "invalid_envelope"),
    ('{"v":1,"type":"send"}', "invalid_envelope"),
    ('{"v":1,"type":"send","text":"x","extra":0}', "invalid_envelope"),
    ('{"v":2,"type":"send","text":"secret-015"}', "unsupported_version"),
    ('{"v":1,"type":"chat","text":"secret-015"}', "unsupported_type"),
    (send(None), "invalid_text"),
    (send(""), "invalid_text"),
    (send(" \t\u2003"), "invalid_text"),
    (r'{"v":1,"type":"send","text":"\ud800"}', "invalid_text"),
    (send("x" * 501), "invalid_text"),
])
def test_reject_then_recover(raw, code, caplog):
    caplog.set_level(logging.INFO)
    before = app.state.accepted_sends
    with TestClient(app) as client, client.websocket_connect("/ws", headers=HEADERS) as ws:
        ws.send_text(raw)
        assert ws.receive_json() == {"v": 1, "type": "error", "code": code}
        assert app.state.accepted_sends == before
        ws.send_text(send(" secret-015 "))
        ws.send_text(send("x" * 500))
        emoji = send("\U0001f600" * 500)
        ws.send_text(emoji + " " * (8192 - len(emoji.encode())))
        for seq, text in enumerate([" secret-015 ", "x" * 500, chr(0x1F600) * 500], before + 1):
            assert ws.receive_json() == {"v": 1, "type": "chat", "seq": seq, "text": text}
        # A final error synchronizes the test with the sequential receive loop.
        ws.send_text("{}")
        assert ws.receive_json()["code"] == "invalid_envelope"
        assert app.state.accepted_sends == before + 3
    assert "secret-015" not in caplog.text


@pytest.mark.parametrize("payload", [send("x").ljust(8193), b"x" * 8193])
def test_oversize_before_schema(payload):
    before = app.state.accepted_sends
    with TestClient(app) as client, client.websocket_connect("/ws", headers=HEADERS) as ws:
        if isinstance(payload, bytes):
            ws.send_bytes(payload)
        else:
            ws.send_text(payload)
        assert ws.receive()["code"] == 1009
    assert app.state.accepted_sends == before
    assert not app.state.connections
