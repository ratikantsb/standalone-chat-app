"""File-backed account storage for the local account application."""

import re
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4


def normalize_handle(handle: str) -> str:
    if not isinstance(handle, str) or not re.fullmatch(r"[A-Za-z0-9_]{3,32}", handle):
        raise ValueError("Invalid handle")
    return handle.lower()


def initialize(path: Path) -> None:
    with closing(sqlite3.connect(path)) as db:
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


def create_account(path: Path, handle: str, password_hash: str) -> str | None:
    """Store an already encoded hash. Return None only for a handle conflict."""
    normalized = normalize_handle(handle)
    account_id = uuid4().hex
    with closing(sqlite3.connect(path)) as db, db:
        result = db.execute(
            """INSERT INTO accounts (account_id, handle, password_hash)
               VALUES (?, ?, ?) ON CONFLICT(handle) DO NOTHING""",
            (account_id, normalized, password_hash),
        )
        return account_id if result.rowcount else None


def credentials(path: Path, handle: str) -> tuple[str, str] | None:
    with closing(sqlite3.connect(path)) as db:
        return db.execute(
            "SELECT account_id, password_hash FROM accounts WHERE handle = ?",
            (normalize_handle(handle),),
        ).fetchone()


def find_peer(path: Path, handle: str, caller_id: str) -> tuple[str, str] | None:
    with closing(sqlite3.connect(path)) as db:
        return db.execute(
            "SELECT account_id, handle FROM accounts WHERE handle = ? AND account_id <> ?",
            (handle, caller_id),
        ).fetchone()
