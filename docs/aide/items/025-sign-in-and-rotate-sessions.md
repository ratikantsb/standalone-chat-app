# 025 — Sign in and rotate revocable sessions

## Description

Authenticate local accounts and issue an expiring opaque cookie backed by revocable server state. Keep the account ID stable across sign-ins.

## Acceptance criteria

- Verify credentials against SQLite, reject cross-site submissions and return generic credential errors without exposing secrets.
- Set a protected cookie and enforce expiry on the server. Repeat sign-in replaces the presented session. Reject a copied old cookie and preserve independent profiles.
- Document the loopback cookie policy and verify session identity through HTTP. Leave logout and socket closure to 028.

## Implementation steps

1. Ask the learner to predict replay of the first cookie after a second sign-in and identify what stays stable.
2. Reuse the registration validator and hash budget. Compare worker-local sessions with durable session storage and implement issuance and lookup.
3. Test replay, isolation and expiry. Update only item 025 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use items 022–024, real Argon2id verification, disposable account files and controlled time for expiry. Adapt the checklist to HTTP cookies and worker state.

## Testing prerequisites

### Required services and environment

Windows PowerShell, Python 3.12.10 and embedded SQLite 3.49.1. Run `python -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt`. Use synthetic credentials only. No external services, Docker, secrets, environment variables or config files. TestClient needs writable temporary storage and asyncio loopback access.

### Manual validation checklist and expected outcomes

- [x] Stop Uvicorn. Run `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`, `.venv\Scripts\python.exe -m pytest -q tests/test_accounts.py` and `.venv\Scripts\python.exe -m pytest -q`.
- [x] In a disposable copy with free TCP 8000 run `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Check GET http://127.0.0.1:8000/ returns 200.
- [x] Follow the [account contract](../../architecture/local-accounts.md). Register once, sign in twice and compare account IDs and cookie values. Expect 200 for the current session and 401 for stale or expired cookies. Verify wrong credentials return 401 and foreign Origin returns 403. Stop with Ctrl+C.

## Decisions & Trade-offs

Use worker-local sessions because this build runs one process and signs in again after restart. SQLite stores durable identity. GET /session provides a direct replay check before lookup arrives in 026. Use a fixed 30-minute lifetime and 256 entries to bound local state. Rotation preserves other profiles. See the [cookie policy and diagram](../../architecture/local-accounts.md#sign-in-and-session-checks).

## Validation Results

1 January 2027 · Windows, Python 3.12, revision 22788d9 plus 025.

- [x] Compilation passed. All 19 account tests and 107 total tests passed. One existing Starlette httpx warning remains.
- [x] Disposable Uvicorn worker and SQLite started empty. GET / returned 200 and POST /accounts returned 201. Worker stopped after replay.
- [x] Incorrect password returned 401 and null Origin returned 403. Two sign-ins returned 200 with different cookies and the original ID. Replaying the first cookie returned 401 while the second returned 200. Captured worker output contained no tested password, hash or token markers.
- [x] [Tests](../../../tests/test_accounts.py) checked independent sessions, fixed expiry at 1800 seconds, capacity, restart and cookie attributes. No UI changes or screenshots.

## Learning review

1 January 2027 · **With hints** on rotation versus expiry. The learner recognized that a copied cookie could retain access after another sign-in. Access remains limited to the account’s permissions until revocation or expiry.

**With hints** on stable identity. The learner predicted data loss. Review clarified that messages can remain stored while references to the old account ID prevent the new identity from accessing them.
