# Item 036 — Prove rollback and concurrent write isolation

## Description

Exercise [queue 004](../queue/queue-004.md) through the real private send handler. Predict that only the writer sees an uncommitted insert and competing writers allocate different positions.

## Acceptance criteria

- Observe the inserted row inside its transaction and the original snapshot outside. Force a SQLite error before commit, require only 503 storage_unavailable and unchanged storage, then successfully reuse position 1.
- Race two members for 30 rounds. Match all 60 distinct 201 IDs and complete payloads to stored rows at positions 1–60. Explain contention and connection limits.

## Implementation steps

1. Wrap the real insert for one request and inspect both connections before raising.
2. Synchronize two open connections before writer reservation. Verify each authenticated response and compare against a fresh ordered query.
3. Record evidence and update only item 036 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use Items 032–035 and the pair fixture in tests/test_thread_membership.py. Three default pages of 20 define the workload. Cursor reads belong to 037. Adapt the service checklist to in-process HTTP with synthetic accounts and temporary SQLite files.

## Testing prerequisites and manual validation checklist

Windows, Python 3.12 and .venv dependencies from requirements.txt. Stop Uvicorn. No external services, Docker, ports, secrets, environment variables or config files required.

- [ ] Build with `.\.venv\Scripts\python.exe -m compileall -q main.py accounts.py account_store.py tests`.
- [ ] Run `.\.venv\Scripts\python.exe -m pytest -q tests/test_thread_membership.py -k isolation` then the full suite without the path and filter.
- [ ] Confirm TestClient starts the app and GET / returns 200. No separate service startup needed.
- [ ] Check the expected 503 then 201 and compare snapshots and ordered rows as specified above.

## Decisions & Trade-offs

Wrap the real insert in the test so a second connection can read before the exception unwinds the transaction. A check only after rollback could miss a dirty read. The connection context rolls back on error and closes the handle before the handler returns 503. No production fault switch is needed.

Synchronize before BEGIN IMMEDIATE. A barrier after reservation would make the first writer wait for a second writer that cannot enter. SQLite allows one writer per database file, even across different threads of conversation. The next writer computes MAX(position) after obtaining the reservation, so it sees the previous commit. A busy wait can time out and produce 503. No fairness or throughput guarantee follows from this run.

Each operation opens and closes its own connection in one worker thread. More connections consume handles and worker capacity while waiting for the same writer slot. This test covers two concurrent writers in one process and measures no maximum connection count. Compare by position because completion order may differ and timestamps can tie.

## Learning review

2 January 2027 · **Independent** on both predictions. The learner correctly predicted that Bob cannot see Alice's uncommitted row and receives position 1 after rollback. The rollback leaves the thread empty, so the next position calculation starts at 1.

**Needs practice** on lock timeouts. The learner predicted 201. If BEGIN IMMEDIATE times out, Bob never obtains the write lock or inserts a row. The [handler](../../../accounts.py#L189) maps the SQLite error to 503 storage_unavailable. A 201 requires a successful commit.

## Validation Results

2 January 2027 · [Regression tests](../../../tests/test_thread_membership.py)

- [x] TestClient started successfully and GET / returned 200.
- [x] Only the writer observed the pending row. The failed POST returned 503 storage_unavailable with all three tables unchanged. The next POST returned 201 at position 1 with a new ID.
- [x] All 60 responses returned 201 with distinct IDs. Every field matched the ordered rows at positions 1–60.
- [x] Compilation passed. Windows denied pytest setup in the sandbox. Outside it both focused tests and all 130 suite tests passed with one existing Starlette TestClient deprecation warning.
- External services, seed data and screenshots N/A.
