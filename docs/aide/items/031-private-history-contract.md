# Item 031 — Trace identity into the private history contract

## Description

Connect the [account lifecycle](030-account-lifecycle.md) to [Queue 004](../queue/queue-004.md#item-031-trace-identity-into-the-private-history-contract). Specify how callers open a pair, send text and page through history. Exercise today's account boundary with three identities. Storage and routes start in Items 032–037.

## Acceptance criteria

- Trace HTTP and socket routing, session checks, failure responses, restart and the point where thread membership must be checked.
- Define requests, results, limits, ordering, pagination and errors for all three operations.
- Show two distinct callers can resolve the same peer. Contrast the expected access for members and an outsider who guesses a thread ID. Separate observed behavior from future checks.
- Revisit the pending learning exercise and record evidence without inferring understanding from tests.

## Prediction and learner exercise

Alice and Cara should both resolve Bob. Only Alice belongs to the example Alice/Bob thread alongside Bob. Predict the read, send and socket outcomes for Cara before and after restart. Explain which server data supports each decision and why hiding a thread ID is insufficient.

## Dependencies

Items 025–030 provide the session, exact lookup, socket admission and restart baseline. Use the Stage 4 roadmap and existing local text rules.

## Implementation steps

1. Trace current guards and compare resource checks with relying on peer selection.
2. Write the HTTP contract and a three-account access matrix.
3. Exercise independent sessions against the account build and link the results.

## Testing strategy

Use real registration, sign-in, lookup and WebSocket handlers through FastAPI TestClient. Compare IDs across sessions and restart on the same disposable SQLite file. Review planned cases separately from executable results.

## Testing prerequisites

### Required services and environment configuration

Windows PowerShell, Python 3.12 and writable temporary storage. Install with `.venv\Scripts\python.exe -m pip install -r requirements.txt`. SQLite is embedded. No external services, Docker, configuration files, secrets, environment variables or free ports are needed for TestClient. Its logical origin is http://127.0.0.1:8000.

### Manual validation checklist and expected outcomes

- [ ] Build with `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`.
- [ ] Stop workers and run `.venv\Scripts\python.exe -m pytest -q`. Expect zero failures.
- [ ] Start the in-process service and application with `.venv\Scripts\python.exe -m pytest -q tests/test_accounts.py -k three_account`. Expect GET / 200.
- [ ] Confirm three distinct session identities, equal Bob lookup results for Alice and Cara and an accepted Cara socket that rejects an application frame.
- [ ] Check stale cookie rejection and stable account identity on fresh startup. Compare the proposed read and write outcomes with the contract matrix.

The service and health checks run inside the test to avoid touching the developer database. For optional manual inspection reserve port 8000 and start Uvicorn 0.58.0 with `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Run `curl.exe -i http://127.0.0.1:8000/` and expect 200.

## Decisions & Trade-offs

The [private history contract](../../architecture/private-history.md) uses the session for identity and stored participants for permission. A selected peer can appear in many pairs. Matching both thread and caller avoids trusting the browser's selection. The same 404 for unknown and inaccessible threads limits disclosure.

Reuse the existing 4096-byte body cap and 500-code-point text rule. Default pages to 20 with a maximum of 50 to bound reads. Use exclusive positions within the browser's exact integer range so concurrent inserts and tied timestamps do not shift older pages. These are proposed Stage 4 defaults. The current application behavior is unchanged.

## Validation Results

2 January 2027 · Windows, Python 3.12, revision 4ae4c51 plus Queue 004 and Item 031

- [x] Compilation, focused test and all 118 tests passed. One existing Starlette TestClient deprecation warning. GET / returned 200.
- [x] [Three-account test](../../../tests/test_accounts.py) registered distinct Alice, Bob and Cara identities. Alice and Cara retrieved the same Bob ID. Bob resolved Alice. Cara connected and received 1008 on an unsupported history frame. After lifespan restart her old cookie gave HTTP 401 and socket denial. Fresh login restored her ID.
- [x] Reviewed open, send and read against the [access matrix](../../architecture/private-history.md#acceptance-matrix-for-the-planned-routes). Actual outsider denial requires the future thread routes and stored membership. The frame rejection applies to all users.
- Seed data and screenshots are N/A. No UI changes.

Update only Item 031 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Learning review

2 January 2027 · **Independent** on the membership rule. The learner explained that Cara must be denied reads and sends because she is outside the pair, and that restarting the worker must preserve that permission rule.

**With hints** on session loss. After reviewing where the worker stores sessions, the learner correctly concluded that the old cookie fails authentication and users must sign in again after each worker restart.

**With hints** on socket admission. After discussion, the learner correctly allowed Cara to connect without existing memberships. Opening a new thread will use HTTP. Socket admission checks the session, Origin and capacity separately from thread authorization.
