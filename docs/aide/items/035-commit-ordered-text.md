# Item 035 — Commit ordered text messages over HTTP

## Description

Implement the [send contract](../../architecture/private-history.md#send-text) for [Queue 004](../queue/queue-004.md#item-035-commit-ordered-text-messages-over-http). History paging, browser controls and live delivery remain separate items.

## Acceptance criteria

- Require one trusted Origin, a valid session and membership. Accept only text in a bounded JSON object. Reject forged identity, malformed text and query arguments.
- Bind SQL parameters and atomically store message ID, checked thread, authenticated sender, position, UTC time and exact text.
- Return 201 and the six stored fields only after commit. Preserve order for tied timestamps. Different threads can each start at 1.
- Verify failed writes and denials return no success or private payload and leave no extra rows.

## Dependencies

Items 031–034 supply the API contract, schema, pair opening and transaction guard.

## Prediction and learner exercise

Expect distinct positions even when timestamps match. Explain how to establish order when both participants send in one millisecond and when the server can acknowledge success.

## Implementation steps

1. Validate the send envelope and text before database work.
2. Use the shared guard to allocate a position and insert the message.
3. Compare responses with committed rows and exercise authorization, bounds and failure paths.

## Testing strategy

Use temporary SQLite stores, real sessions and HTTP requests through TestClient. Fix the clock for tied sends, include SQL-like text and inspect results through a separate connection.

## Testing prerequisites

### Required services and environment configuration

Windows PowerShell, Python 3.12 and writable temporary storage. Install with `.venv\Scripts\python.exe -m pip install -r requirements.txt`. Embedded SQLite needs no service, Docker, configuration, environment variables or secrets. No listening ports required for TestClient.

### Manual validation checklist and expected outcomes

- [ ] Build with `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`.
- [ ] Stop workers and run `.venv\Scripts\python.exe -m pytest -q`. Expect no failures.
- [ ] Run `.venv\Scripts\python.exe -m pytest -q -k private_send` to start the application in process. GET / returns 200.
- [ ] POST /threads/{thread_id}/messages as each participant. Match each 201 with SELECT * FROM messages ORDER BY thread_id, position. Check positions 1 and 2 with tied times and literal text.
- [ ] Verify forged sender 422, foreign Origin 403, expired session 401, outsider 404 and storage failure 503. Check no extra messages.

TestClient combines application and service checks. Optional live check with port 8000 free and Uvicorn 0.58.0 in a disposable copy uses `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Expect 200 from `curl.exe -i http://127.0.0.1:8000/`.

## Decisions & Trade-offs

Use the existing BEGIN IMMEDIATE membership transaction for the per-thread maximum plus one and the parameterized insert. This avoids a separate counter and works for append-only history. Writers serialize across the SQLite file. Deleting the last row would require reconsidering position reuse. UTC milliseconds are for display. A UUID identifies each message independently of time.

The handler binds only validated text to the operation. The guard supplies the checked thread and authenticated sender. The connection context commits before the result reaches the HTTP handler. No automatic retry or recipient delivery guarantee is implied. See [send behavior](../../architecture/private-history.md#send-text).

## Validation Results

2 January 2027 · Windows, Python 3.12, baseline cdd7eb4 plus Item 035

- [x] Compilation, three [focused send tests](../../../tests/test_thread_membership.py) and all 128 suite tests passed with one existing Starlette TestClient deprecation warning. GET / returned 200.
- [x] A fixed timestamp yielded positions 1 and 2 for Alice and Bob and position 1 in another pair. Fresh connections confirmed all six fields, including surrounding whitespace, SQL-like text and 500 emoji. Forged senders, malformed bodies, invalid sessions, untrusted Origin and outsider writes left the snapshots unchanged.
- [x] A deferred foreign key violation triggered at commit returned 503 storage_unavailable. No message persisted.
- [x] Live replay used the [030 worker helper](../../experiments/030-lifecycle.py) with access logging off and three independent HTTP clients in a disposable store. Alice and Bob sent identical synthetic text and received 201 twice. Cara received 404. After shutdown the two SQLite rows matched the complete responses. The captured worker output contained none of the tested message, password or three cookie values.
- Seed data and screenshots N/A. No UI changes.

Update only Item 035 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Learning review

2 January 2027 · **Independent** on acknowledgement timing. The learner explained that INSERT can succeed while the transaction still fails, so 201 must wait for a successful commit. **With hints** on ordering. The learner proposed a database row ID. We reviewed how the application uses a per-thread position to order tied timestamps and a random UUID to identify each message.
