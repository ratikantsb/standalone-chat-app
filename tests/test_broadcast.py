import asyncio
import logging
from threading import Event

import pytest
from fastapi.testclient import TestClient

from main import OUTBOUND_CAPACITY, app


@pytest.mark.parametrize("stalled", [False, True], ids=["control", "stalled"])
def test_reader_isolation(monkeypatch, caplog, stalled):
    peers = app.state.connections
    blocked = Event()
    caplog.set_level(logging.INFO)
    headers = {
        "Origin": "http://127.0.0.1:8000",
        "Authorization": "Bearer probe-auth",
        "Cookie": "sid=probe-cookie",
    }
    receipts = [0, 0, 0]

    async def stall(event):
        blocked.set()
        await asyncio.Event().wait()

    def connect():
        return client.websocket_connect("/ws", headers=headers)

    def sample(phase, expected_depth, expected_size):
        depths = [peer.queue.qsize() for peer in participants]
        print("stalled" if stalled else "control", phase, "depths", depths,
              "registry", len(peers), "receipts", receipts)
        assert depths == [0, 0, expected_depth]
        assert len(peers) == expected_size

    before = app.state.accepted_sends
    with TestClient(app) as client, connect() as a, connect() as b:
        assert client.get("/", headers=headers).status_code == 200
        with connect() as c:
            participants = list(peers.values())
            slow = participants[-1]
            overflow_at = OUTBOUND_CAPACITY + 2
            for i in range(overflow_at + 3):
                sender = a if i % 2 == 0 else b
                text = f"probe-message-{i}"
                sender.send_json({"v": 1, "type": "send", "text": text})
                expected = {"v": 1, "type": "chat", "seq": before + i + 1, "text": text}
                readers = (a, b) if stalled and i else (a, b, c)
                for index, reader in enumerate(readers):
                    assert reader.receive_json() == expected
                    receipts[index] += 1
                if i == 0:
                    sample("warmup", 0, 3)
                    if stalled:
                        monkeypatch.setattr(slow.socket, "send_json", stall)
                if i == 1:
                    if stalled:
                        assert blocked.wait(2)
                    sample("first write", 0, 3)
                if i == overflow_at - 1:
                    sample("capacity", OUTBOUND_CAPACITY if stalled else 0, 3)
                if i == overflow_at:
                    if stalled:
                        assert c.receive()["code"] == 1013
                        assert slow.overflow and slow.writer.cancelled()
                        assert slow.id not in peers
                    sample("overflow", 0, 2 if stalled else 3)
            sample("continued", 0, 2 if stalled else 3)
            total = overflow_at + 3
            assert receipts == [total, total, 1 if stalled else total]
    assert not peers
    assert any(record.name == "uvicorn.chat" for record in caplog.records)
    for marker in ("probe-message", "probe-auth", "probe-cookie"):
        assert marker not in caplog.text
