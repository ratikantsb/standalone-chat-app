# Item 033 — Open one thread from either side

## Description

Implement [POST /threads](../../architecture/private-history.md#open-a-pair) from [Queue 004](../queue/queue-004.md#item-033-open-one-thread-from-either-side). Use the session as caller and accept one peer ID. Reads, sends and browser controls follow separately.

## Acceptance criteria

- Require the exact Origin and a live session. Reject query parameters, forged caller fields, invalid IDs, self and unknown peers without creating a thread.
- Return 200 with thread_id and caller-relative peer_id for both new and existing pairs. Disable caching. Report storage failures without leaking SQL or claiming success.
- Race opposite HTTP opens through separate SQLite connections. Verify both callers receive the same ID, one canonical row persists and subsequent opens reuse it.

## Dependencies

Items 025, 026, 031 and 032 provide session identity, lookup, the HTTP contract and SQLite constraints.

## Prediction and learner exercise

Predict two successes and one row. If both callers observe no existing thread, explain why a separate read followed by an unconditional insert can fail and how the second caller can obtain the winning ID.

## Implementation steps

1. Resolve the ordered pair within a transaction using bound parameters.
2. Add the HTTP handler with shared request validation and session checks.
3. Exercise conflicting requests, retries and failure paths. Update the interface documentation.

## Testing strategy

Use synthetic accounts, independent cookies and temporary file-backed SQLite. Synchronize two requests at the database boundary. Compare both responses with a fresh connection after commit.

## Testing prerequisites

### Required services and environment configuration

Windows PowerShell, Python 3.12 and writable temporary storage. Install with `.venv\Scripts\python.exe -m pip install -r requirements.txt`. SQLite is embedded. No external services, Docker, secrets, environment variables, configuration files or free ports for TestClient.

### Manual validation checklist and expected outcomes

- [ ] Build with `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`.
- [ ] Stop workers and run `.venv\Scripts\python.exe -m pytest -q`. Expect zero failures.
- [ ] Start the in-process application via `.venv\Scripts\python.exe -m pytest -q tests/test_accounts.py -k open_thread`. Check GET / returns 200.
- [ ] Sign in Alice and Bob separately. POST /threads with the other account's peer_id from each profile. Both responses must be 200 with one shared thread_id. Verify SELECT thread_id, account_low, account_high FROM threads returns one matching sorted pair.
- [ ] Verify anonymous 401, foreign Origin 403, self 422, missing peer 404 and storage error 503.
- [ ] Optional live check on free port 8000 with Uvicorn 0.58.0 in a disposable copy. Run `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Expect 200 from `curl.exe -i http://127.0.0.1:8000/`.

The automated checks combine service and application startup to isolate the database.

## Decisions & Trade-offs

Share the existing bounded JSON reader with credential endpoints. Check the session before reading, immediately before dispatch and after database work. A session lost during commit can yield 401 even if the pair was stored. Reopening the same pair after sign-in recovers it.

Use a parameterized INSERT ... SELECT from the peer account with ON CONFLICT limited to the sorted participant pair. Each connection takes the write path before selecting the stored ID, avoiding a race between checking absence and inserting. This costs a write transaction even on a repeat open. It keeps other constraint failures visible. The connection context commits before the handler can report success.

## Validation Results

2 January 2027 · Windows, Python 3.12, baseline 66b225b plus Item 033

- [x] Compilation passed. Both focused tests and all 122 suite tests passed with the existing Starlette TestClient deprecation warning.
- [x] GET / returned 200. [Tests](../../../tests/test_accounts.py) synchronized two independent SQLite connections at a barrier. Opposite opens and a retry returned one ID with the correct peer for each caller. A fresh connection found one sorted pair.
- [x] Verified 401, 403, 404, 413, 415 and 422 failures. An AFTER INSERT trigger forced an abort. The handler returned 503 storage_unavailable and zero rows remained.
- [x] Live replay used the [030 worker helper](../../experiments/030-lifecycle.py) and two independent HTTP clients on loopback. Register Alice and Bob, sign in separately, resolve each other, synchronize both POSTs and inspect the table. Restart on the same temporary file, sign back in and repeat. Four 200 responses shared one ID and one stored row across both starts.
- No seed data or UI screenshots required.

Update only Item 033 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Learning review

2 January 2027 · **Independent** on why a pair needs one thread. The learner explained that returning participants should find all messages together in the same history. **With hints** on concurrent opens. After reviewing the race, the learner chose to retrieve T1 and return success because Bob can use the existing conversation. Opening the thread and sending a message are separate operations.
