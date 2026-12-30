"""Race two senders against one loopback worker."""
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from websockets.sync.client import connect


def open_peer():
    return connect("ws://127.0.0.1:8000/ws", origin="http://127.0.0.1:8000",
                   proxy=None, open_timeout=3, close_timeout=2)


def send(peer, text):
    barrier.wait(timeout=3)
    peer.send(json.dumps({"v": 1, "type": "send", "text": text}))


barrier = Barrier(2)
previous = None
first = {"A": 0, "B": 0}
with open_peer() as a, open_peer() as b, ThreadPoolExecutor(2) as pool:
    for i in range(20):
        texts = [f"A{i}", f"B{i}"]
        jobs = [(a, texts[0]), (b, texts[1])]
        if i % 2:
            jobs.reverse()
        futures = [pool.submit(send, peer, text) for peer, text in jobs]
        for future in futures:
            future.result(timeout=5)
        events = [json.loads(a.recv(timeout=3)) for _ in range(2)]
        assert events == [json.loads(b.recv(timeout=3)) for _ in range(2)]
        assert sorted(event["text"] for event in events) == texts
        first[events[0]["text"][0]] += 1
        for event in events:
            assert event["type"] == "chat" and event["v"] == 1
            assert previous is None or event["seq"] == previous + 1
            previous = event["seq"]
    print("40 ordered events per peer. First senders", first)
