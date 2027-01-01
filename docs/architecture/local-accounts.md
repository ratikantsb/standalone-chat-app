# Local account boundary

Use the [022 launch commands](../aide/items/022-isolate-account-application.md#manual-validation-checklist) from the repository root. Run one worker at http://127.0.0.1:8000 and stop it before switching builds. Use separate disposable browser profiles for the two builds. Cookies for the same host can outlive a worker change.

```mermaid
flowchart LR
    A[Account profile] --> B[accounts:app]
    B --> C[GET / landing page]
    B --> D[Reject shared routes]
    E[Separate lab profile] --> F[main:app]
    F --> G[Temporary shared room]
```

## Current interface

Uvicorn selects the application at startup. The account module imports no room code and mounts no lab router. It serves GET / (200 HTML) and POST /accounts. Query parameters including mode=live cannot select another application. Unknown HTTP paths including /message/send/ and /message/fetch-new/ return 404 with `{"detail":"Not Found"}`. Unsupported methods on / return 405. An upgrade to /ws is declined before acceptance (HTTP 403 under Uvicorn). No WebSocket session exists to receive an error event.

## SQLite account store

Starting accounts:app initializes `accounts.sqlite3` beside accounts.py. The shared-room application never opens it. The directory must be writable. The database and journal files are ignored by Git. Startup creates the accounts table if absent and leaves existing records intact. Schema migrations are outside this initial version.

| Column | Rule |
|---|---|
| account_id | Text primary key generated as UUID4 hex on insertion. Use this stable ID for later references. |
| handle | Unique canonical text. Accept 3–32 ASCII letters, digits or underscores. Lowercase before insertion. Reject whitespace, punctuation other than underscore and non-ASCII input without trimming. |
| password_hash | Required nonempty text for the caller's encoded hash. The store neither hashes nor verifies passwords. Registration in 024 must supply the encoded value. |

The [store](../../account_store.py) opens and closes a connection per operation. A parameterized insert returns the new ID after commit or None for an existing canonical handle. Other database errors propagate. Alice and ALICE both map to alice. A conflicting insert leaves the original ID and hash unchanged. See [023](../aide/items/023-create-sqlite-account-store.md) for disposable-file checks.

## Registration

POST /accounts requires exactly one Origin matching http://127.0.0.1:8000 (403 otherwise), application/json (415) and at most 4096 bytes (413). The UTF-8 object must contain exactly one handle and one password. Use the handle rules above and 15–128 Unicode code points for the password. Preserve case and spaces, reject all-whitespace passwords. Invalid input returns 422 without echoing fields.

Argon2id runs before insertion. Up to two worker threads can register concurrently. Success returns 201 with only account_id and creates no session. A normalized collision returns 409 handle_taken. Hashing or database errors return 503 registration_unavailable. This loopback exercise has no public rate limiter.

In a disposable copy follow the [024 setup](../aide/items/024-register-accounts.md#manual-validation-checklist). In a second PowerShell window run the following twice for 201 then 409.

```powershell
$base = 'http://127.0.0.1:8000'
$body = @{handle='Alice'; password='synthetic-local-example'} | ConvertTo-Json
Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base/accounts" -Headers @{Origin=$base} -ContentType application/json -Body $body
```

## Planned account contract

The following paths remain unavailable in 022. Use synthetic data on loopback. Treat browser fields, cookies and socket frames as untrusted. Check cross-site requests before changing state. Check the socket Origin against the exact page origin and verify the session separately. Resolve identity server-side and check permissions for every protected operation.

| Item | Request | Success | Expected failures |
|---|---|---|---|
| 025 | POST /session | 200 with rotated session cookie | 401 invalid credentials |
| 026 | GET /accounts/lookup?handle=… | 200 minimal exact match | 401 invalid session, 404 unknown handle |
| 027 | Upgrade /ws with session | 101 account socket | 403 before acceptance for invalid session or origin |
| 028 | DELETE /session | 204 and close session sockets | 401 invalid session |

For account HTTP handlers use a stable JSON detail code such as `{"detail":"invalid_input"}` for 422 validation errors. Reject failed cross-site checks with 403. Keep authentication errors generic and omit submitted fields, credentials, cookies and stack traces from responses and diagnostics. Disable access logging in the local launch command. Account sockets must never join the lab broadcast.
