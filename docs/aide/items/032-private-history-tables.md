# Item 032 — Add private thread and message tables

## Description

Extend the existing SQLite store for [Queue 004](../queue/queue-004.md#item-032-add-private-thread-and-message-tables) using the [private history contract](../../architecture/private-history.md). This item covers persistence and integrity. HTTP routes follow separately.

## Acceptance criteria

- New stores contain three empty strict tables. Account-only stores retain IDs, handles and hashes. Repeated initialization preserves threads and messages.
- Enforce distinct participants, one thread per unordered pair, valid unique thread and message IDs, and positive browser-safe positions unique within each thread.
- Enable foreign keys on every store connection and reject orphan rows. Diagram keys and document integrity boundaries.

## Dependencies

Items 023 and 031 supply the account schema and HTTP field definitions.

## Prediction and learner exercise

Predict a single stored pair for opposite participant orders. Explain how to enforce this while allowing position 1 in two separate threads. Compare database enforcement with checking for duplicates in application code before insertion.

## Implementation steps

1. Centralize connection setup and extend startup without rewriting accounts.
2. Verify clean startup, upgrade, repeated startup and invalid SQL writes.
3. Document the schema, failure evidence and remaining authorization work.

## Testing strategy

Use temporary file-backed databases and independent connections. Insert rows directly to isolate SQLite constraints from future handler validation. Reopen the application through TestClient.

## Testing prerequisites

### Required services and environment configuration

Windows PowerShell, Python 3.12 and writable temporary storage. Run `.venv\Scripts\python.exe -m pip install -r requirements.txt`. SQLite with STRICT support is embedded. No external services, Docker, secrets, environment variables, configuration files or free ports required for tests.

### Manual validation checklist and expected outcomes

- [ ] Compile with `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`.
- [ ] Stop workers and run `.venv\Scripts\python.exe -m pytest -q`. Expect zero failures.
- [ ] Run `.venv\Scripts\python.exe -m pytest -q tests/test_account_store.py tests/test_accounts.py`. TestClient starts the application in process. GET / must return 200.
- [ ] Verify accounts, threads and messages start empty, existing rows survive startup and invalid inserts raise IntegrityError. Check PRAGMA foreign_keys returns 1 and PRAGMA foreign_key_check returns zero rows.
- [ ] Optional live check in a disposable copy with port 8000 free. Start Uvicorn 0.58.0 with `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Expect HTTP 200 from `curl.exe -i http://127.0.0.1:8000/`.

The automated service and application checks share one TestClient lifespan to avoid changes to the developer database.

## Decisions & Trade-offs

The [schema diagram](../../architecture/private-history.md#sqlite-schema) shows both participant references and message ownership. Ordered account IDs and a unique pair encode an unordered set of two with no extra membership table. This design is specific to pairs. Database uniqueness covers competing writers even if both previously saw no row.

Enable foreign keys on each connection before a transaction starts. Explicit BEGIN covers all startup DDL. Existing account tables remain untouched. Foreign keys check existence. Items 034 and 035 still need to authorize senders and allocate positions transactionally.

An initial negative test exposed a length bypass. On SQLite 3.49.1, replacing NUL with a printable character before measuring a three-character string containing NUL still yielded length 1. Reject embedded NUL explicitly and document the corresponding 422 for future sends.

## Validation Results

2 January 2027 · Windows, Python 3.12, SQLite 3.49.1, b3183b4 plus Item 032

- [x] Started a disposable Uvicorn worker twice in succession over the accounts DDL from b3183b4 with one synthetic account. GET / returned 200 twice. The ID, handle and hash stayed identical. Both new tables stayed empty and foreign_key_check returned no rows.
- [x] Clean startup created three empty tables. The upgrade test preserved three accounts, two threads and two messages across initialization. Separate connections reported foreign_keys = 1. Invalid IDs, pairs, references, positions and text raised IntegrityError.
- [x] Compilation, 36 focused tests and all 120 suite tests passed after the NUL fix. One existing Starlette TestClient deprecation warning.
- Screenshots N/A. No UI changes.

Update only Item 032 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Learning review

2 January 2027 · **Independent** on the unordered pair model. The learner identified an order-insensitive set of two users. **With hints** on position uniqueness. The proposed ID primary key permits two distinct message IDs at the same position. Reviewed the composite constraint on thread_id and position. Independent application to another example remains pending.
