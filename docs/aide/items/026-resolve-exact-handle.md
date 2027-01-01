# 026 — Resolve an exact handle for a signed-in user

## Description

Let an authenticated caller select one other local account by its full normalized handle. Keep the shared room, account directory and conversation access outside this interface.

## Acceptance criteria

- GET /accounts/lookup accepts one handle and returns only the peer's stable account ID and canonical handle.
- Reject missing, invalid, rotated and expired sessions. Reject ambiguous input and prevent prefix, wildcard and list queries.
- Verify success and failure responses disclose no password hashes, cookies or session details.

## Implementation steps

1. Ask the learner to predict the fields Alice needs to select Bob and whether lookup grants conversation access.
2. Reuse 025 session checks and 023 normalization. Compare exact equality with prefix search and project only public columns.
3. Test and document HTTP behavior. Update only 026 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use [023 storage](023-create-sqlite-account-store.md), [024 registration](024-register-accounts.md) and [025 sessions](025-sign-in-and-rotate-sessions.md). Exercise the actual routes with disposable accounts. Adapt expiry testing to a controlled clock and check the response field set exactly.

## Testing prerequisites

### Required services and environment

Windows PowerShell, Python 3.12.10 and embedded SQLite 3.49.1. Run `python -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt`. No external services, Docker, secrets, environment variables or configuration files. Use writable temporary storage, synthetic credentials and asyncio loopback access.

### Manual validation checklist and expected outcomes

- [x] With Uvicorn stopped run `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`, `.venv\Scripts\python.exe -m pytest -q tests/test_accounts.py` and `.venv\Scripts\python.exe -m pytest -q`.
- [x] In a disposable copy with free TCP 8000 start `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. GET http://127.0.0.1:8000/ should return 200.
- [x] Follow the [account guide](../../architecture/local-accounts.md) to register Alice and Bobby and sign in as Alice. Verify Bobby's ID against registration, 404 for Bob and unknown handles, 401 without a session or after expiry and no directory at GET /accounts. Stop with Ctrl+C.

## Decisions & Trade-offs

Use the [exact lookup contract](../../architecture/local-accounts.md#exact-peer-lookup). Equality keeps underscores literal. Exclude the caller because selection targets another account. Project only the two public fields in SQL so the password hash never enters the lookup handler. Recheck the session after asynchronous I/O. Exact queries still let a signed-in caller confirm a guessed handle.

## Validation Results

1 January 2027 · Windows, Python 3.12, baseline 6e866bf plus item 026.

- [x] Compilation, 22 account tests and all 110 suite tests passed. The existing Starlette httpx deprecation warning remains.
- [x] A temporary Uvicorn worker with empty SQLite returned 200 for GET /. Registered Alice and Bobby without seeds. Anonymous lookup returned 401. Alice's mixed-case lookup returned exactly Bobby's ID and canonical handle. GET /accounts returned 405.
- [x] Prefix, unknown handle, underscore pattern and self returned 404. An asterisk returned 422. No lookup set a cookie. With access logs disabled, captured worker output contained none of the tested password, token, hash or mixed-case query markers. Worker stopped.
- [x] [TestClient checks](../../../tests/test_accounts.py) covered revoked and invalid cookies, expiry during lookup, ambiguous fields and generic database failure. No UI change or screenshot.

## Learning review

1 January 2027 · **Independent** on authorization. The learner correctly explained that finding Bob does not grant access to his conversations. The response field selection was supplied during implementation.
