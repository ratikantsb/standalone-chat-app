# Item 034 — Enforce membership on private operations

## Description

Build the shared [private history](../../architecture/private-history.md) guard for [Queue 004](../queue/queue-004.md#item-034-enforce-membership-on-private-operations). Use test-only operations until the public routes in 035 and 037.

## Acceptance criteria

- Authenticate from the session, validate write Origin and check either participant of the exact thread inside the operation transaction.
- Allow both members. Return identical 404s for outsiders and missing threads, 401 for expired sessions and 403 for foreign write Origins.
- Denials disclose no private data and leave rows unchanged. Withhold results on expiry during a read.

## Dependencies

Items 031–033 provide the contract, SQLite schema and canonical pairs.

## Prediction and learner exercise

Knowing the ID should give Cara no access. Explain what different errors for unknown and inaccessible threads would reveal and what changes when the session expires.

## Implementation steps

1. Add one transaction boundary for read and write membership checks.
2. Map authentication, authorization and storage failures to HTTP responses.
3. Exercise the access matrix and document integration.

## Testing strategy

Use three actual sessions and disposable SQLite data. Compare responses, operation execution and snapshots across independent connections.

## Testing prerequisites

### Required services and environment configuration

Windows, Python 3.12 and writable temporary storage. Install with `.venv\Scripts\python.exe -m pip install -r requirements.txt`. SQLite is embedded. No Docker, external services, environment variables, secrets, configuration files or free ports required for tests.

### Manual validation checklist and expected outcomes

- [ ] Compile with `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`.
- [ ] Stop workers and run `.venv\Scripts\python.exe -m pytest -q`. Expect no failures.
- [ ] Start the application in process with `.venv\Scripts\python.exe -m pytest -q tests/test_thread_membership.py`. GET / at logical origin http://127.0.0.1:8000 returns 200.
- [ ] Check member success, outsider and missing-thread 404s, expired 401s and foreign write Origin 403. Compare all three tables before and after denials.

TestClient combines service and application checks. For optional health inspection start Uvicorn 0.58.0 on free port 8000 with `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Expect 200 from `curl.exe -i http://127.0.0.1:8000/`.

## Decisions & Trade-offs

Use a single parameterized predicate on thread ID and either account column. Returning the same 404 for both misses avoids disclosing thread existence through the response. A callback keeps the operation in the same transaction as the check. The [integration notes](../../architecture/private-history.md#where-identity-becomes-permission) describe writer locking, read-only access and the distinction between rejecting access before dispatch and losing a session after commit.

The test app includes the account router and adds isolated probe routes. Production gains no temporary endpoints. Future message handlers must pass the checked thread ID to their own SQL.

## Validation Results

2 January 2027 · Windows, Python 3.12, baseline 35e256f plus Item 034

- [x] Compilation, all three [focused tests](../../../tests/test_thread_membership.py) and all 125 suite tests passed. One existing Starlette TestClient deprecation warning. GET / returned 200.
- [x] Alice and Bob opened a shared pair and each wrote and read through the guard. Both sender IDs matched the authenticated accounts. Cara had a valid independent session.
- [x] Cara and an unused ID produced byte-identical 404 bodies for each operation. Malformed IDs returned 422, missing and expired sessions 401 and an untrusted write Origin 403. No denied callback ran. All three tables matched the snapshots.
- [x] Expiring a session after fetching a private row suppressed the result with 401. Attempting a write through the read connection returned 503. Both probes left the database unchanged.
- Screenshots N/A. No UI changes.

Update only Item 034 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Learning review

2 January 2027 · **With hints** on concealing thread existence. Given a 403 for T1 and a 404 for T2, the learner identified that Cara could infer T1 exists. **Independent** on the expired-session case. The learner chose 401 because Cara's session no longer authenticates her.
