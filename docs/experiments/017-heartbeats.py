"""Compare responsive and silent loopback peers on a disposable worker."""
import asyncio
import gc
import json
import sys
import weakref
from pathlib import Path
from time import monotonic

import uvicorn
from websockets.asyncio.client import connect
from websockets.frames import OP_PONG

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from main import app


def client():
    return connect("ws://127.0.0.1:8000/ws", origin="http://127.0.0.1:8000",
                   proxy=None, ping_interval=None, close_timeout=1)


async def released(peer, start):
    while peer.id in app.state.connections or not peer.writer.done():
        await asyncio.sleep(0.005)
    assert peer.queue.empty()
    await peer.queue.join()
    print("cleanup seconds", round(monotonic() - start, 3),
          "remaining", len(app.state.connections))
    return weakref.ref(peer.queue), weakref.ref(peer.writer)


async def compare():
    peers = app.state.connections
    async with client() as idle, client() as silent:
        assert len(peers) == 2
        healthy, stale = peers.values()
        original = silent.protocol.send_frame
        ignored = []

        def suppress_pong(frame):
            if frame.opcode == OP_PONG:
                ignored.append(monotonic())
                return
            original(frame)

        # Suppress only the Pong. Leave TCP open and process the server Close.
        silent.protocol.send_frame = suppress_pong
        await silent.wait_closed()
        assert silent.close_code == 1011 and ignored
        print("missed Pong", silent.close_code)
        refs = await released(stale, ignored[0])
        assert list(peers.values()) == [healthy]
        await idle.send(json.dumps({"v": 1, "type": "send", "text": "awake"}))
        assert json.loads(await idle.recv())["text"] == "awake"
        start = monotonic()
        await idle.close(code=1000)
        assert idle.close_code == 1000
        print("normal Close", idle.close_code)
        refs += await released(healthy, start)
        assert not peers
    return refs


async def main():
    server = uvicorn.Server(uvicorn.Config(
        app, host="127.0.0.1", port=8000, workers=1, ws="websockets-sansio",
        ws_max_size=8192, ws_per_message_deflate=False,
        ws_ping_interval=2, ws_ping_timeout=2, log_level="warning",
    ))
    worker = asyncio.create_task(server.serve())
    try:
        async with asyncio.timeout(20):
            while not server.started:
                await asyncio.sleep(0.01)
            for _ in range(3):
                refs = await compare()
                await asyncio.sleep(0.05)
                gc.collect()
                assert all(ref() is None for ref in refs)
                print("queues and writers released")
    finally:
        server.should_exit = True
        await worker


if __name__ == "__main__":
    asyncio.run(main())
