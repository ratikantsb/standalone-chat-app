import asyncio
from threading import Event

from fastapi.testclient import TestClient

from main import OUTBOUND_CAPACITY, app


def test_stalled_writer_is_evicted(monkeypatch):
    peers = app.state.connections
    blocked = Event()

    async def stall(event):
        blocked.set()
        await asyncio.Event().wait()

    def connect():
        return client.websocket_connect("/ws", headers={"Origin": "http://127.0.0.1:8000"})

    before = app.state.accepted_sends
    with TestClient(app) as client, connect() as a, connect() as b:
        with connect() as c:
            slow = list(peers.values())[-1]
            monkeypatch.setattr(slow.socket, "send_json", stall)
            for i in range(1, OUTBOUND_CAPACITY + 3):
                a.send_json({"v": 1, "type": "send", "text": "repeat"})
                expected = {"v": 1, "type": "chat", "seq": before + i, "text": "repeat"}
                assert a.receive_json() == b.receive_json() == expected
                if i == 1:
                    assert blocked.wait(2)
                if i == OUTBOUND_CAPACITY + 1:
                    assert slow.queue.full() and len(peers) == 3
            assert c.receive()["code"] == 1013
            assert slow.writer.cancelled()
            assert slow.queue.empty()
            assert slow.id not in peers and len(peers) == 2
        b.send_json({"v": 1, "type": "send", "text": "after"})
        assert a.receive_json() == b.receive_json() == {
            "v": 1, "type": "chat", "seq": before + OUTBOUND_CAPACITY + 3, "text": "after"
        }
    assert not peers
