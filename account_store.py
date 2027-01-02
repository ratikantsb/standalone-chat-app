"""File-backed account storage for the local account application."""

import re
import sqlite3
from collections.abc import Callable
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


def normalize_handle(handle: str) -> str:
    if not isinstance(handle, str) or not re.fullmatch(r"[A-Za-z0-9_]{3,32}", handle):
        raise ValueError("Invalid handle")
    return handle.lower()


@contextmanager
def connection(path: Path):
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db


def initialize(path: Path) -> None:
    with connection(path) as db:
        # Include DDL in one transaction on both clean startup and upgrade.
        db.execute("BEGIN")
        db.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                account_id TEXT PRIMARY KEY,
                handle TEXT NOT NULL UNIQUE CHECK (
                    length(handle) BETWEEN 3 AND 32
                    AND instr(handle, char(0)) = 0
                    AND handle NOT GLOB '*[^a-z0-9_]*'
                ),
                password_hash TEXT NOT NULL CHECK (length(password_hash) > 0)
            ) STRICT
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS threads (
                thread_id TEXT PRIMARY KEY CHECK (
                    length(thread_id) = 32 AND instr(thread_id, char(0)) = 0
                    AND thread_id NOT GLOB '*[^0-9a-f]*'
                ),
                account_low TEXT NOT NULL REFERENCES accounts(account_id),
                account_high TEXT NOT NULL REFERENCES accounts(account_id),
                CHECK (account_low < account_high),
                UNIQUE (account_low, account_high)
            ) STRICT
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY CHECK (
                    length(message_id) = 32 AND instr(message_id, char(0)) = 0
                    AND message_id NOT GLOB '*[^0-9a-f]*'
                ),
                thread_id TEXT NOT NULL REFERENCES threads(thread_id),
                sender_id TEXT NOT NULL REFERENCES accounts(account_id),
                position INTEGER NOT NULL CHECK (position BETWEEN 1 AND 9007199254740991),
                created_at TEXT NOT NULL CHECK (length(created_at) > 0),
                text TEXT NOT NULL CHECK (
                    instr(text, char(0)) = 0 AND length(text) BETWEEN 1 AND 500
                ),
                UNIQUE (thread_id, position)
            ) STRICT
        """)


def create_account(path: Path, handle: str, password_hash: str) -> str | None:
    """Store an already encoded hash. Return None only for a handle conflict."""
    normalized = normalize_handle(handle)
    account_id = uuid4().hex
    with connection(path) as db:
        result = db.execute(
            """INSERT INTO accounts (account_id, handle, password_hash)
               VALUES (?, ?, ?) ON CONFLICT(handle) DO NOTHING""",
            (account_id, normalized, password_hash),
        )
        return account_id if result.rowcount else None


def open_thread(path: Path, caller_id: str, peer_id: str) -> str | None:
    pair = sorted((caller_id, peer_id))
    with connection(path) as db:
        # Write first so competing opens serialize before reading the winning ID.
        db.execute(
            """INSERT INTO threads (thread_id, account_low, account_high)
               SELECT ?, ?, ? FROM accounts WHERE account_id = ?
               ON CONFLICT(account_low, account_high) DO NOTHING""",
            (uuid4().hex, *pair, peer_id),
        )
        row = db.execute(
            "SELECT thread_id FROM threads WHERE account_low = ? AND account_high = ?",
            pair,
        ).fetchone()
    return row[0] if row else None


def credentials(path: Path, handle: str) -> tuple[str, str] | None:
    with connection(path) as db:
        return db.execute(
            "SELECT account_id, password_hash FROM accounts WHERE handle = ?",
            (normalize_handle(handle),),
        ).fetchone()


class ThreadNotFound(Exception):
    """The caller has no visible thread with this ID."""


def run_thread_operation(path: Path, caller_id: str, thread_id: str, write: bool,
                         operation: Callable[[sqlite3.Connection, str, str], object]):
    """Run a synchronous operation with the checked thread and authenticated caller."""
    with connection(path) as db:
        if not write:
            db.execute("PRAGMA query_only = ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        member = db.execute(
            """SELECT 1 FROM threads
               WHERE thread_id = ? AND ? IN (account_low, account_high)""",
            (thread_id, caller_id),
        ).fetchone()
        if member is None:
            raise ThreadNotFound
        return operation(db, thread_id, caller_id)


MAX_POSITION = 9_007_199_254_740_991


def read_history(db: sqlite3.Connection, thread_id: str, _caller_id: str, *,
                 before: int, limit: int) -> dict:
    cursor = db.cursor()
    cursor.row_factory = sqlite3.Row
    rows = cursor.execute(
        """SELECT message_id, thread_id, sender_id, position, created_at, text
           FROM messages WHERE thread_id = ? AND position < ?
           ORDER BY position DESC LIMIT ?""",
        (thread_id, before, limit + 1),
    ).fetchall()
    return {
        "messages": [dict(row) for row in rows[:limit]],
        "next_before": rows[limit - 1]["position"] if len(rows) > limit else None,
    }


def message_time() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def insert_message(db: sqlite3.Connection, thread_id: str, caller_id: str, *, text: str) -> dict:
    """Allocate under the write reservation held by run_thread_operation."""
    position = db.execute(
        "SELECT COALESCE(MAX(position), 0) + 1 FROM messages WHERE thread_id = ?",
        (thread_id,),
    ).fetchone()[0]
    message = {
        "message_id": uuid4().hex,
        "thread_id": thread_id,
        "sender_id": caller_id,
        "position": position,
        "created_at": message_time(),
        "text": text,
    }
    db.execute(
        """INSERT INTO messages (message_id, thread_id, sender_id, position, created_at, text)
           VALUES (:message_id, :thread_id, :sender_id, :position, :created_at, :text)""",
        message,
    )
    return message


def find_peer(path: Path, handle: str, caller_id: str) -> tuple[str, str] | None:
    with connection(path) as db:
        return db.execute(
            "SELECT account_id, handle FROM accounts WHERE handle = ? AND account_id <> ?",
            (handle, caller_id),
        ).fetchone()
