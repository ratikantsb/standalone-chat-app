# Item 030 — Replay and document the account lifecycle

## Description

Replay [Stage 3](../queue/queue-003.md#item-030-replay-and-document-the-account-lifecycle) from empty storage and document the boundaries between browser state, worker memory and SQLite.

## Acceptance criteria

- Register two isolated profiles, reject duplicate registration, verify exact reciprocal lookup and reject anonymous lookup and foreign socket Origins.
- In separate logout and expiry trials close both idle sockets, reject reuse and preserve the unrelated session.
- Restart on the same database. Reject both old sessions and compare both IDs after signing back in.
- Check worker diagnostics for synthetic password, hash and session markers. Publish setup, failure evidence, dependency diagrams and dated learning ratings.

## Dependencies

Items 022–029, the existing socket probe and the [Stage 3 roadmap](../roadmap.md#stage-3--local-accounts). Private history stays in Stage 4.

## Prediction and learner exercise

Predict two rows before and after restart, zero usable old cookies and two unchanged IDs. A new database would hide persistence failures. Reusing a worker would hide session loss. Check for stale UI, wrong-profile cookies and diagnostics that expose submitted values.

Learner owns the explanation. Trace lookup and upgrade errors, then change the resource to a guessed private conversation ID and explain the decision after restart. Rate unanswered parts pending.

## Implementation steps

1. Automate separate browser contexts, a clean database and one restart.
2. Compare browser identity with stored rows, inspect diagnostics and repeat socket failures on fresh workers.
3. Document results, request paths and learner evidence.

## Testing strategy

Combine pytest registry assertions, live protocol probes and the real account forms. Use disposable application copies throughout the live replay.

## Testing prerequisites

### Required services and environment configuration

Windows, Python 3.12, Chrome at `C:\Program Files\Google\Chrome\Application\chrome.exe`, writable temporary storage and free loopback port 8000. Install with `.venv\Scripts\python.exe -m pip install -r requirements.txt`. The probe starts Uvicorn 0.58.0 and headless Chrome with an ephemeral local debugging port. SQLite is embedded. No external services, Docker, user secrets, environment variables or configuration files.

### Manual validation checklist and expected outcomes

Run from the repository root with other workers stopped. The probes own application startup and shutdown to keep the developer database untouched.

- [ ] Build with `.venv\Scripts\python.exe -m compileall -q main.py accounts.py account_store.py tests docs/experiments/030-lifecycle.py`.
- [ ] Run `.venv\Scripts\python.exe -m pytest -q` and expect no failures.
- [ ] Run `.venv\Scripts\python.exe docs/experiments/030-lifecycle.py`. Each worker uses `python -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log` in the disposable copy. GET / must return 200 twice.
- [ ] Verify Alice and Bobby select each other, duplicate 409, anonymous 401, old sessions 401 and stable IDs from SELECT handle, account_id FROM accounts. Expect no tested markers in either worker log.
- [ ] Run `.venv\Scripts\python.exe docs/experiments/027-sockets.py`. Expect admission, logout and expiry checks to pass.

## Decisions & Trade-offs

Use [the browser replay](../../experiments/030-lifecycle.py) for persistence and [the protocol probe](../../experiments/027-sockets.py) for socket behavior. Chrome contexts isolate cookies while retaining both tabs across restart. DevTools reads the HttpOnly values for comparison in memory. The page itself never reads them. The worker must report a successful bind before requests begin. The replay explicitly triggers the page's session refresh after restart to avoid waiting for a browser timer.

The socket probe shortens expiry to five seconds in a disposable worker. TestClient advances a controlled clock to the actual 1800-second boundary. A protocol close proves what the peer saw. The registry assertions in [test_account_sockets.py](../../../tests/test_account_sockets.py) separately demonstrate slot release.

## HTTP dependencies

```mermaid
flowchart TD
    Page[Browser form] --> Router[Uvicorn ASGI to FastAPI method and path]
    Router -->|POST /accounts or /session| Input[Origin and credential_input]
    Input --> Pool[Bounded password worker]
    Pool --> DB[(SQLite accounts)]
    Pool -->|Verified login| Sessions[Worker session map]
    Router -->|GET /accounts/lookup| Auth[require_account]
    Auth --> Sessions
    Auth --> Query[One normalized handle]
    Query --> Lookup[find_peer in thread]
    Lookup --> DB
    Lookup --> Recheck[Recheck session before response]
    Router -->|DELETE /session| Logout[Check Origin and session]
    Logout -->|Remove token| Sessions
```

FastAPI supplies Request and Response to the matched handler. The handler calls its guards explicitly. Lifespan initializes SQLite, the password limiter and worker maps. Registration validates JSON and hashes the password with Argon2id. SQLite enforces handle uniqueness even for concurrent inserts. Sign-in verifies the stored hash, rotates the presented token and associates a new random cookie with the existing account ID and deadline.

For lookup, missing authentication fails before query validation. Duplicate parameters or malformed handles yield 422. SQLite errors yield 503. A valid query excludes the caller. After the thread returns, the second session check catches concurrent revocation. A missing peer yields 404. FastAPI turns raised HTTPException values into JSON detail responses.

## Socket dependencies

```mermaid
flowchart TD
    Upgrade[WebSocket /ws] --> Origin{Exact Origin?}
    Origin -->|No| Reject[HTTP 403 before acceptance]
    Origin -->|Yes| Session{Live session?}
    Session -->|No| Reject
    Session -->|Yes| Limit{Below two per account?}
    Limit -->|No| Reject
    Limit -->|Yes| Slot[Reserve by account and token]
    Slot --> Accept[Accept and await receive]
    Accept -->|250 ms timeout| Check{Still valid?}
    Check -->|Yes| Accept
    Check -->|No| Close[Close 1008]
    Accept -->|Application frame| Close
    Accept -->|Disconnect or error| Cleanup[Release in finally]
    Close --> Cleanup
```

The ASGI scope selects the WebSocket handler. It reuses session_account without a SQLite query. Reservation occurs before the first await on the accepted path, so concurrent handshakes count pending accepts. Transport Ping/Pong stays below the application. No shared-room handler receives these frames.

Authentication establishes the caller through credential verification and subsequent session checks. Origin validation restricts browser requests. Authorization decides whether the caller may perform a specific operation on a resource. Knowing a peer ID gives no private history access. A future conversation endpoint must check the authenticated caller's membership before returning data. Restart discards worker sessions and sockets. The SQLite primary keys survive and bind to fresh tokens after sign-in.

## Validation Results

2 January 2027 · Windows, Python 3.12, revision 9af804b plus this replay

- [x] Compilation and 117 pytest tests passed. One existing Starlette TestClient deprecation warning.
- [x] GET / returned 200 on both workers. The accounts table began empty. Alice and Bobby registered, selected each other and matched two distinct SQLite IDs. After restart both previous cookies failed with 401. Both users signed back in with their original IDs and fresh cookies. Four distinct tokens were observed across the two runs.
- [x] Neither worker's captured stdout or stderr contained the synthetic password, Argon2id prefix, cookie assignment marker or any of the four token values. Access logging was disabled. This check covers those exact markers in captured worker output only.
- [x] Admission, logout and expiry probe runs passed on separate workers.
- Screenshots N/A for this replay. See [Item 029](029-accounts.png) for the unchanged UI.

| Failure injected | Observed result |
|---|---|
| Register ALICE again | 409, two rows remain |
| Anonymous lookup on either worker | 401 |
| Foreign Origin, stale token or third socket | Upgrade refused with 403 |
| Application frame | 1008, no broadcast |
| Logout with two idle connections | Both closed with 1008, registry 2 → 0, replay 401 over HTTP and 403 on upgrade, unrelated Ping answered |
| Expiry in fresh worker | Same two closures, registry 2 → 0, replay denied and unrelated Ping answered |

## Learning ratings

2 January 2027 · **Pending** for an independent end-to-end HTTP and socket trace and revised restart explanation. The exercise above remains open. No new learner response was available for review. Prior evidence from 1 January remains in force.

- **With hints** for [session replay and stable identity](025-sign-in-and-rotate-sessions.md#learning-review).
- **Independent** for [lookup versus conversation permission](026-resolve-exact-handle.md#learning-review) and [per-account socket limits](027-authenticate-and-bound-account-sockets.md#learning-review).

Update only Item 030 in docs/aide/progress.md through 📋 → 🚧 → ✅.
