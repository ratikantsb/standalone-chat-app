# 023 — Create the SQLite account store

## Description

Initialize a local account database when the isolated account application starts. Persist a stable ID, normalized handle and encoded password hash for each account. Registration and hashing belong to 024.

## Acceptance criteria

- Document handle length, alphabet, normalization and collision behavior. Enforce canonical storage and uniqueness in SQLite.
- Initialize twice without losing rows. Reject conflicting inserts without changing the original record. Reopen the file and verify distinct, unchanged account IDs.
- Keep the database out of Git and tests independent of user data. Preserve the 022 route boundaries.

## Implementation steps

1. Predict the outcome of two clients checking the same handle before either inserts. Ask the learner where the conflict should be resolved.
2. Define the schema, parameterized insert and account startup integration. Document replay and constraints.
3. Exercise disposable files and run regressions. Update only 023 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use [022](022-isolate-account-application.md) and Python 3.12.10 with bundled SQLite 3.49.1. Adapt validation to real temporary files so reopening exercises persistence. Use synthetic hash placeholders only.

## Testing prerequisites

### Required services and environment

Windows PowerShell, writable working directory and temporary storage. Run `python -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt`. SQLite is embedded. No Docker, external services, environment variables, secrets or config files. TestClient starts the application in process. Windows asyncio requires loopback access.

### Manual validation checklist and expected outcomes

- [x] With Uvicorn stopped run `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`.
- [x] Run `.venv\Scripts\python.exe -m pytest -q tests/test_account_store.py tests/test_accounts.py` then `.venv\Scripts\python.exe -m pytest -q`.
- [x] Verify fresh startup creates one empty accounts table, collisions fail, boundary cases pass and IDs survive a second initialization and reopen.
- [x] Confirm GET / returns 200 and POST /accounts remains unavailable. For optional browser replay use a fresh working copy with free port 8000 and run `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Open http://127.0.0.1:8000/ then stop with Ctrl+C.

## Decisions & Trade-offs

Use UUID4 hex IDs so future profile changes can leave identity intact. The [store contract](../../architecture/local-accounts.md#sqlite-account-store) limits handles to 3–32 ASCII letters, digits and underscores, stored lowercase. This keeps comparison simple and excludes international handles for now. SQLite checks canonical values even for direct inserts. A unique constraint resolves competing writes without requiring every caller to share a lock.

Initialize from the account lifespan in a worker thread. Short-lived connections keep ownership local. Tests substitute a temporary database path. A first run had seven fixture errors after patching Starlette state. Moving the path to a module constant restored test isolation.

## Validation Results

1 January 2027 · Windows, Python 3.12.10 and SQLite 3.49.1 at baseline 5c4737c plus item 023.

- [x] Compilation passed. 19 focused tests and all 96 suite tests passed. The existing Starlette httpx deprecation warning remains.
- [x] TestClient startup created one empty accounts table with no seeds. GET / returned 200, POST /accounts returned 404 and the lab remained isolated. No UI or screenshot changes.
- [x] [Store tests](../../../tests/test_account_store.py) preserved two IDs and hash placeholders after repeated initialization and reopen. Two synchronized writers on separate connections produced one account and one conflict. Invalid handles, noncanonical direct writes and missing hashes failed.

## Learning review

1 January 2027 · **With hints** on competing writes. The learner proposed a lock. A shared lock covering the check through commit can serialize cooperating callers. Once both checks have passed, serializing inserts alone cannot enforce uniqueness. The database constraint covers every writer. Independent retest pending.
