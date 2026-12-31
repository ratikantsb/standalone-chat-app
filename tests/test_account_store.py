import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier
from uuid import UUID

import pytest

from account_store import create_account, initialize, normalize_handle


def test_reopen_preserves_identity_and_hash(tmp_path):
    path = tmp_path / "store.sqlite3"
    initialize(path)
    first = create_account(path, "Ab_", "synthetic'one")
    second = create_account(path, "B2" * 16, "synthetic-two")
    assert first != second
    assert UUID(first).version == UUID(second).version == 4
    assert create_account(path, "aB_", "replacement") is None
    initialize(path)
    with closing(sqlite3.connect(path)) as db:
        assert db.execute(
            "SELECT account_id, handle, password_hash FROM accounts ORDER BY handle"
        ).fetchall() == [
            (first, "ab_", "synthetic'one"),
            (second, "b2" * 16, "synthetic-two"),
        ]


def test_competing_inserts_have_one_winner(tmp_path):
    path = tmp_path / "race.sqlite3"
    initialize(path)
    ready = Barrier(2)

    def register(handle):
        ready.wait(timeout=5)
        return create_account(path, handle, "synthetic")

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(register, ["Alice", "alice"]))
    assert results.count(None) == 1
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT account_id FROM accounts").fetchall() == [
            (value,) for value in results if value is not None
        ]


@pytest.mark.parametrize("handle", ["", "ab", "a" * 33, " abc", "abc\n", "a-b", "café", "abc\0x"])
def test_invalid_handles_rejected_by_both_layers(tmp_path, handle):
    with pytest.raises(ValueError):
        normalize_handle(handle)
    path = tmp_path / "store.sqlite3"
    initialize(path)
    with closing(sqlite3.connect(path)) as db, pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO accounts VALUES ('id', ?, 'synthetic')", (handle,))


def test_database_rejects_noncanonical_handle_and_missing_hash(tmp_path):
    path = tmp_path / "store.sqlite3"
    initialize(path)
    with closing(sqlite3.connect(path)) as db, pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO accounts VALUES ('id', 'Alice', 'synthetic')")
    for missing in ("", None):
        with pytest.raises(sqlite3.IntegrityError):
            create_account(path, "alice", missing)
