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

Signed-in users can [open a private thread](private-history.md#open-a-pair) with POST /threads using the peer ID from exact lookup. The browser controls are scheduled for Item 039.

Uvicorn selects the application at startup. The account module imports no room code and mounts no lab router. It serves GET / (200 HTML), POST /accounts, GET /accounts/lookup, GET, POST and DELETE /session and authenticated upgrades at /ws. Query parameters including mode=live cannot select another application. Unknown HTTP paths including /message/send/ and /message/fetch-new/ return 404 with `{"detail":"Not Found"}`. Unsupported methods on / return 405.

Keep accounts.html beside accounts.py. Open the loopback page in two separate browser profiles. Create an account in each, sign in and enter the other profile's exact handle. The selected peer is local to the page and clears on reload. The page checks GET /session on load and every ten seconds while signed in. Browser throttling can delay the visible expiry notice. Protected requests still check the session on the server. Signing out clears the current view immediately on success.

## SQLite account store

Starting accounts:app initializes `accounts.sqlite3` beside accounts.py. The shared-room application never opens it. The directory must be writable. The database and journal files are ignored by Git. Startup adds any missing accounts, threads and messages tables in one transaction and preserves existing rows. See the [private history schema](private-history.md#sqlite-schema).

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

## Sign-in and session checks

POST /session accepts the same Origin, media type, body and field rules as registration. Unknown handles and incorrect passwords return 401 invalid_credentials. Both perform Argon2id verification under the same two-worker limit as registration. Unavailable storage, verification errors or a full session registry return 503 signin_unavailable. Failed sign-in leaves an existing session untouched.

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Account worker
    participant D as SQLite
    B->>A: POST /session with credentials
    A->>D: Look up normalized handle
    D-->>A: Account ID and encoded hash if present
    A->>A: Verify password off the event loop
    alt Valid credentials and available capacity
        A->>A: Replace presented session
        A-->>B: 200 account_id and fresh cookie
    else Invalid credentials
        A-->>B: 401 without a cookie
    end
    B->>A: GET /session with cookie
    A-->>B: 200 account_id or 401 invalid_session
```

GET /session derives the account ID from worker memory. Each successful login replaces only the presented token with 32 fresh random bytes encoded for cookies. Separate profiles retain their own sessions. The server checks a fixed 30-minute monotonic deadline. Reads never extend it. Expired entries are removed on access or successful authentication. Restart clears all sessions while SQLite keeps account IDs. The 256-entry cap bounds worker state.

The host-only chat_session cookie uses Path=/, HttpOnly, SameSite=Strict and Max-Age=1800. Secure is off for plain HTTP at 127.0.0.1 only. Keep access logs disabled, use synthetic data and separate lab profiles. Require HTTPS and Secure before network exposure. See [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) and [MDN cookie attributes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

After successful registration reuse the PowerShell variables above. This checks rotation without printing tokens. The final request should return 401.

```powershell
$login = @{Uri="$base/session"; Method='Post'; Headers=@{Origin=$base}; ContentType='application/json'; Body=$body}
$first = Invoke-RestMethod @login -SessionVariable browser
$saved = $browser.Cookies.GetCookieHeader([uri]$base)
$second = Invoke-RestMethod @login -WebSession $browser
$first.account_id -eq $second.account_id
$saved -ne $browser.Cookies.GetCookieHeader([uri]$base)
Invoke-RestMethod "$base/session" -WebSession $browser
$replay = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$replay.Cookies.SetCookies([uri]$base, $saved)
Invoke-RestMethod "$base/session" -WebSession $replay
```

## Exact peer lookup

GET /accounts/lookup?handle=Bobby requires a live chat_session cookie. The worker checks the session before validating input and again after SQLite returns. Supply exactly one handle using the registration rules. The parameterized query selects only account_id and handle using equality on the normalized handle. The caller's account is excluded.

| Result | HTTP response |
|---|---|
| Exact peer | 200 with only account_id and canonical handle |
| Missing, expired or revoked session | 401 invalid_session |
| Unknown handle, unmatched prefix or self | 404 peer_not_found |
| Missing, malformed, repeated or extra query fields | 422 invalid_input |
| Database failure | 503 lookup_unavailable |

All lookup responses specify Cache-Control no-store. GET /accounts returns 405. Exact matches can confirm guessed handles to signed-in users. There is no directory, autocomplete or conversation access. Query strings can appear in request logs, so keep access logs disabled for this local lab.

After the registration and sign-in examples above, use the signed-in Alice session in the same PowerShell window. On a fresh database the returned ID should match Bobby's registration.

```powershell
$peer = @{handle='Bobby'; password='synthetic-peer-example'} | ConvertTo-Json
$created = Invoke-RestMethod -Method Post -Uri "$base/accounts" -Headers @{Origin=$base} -ContentType application/json -Body $peer
$found = Invoke-RestMethod "$base/accounts/lookup?handle=BoBbY" -WebSession $browser
$found.account_id -eq $created.account_id
$found.handle -eq 'bobby'
```

## Account sockets

Open ws://127.0.0.1:8000/ws from the signed-in page. The browser sends the host cookie automatically. Keep session identifiers out of URLs. The server requires exactly one Origin equal to http://127.0.0.1:8000 and resolves the current session against worker memory. Two tabs can connect under one session. All sessions of that account share two slots. A different account has its own two slots.

```mermaid
flowchart TD
    A[Upgrade request] --> B{Trusted Origin and live session?}
    B -->|No| D[Reject before acceptance]
    B -->|Yes| C{Account has a free slot?}
    C -->|No| D
    C -->|Yes| E[Reserve by account and session]
    E --> F[Accept upgrade]
    F -->|Failure or cancellation| G[Release slot and prune empty groups]
    F -->|101| H[Wait for disconnect or application frame]
    H -->|Disconnect or cancellation| G
    H -->|Text or binary| I[Close sender with 1008]
    I --> G
```

An application denial produces HTTP 403 under Uvicorn. A malformed handshake may fail earlier in the protocol backend. Capacity includes pending accepts. The single event loop checks the count and reserves a slot without yielding. The registry holds sockets grouped by account and session until handler cleanup. No application messages are supported. Ping and Pong remain transport controls.

Stop other workers and run `.venv\Scripts\python.exe docs/experiments/027-sockets.py` from the repository root with port 8000 free. The [probe](../experiments/027-sockets.py) starts one disposable worker and checks admission, independent accounts, slot reuse and diagnostic markers. Run `.venv\Scripts\python.exe -m pytest -q tests/test_account_sockets.py` for registry counts, duplicate Origins, expiry and forced lifecycle failures.

## Logout and idle session checks

DELETE /session requires a single Origin matching the account page (403 otherwise). It revokes the presented session immediately and expires the root-path HttpOnly SameSite=Strict cookie. Each accepted socket checks worker state every 250 ms while idle. On logout, rotation or expiry the handler closes with 1008 and releases its slot. The response does not wait for transport cleanup. Future message handlers must check validity before acting on frames.

The socket probe above also starts fresh workers for logout and expiry. Only the disposable expiry worker uses a five-second lifetime. Both runs check two idle closes, replay denial and Ping/Pong on another session.

| Item | Request | Success | Expected failures |
|---|---|---|---|
| 028 | DELETE /session | 204 and close session sockets | 401 invalid session |

For account HTTP handlers use a stable JSON detail code such as `{"detail":"invalid_input"}` for 422 validation errors. Reject failed cross-site checks with 403. Keep authentication errors generic and omit submitted fields, credentials, cookies and stack traces from responses and diagnostics. Disable access logging in the local launch command. Account sockets must never join the lab broadcast.
