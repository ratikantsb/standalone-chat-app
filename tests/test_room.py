from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from room import Message, Room


def test_empty_room_and_repeated_text():
    room = Room()
    assert room.snapshot() == ()
    assert room.append(" Hi ") == 1
    assert room.append(" Hi ") == 2
    assert room.snapshot() == (Message(1, " Hi "), Message(2, " Hi "))


def test_eviction_preserves_order_and_prior_snapshots():
    room = Room()
    expected = tuple(Message(i, f"M{i}") for i in range(1, 103))
    for entry in expected[:100]:
        assert room.append(entry.message) == entry.message_id

    saved = room.snapshot()
    assert saved == expected[:100]
    assert room.append("M101") == 101
    assert room.snapshot() == expected[1:101]
    assert room.snapshot() == expected[1:101]
    assert saved == expected[:100]
    assert room.append("M102") == 102
    assert room.snapshot() == expected[2:]


def test_rooms_are_independent():
    first = Room()
    for i in range(100):
        first.append(str(i))
    second = Room()
    assert second.snapshot() == ()
    assert second.append("new") == 1
    assert first.append("next") == 101


def test_simultaneous_appends():
    room = Room()
    start = Barrier(8)

    def send(text):
        start.wait(timeout=5)
        return room.append(text)

    with ThreadPoolExecutor(max_workers=8) as pool:
        pending = {pool.submit(send, str(i)): str(i) for i in range(8)}
        results = [(future.result(timeout=10), text) for future, text in pending.items()]

    assert sorted(number for number, _ in results) == list(range(1, 9))
    assert room.snapshot() == tuple(Message(*pair) for pair in sorted(results))
