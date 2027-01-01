import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier
from uuid import UUID

import pytest

from account_store import connection, create_account, initialize, normalize_handle


def test_upgrade_accounts_only_and_reopen_history(tmp_path):
    path = tmp_path / "legacy.sqlite3"
    alice, bob, cara = ("1" * 32, "2" * 32, "3" * 32)
    accounts = [(alice, "alice", "hash-a"), (bob, "bob", "hash-b"), (cara, "cara", "hash-c")]
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE accounts (
            account_id TEXT PRIMARY KEY, handle TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL) STRICT""")
        db.executemany("INSERT INTO accounts VALUES (?, ?, ?)", accounts)
        original = db.execute("SELECT sql FROM sqlite_schema WHERE name='accounts'").fetchone()

    initialize(path)
    threads = [("a" * 32, alice, bob), ("b" * 32, bob, cara)]
    time = "2027-01-02T08:30:00.000Z"
    messages = [("c" * 32, threads[0][0], alice, 1, time, "hello"),
                ("d" * 32, threads[1][0], cara, 1, time, "😀" * 500)]
    with connection(path) as db:
        assert db.execute("PRAGMA foreign_keys").fetchone() == (1,)
        db.executemany("INSERT INTO threads VALUES (?, ?, ?)", threads)
        db.executemany("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", messages)

    initialize(path)
    with connection(path) as db:
        assert db.execute("PRAGMA foreign_keys").fetchone() == (1,)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT sql FROM sqlite_schema WHERE name='accounts'").fetchone() == original
        assert db.execute("SELECT * FROM accounts ORDER BY account_id").fetchall() == accounts
        assert db.execute("SELECT * FROM threads ORDER BY thread_id").fetchall() == threads
        assert db.execute("SELECT * FROM messages ORDER BY message_id").fetchall() == messages


def test_private_history_constraints(tmp_path):
    path = tmp_path / "store.sqlite3"
    initialize(path)
    alice, bob, cara = sorted(create_account(path, name, "hash") for name in ("alice", "bob", "cara"))
    first, second, missing = "a" * 32, "b" * 32, "f" * 32
    with connection(path) as db:
        insert_thread = "INSERT INTO threads VALUES (?, ?, ?)"
        db.execute(insert_thread, (first, alice, bob))
        for row in [
            (second, alice, alice), (second, bob, alice), (second, alice, bob),
            (second, alice, missing), (first, alice, cara), ("bad", alice, cara),
            ("A" * 32, alice, cara), (second + "\0", alice, cara),
        ]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(insert_thread, row)
        db.execute(insert_thread, (second, alice, cara))

        insert_message = "INSERT INTO messages VALUES (:id, :thread, :sender, :pos, :time, :text)"
        valid = dict(id="c" * 32, thread=first, sender=alice, pos=1,
                     time="2027-01-02T08:30:00.000Z", text="hello")
        db.execute(insert_message, valid)
        candidate = dict(valid, id="d" * 32, pos=2)
        for changes in [
            dict(id=valid["id"], thread=second), dict(id=""), dict(id="g" * 32),
            dict(thread=missing), dict(sender=missing), dict(pos=1), dict(pos=0),
            dict(pos=-1), dict(pos=1.5), dict(pos=9007199254740992), dict(time=""),
            dict(text=None), dict(text=""), dict(text="a\0b"), dict(text="b" * 501),
        ]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(insert_message, candidate | changes)
        db.execute(insert_message, candidate)
        assert db.execute("SELECT count(*) FROM messages").fetchone() == (2,)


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
