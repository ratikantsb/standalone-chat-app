# 027 — Authenticate and bound account sockets

## Description

Add WebSocket admission to the isolated account application. Verify each browser's Origin and current session before accepting /ws. Group connections by session and enforce a shared limit across sessions belonging to the same account. Keep the lab broadcast isolated.

## Acceptance criteria

- Accept two connections from one valid session at the exact trusted Origin. Derive account identity from server state.
- Reject missing, mismatched or repeated Origins and missing, invalid, rotated or expired cookies before acceptance. Denials consume no slots.
- Document a finite per-account cap of at least two. A second session cannot bypass it. Another account can still connect when the first reaches capacity.
- Release reservations on failed acceptance, disconnect and cancellation. Remove empty registry entries. A freed slot can be reused.
- No shared chat event reaches another socket. Keep credentials, session tokens and frame contents out of diagnostics.

## Implementation steps

1. Ask the learner how counts should change when two sessions for one account compete for the last slot. Compare per-session and per-account limits before choosing a cap.
2. Reuse session expiry checks from 025. Check Origin independently and reserve capacity before awaiting acceptance. Ensure cleanup runs on every exit.
3. Define the behavior for unsupported application frames. Document the handshake, registry lifetime, denial behavior and replay steps in the [account guide](../../architecture/local-accounts.md).
4. Record the tests and learning review. Update only 027 in docs/aide/progress.md through 📋 → 🚧 → ✅ during execution.

## Dependencies

Use [022 isolation](022-isolate-account-application.md), [025 sessions](025-sign-in-and-rotate-sessions.md) and the [026 authentication checks](026-resolve-exact-handle.md). Leave active revocation on logout and idle expiry to 028. Conversation data and routing are outside this item.

## Testing strategy

Use disposable SQLite accounts and TestClient to inspect counts, simulate expiry and force failed accepts. Race two upgrades at the last slot and verify only one succeeds. Adapt the service checklist to one loopback worker and verify HTTP upgrade statuses with a real WebSocket client. Use bounded receive timeouts and confirm the healthy peer stays connected.

## Testing prerequisites

### Required services and environment

Windows PowerShell, Python 3.12.10, embedded SQLite 3.49.1 and a writable disposable working copy. Run `python -m venv .venv`, `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe -m pip check`. The only service is Uvicorn 0.58.0 on free TCP 8000. Use websockets 16.0 and synthetic credentials. No Docker, external services, environment variables, secrets or config files.

### Manual validation checklist and expected outcomes

- [x] With Uvicorn stopped run `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests` and `.venv\Scripts\python.exe -m pytest -q`. Expect zero failures.
- [x] Start `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --ws-max-size 8192 --ws-per-message-deflate false --no-access-log`. Check GET http://127.0.0.1:8000/ returns 200.
- [x] Follow the account guide to register Alice and Bob. Sign Alice in with two independent cookie jars and Bob with a third. Keep cookies out of URLs and logs.
- [x] Open ws://127.0.0.1:8000/ws twice with Alice's first cookie and Origin http://127.0.0.1:8000. Expect 101 twice. Fill remaining slots and verify a further upgrade with Alice's second session returns 403 while Bob receives 101.
- [x] Retry with an invalid Origin and a stale cookie separately. Expect 403 for each. Close one Alice socket and reconnect using her second session. Verify the slot is reused.
- [x] Send synthetic lab text and confirm no broadcast. Close all sockets, verify zero registry entries in tests and inspect logs for markers. Stop Uvicorn with Ctrl+C.

## Decisions & Trade-offs

Two sockets per account permit two tabs and keep the last-slot race easy to reproduce. A per-session cap would multiply capacity with every additional login. The worker groups reservations first by account, then by session. It reserves before awaiting acceptance and releases in finally, including cancellation. See the [handshake and replay guide](../../architecture/local-accounts.md#account-sockets).

Reject unsupported application data by closing only its sender with 1008. There is no account message protocol yet. Admission checks current session validity. Existing idle sockets await the 028 lifecycle work.

## Validation Results

1 January 2027 · Windows, Python 3.12, baseline 983c59d plus 027. No UI changes.

- [x] Compilation passed. All 25 focused and 113 total tests passed with the existing Starlette httpx warning. The initial test helper passed a list where TestClient required mutable headers. Using httpx.Headers preserved duplicate Origins and fixed setup.
- [x] [Registry tests](../../../tests/test_account_sockets.py) observed two reservations with one admitted reservation and one denial for the last slot. Cancellation and a simulated failed accept returned the count to zero. Missing, mismatched and repeated Origins and missing, unknown, rotated or expired sessions failed admission.
- [x] The [live probe](../../experiments/027-sockets.py) passed twice with separate temporary SQLite stores, no seeds and GET / returning 200. Alice and Bob registered and signed in. Two Alice sockets opened, a third from another session received 403, and Bob connected. Alice reused the released slot. Bad Origin, stale and missing cookies received 403.
- [x] A lab frame closed its sender with 1008. Each remaining peer received no message for 300 ms and answered Ping within two seconds. Captured runtime output with access logging off contained none of the tested token, password, hash or frame markers. Both workers stopped.

## Learning review

1 January 2027 · **Independent** on account capacity. The learner predicted exactly one successful upgrade for Alice's last slot and no change to Bob's capacity.
