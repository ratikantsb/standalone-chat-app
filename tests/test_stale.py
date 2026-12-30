import asyncio
from threading import Event
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

import main


def test_write_deadline_below_capacity(monkeypatch):
    monkeypatch.setattr(main, "WRITE_TIMEOUT", 0.2)
    connections = main.app.state.connections
    headers = {"Origin": "http://127.0.0.1:8000"}
    started = Event()

    async def stall(event):
        started.set()
        await asyncio.Event().wait()

    with TestClient(main.app) as client, client.websocket_connect("/ws", headers=headers) as a:
        with client.websocket_connect("/ws", headers=headers) as b:
            peer = list(connections.values())[-1]
            monkeypatch.setattr(peer.socket, "send_json", stall)
            for text in ("in flight", "queued"):
                a.send_json({"v": 1, "type": "send", "text": text})
                assert a.receive_json()["text"] == text
                assert started.wait(1)
            assert peer.queue.qsize() == 1
            assert b.receive()["code"] == 1013
            assert peer.writer.done() and peer.queue.empty()
            assert not peer.overflow and peer.id not in connections
        a.send_json({"v": 1, "type": "send", "text": "still here"})
        assert a.receive_json()["text"] == "still here"
    assert not connections


def test_close_write_has_its_own_deadline(monkeypatch, caplog):
    monkeypatch.setattr(main, "WRITE_TIMEOUT", 0.02)
    socket = AsyncMock()

    async def stall(code):
        await asyncio.Event().wait()

    socket.close.side_effect = stall

    async def check():
        async with asyncio.timeout(1):
            await main.close_socket(socket, 1013)

    asyncio.run(check())
    assert "close write timed out" in caplog.text
