from collections import deque
from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class Message:
    message_id: int
    message: str


class Room:
    def __init__(self) -> None:
        self._messages: deque[Message] = deque(maxlen=100)
        self._next_id = 1
        self._lock = Lock()

    def append(self, message: str) -> int:
        with self._lock:
            message_id = self._next_id
            self._messages.append(Message(message_id, message))
            self._next_id += 1
            return message_id

    def snapshot(self) -> tuple[Message, ...]:
        with self._lock:
            return tuple(self._messages)
