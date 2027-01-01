# 024 — Register accounts with protected passwords

## Description

Implement POST /accounts on the isolated local application using [023 storage](023-create-sqlite-account-store.md). Keep sessions and browser forms for later items.

## Acceptance criteria

- Enforce same-origin JSON requests and bounded input before hashing.
- Measure and pin a maintained Argon2id implementation. Verify two registrations, separate salts, correct and incorrect password checks, and a normalized conflict without overwriting data.
- Check disposable SQLite data, HTTP responses and captured diagnostics for credential leaks.

## Implementation steps

1. Compare library profiles on the laptop. Ask the learner to predict equal-password storage and verification.
2. Implement validation, bounded hashing off the event loop and insertion through the existing store.
3. Test success and failure paths and document the contract. Update only 024 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use Windows Python 3.12.10, SQLite 3.49.1 and the account build from 022–023. Adapt checks to real hashing and temporary databases. Use only synthetic inputs.

## Testing prerequisites

### Required services and environment

From the repository root run `python -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe -m pip check`. No external services, Docker, secrets, custom variables or configuration files. Tests need writable temp storage and asyncio loopback access.

### Manual validation checklist and expected outcomes

- [x] With Uvicorn stopped run `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests` and `.venv\Scripts\python.exe -m pytest -q`.
- [x] Run `.venv\Scripts\python.exe -m pytest -q tests/test_accounts.py`. TestClient starts the app. Check two 201 responses, one 409, rejected origins, invalid inputs and two verifiable hashes with no plaintext passwords.
- [x] For HTTP replay use a disposable working copy and free TCP 8000. Start `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`. Check GET http://127.0.0.1:8000/ returns 200. Follow the [contract](../../architecture/local-accounts.md) then stop with Ctrl+C.

## Decisions & Trade-offs

Pin [argon2-cffi 25.1.0](https://argon2-cffi.readthedocs.io/en/stable/api.html) and its dependencies. Use PasswordHasher defaults and library-generated salts. For each profile, time three sequential hash and verify pairs with time.perf_counter on the same synthetic string. Compare the default with the lighter [OWASP Argon2id profile](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).

| KiB / iterations / parallelism | Hash ms | Verify ms |
|---|---|---|
| 65536 / 3 / 4 | 124.7, 134.5, 133.5 | 131.1, 137.1, 133.0 |
| 19456 / 2 / 1 | 51.2, 30.5, 62.5 | 55.8, 50.1, 51.8 |

The default fit the local two-user workload. Two concurrent calls budget about 128 MiB of Argon2 memory plus overhead. This was a short sequential timing sample, not a load test. Use the [registration contract](../../architecture/local-accounts.md#registration) for limits. Stream the body before parsing and return fixed errors to avoid reflecting credentials. The exact Origin check covers browser requests and establishes no identity.

## Validation Results

1 January 2027 · Windows, Python 3.12, revision 5e337a8 plus item 024.

- [x] pip check and compilation passed. 15 account tests and all 103 suite tests passed with the existing Starlette httpx warning.
- [x] A fresh Uvicorn worker returned 200 on GET /, 201 twice, 409 for ALICE after Alice and 403 for null Origin. Exactly two accounts remained in the unseeded disposable database. Worker stopped.
- [x] [Tests](../../../tests/test_accounts.py) verified distinct Argon2id encodings for equal passwords, successful verification and incorrect password rejection. No plaintext password marker appeared in database bytes. Responses, captured test logs and worker output contained no tested secret markers. Access logs were disabled.
- [x] Captured [updated landing copy](024-accounts.png). Browser registration remains in 029.

## Learning review

1 January 2027 · **Independent** on salting and verification. The learner explained that distinct salts produce different hashes for equal passwords and that verification reuses the salt stored with each hash.
