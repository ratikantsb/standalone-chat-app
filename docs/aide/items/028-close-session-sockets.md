# Item 028 — Close every session socket on logout and expiry

## Description

End access across idle tabs when a local session ends. Preserve the SQLite identity and independent sessions. See [queue 003](../queue/queue-003.md#item-028-close-every-session-socket-on-logout-and-expiry).

## Acceptance criteria

- DELETE /session requires exactly one matching Origin before any mutation. Return 403 on failure, 401 for invalid sessions and empty 204 with cookie deletion on success.
- In separate logout and expiry runs, two idle sockets close with 1008 and release both slots without client traffic. Reject HTTP and socket replay. Keep an unrelated connection active.
- Rotation also ends access for the replaced token. Leave the shared room and UI unchanged.

## Implementation steps

1. Apply the account Origin and session checks to logout and revoke the presented token.
2. Recheck validity during idle receives and retain handler cleanup on all exits.
3. Exercise independent sessions, replay and cleanup. Update the local account contract.

## Dependencies

Items 025 and 027 supply worker sessions and the account socket registry.

## Testing strategy

Use TestClient with temporary SQLite and a controlled monotonic clock for exact expiry. Check registry counts and policy close codes. Use a real loopback worker for transport checks.

## Testing prerequisites

### Required services and environment configuration

Python 3.12, Windows PowerShell and a writable temporary directory. Install with `.venv\Scripts\python.exe -m pip install -r requirements.txt`. SQLite is embedded. No external services, Docker, secrets, environment variables or configuration files. Reserve loopback port 8000 for Uvicorn 0.58.0 only. Use synthetic credentials.

### Manual validation checklist and expected outcomes

- [ ] Build with `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py tests`.
- [ ] Stop workers and run `.venv\Scripts\python.exe -m pytest -q`. Expect no failures.
- [ ] Services started and application running with `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --no-access-log`.
- [ ] Health check with `curl.exe -i http://127.0.0.1:8000/` returns 200.
- [ ] Sign in twice in independent profiles with different accounts. Open two /ws connections in the first and one in the second. Delete the first session from its page origin. Repeat from fresh state, allowing the first session to expire after 30 minutes with the second started later.
- [ ] Verify both first connections close, the second profile still answers Ping and the old cookie yields GET /session 401 and /ws handshake 403. Verify counts in tests/test_account_sockets.py.

## Decisions & Trade-offs

Use the same exact Origin guard as sign-in. Revocation and cookie deletion happen in the HTTP handler. Each socket owns its close and cleanup, avoiding concurrent writes during acceptance. A 250 ms receive timeout catches rotation and expiry even after another request removes the session. This costs four idle wakeups per second per connection and scheduling can delay closure. SQLite account IDs survive because only worker tokens change.

## Validation Results

- [x] Compilation passed. Windows denied sandbox temporary directory access and the first pytest run stalled. Stopped that run and verified all 117 tests with `.venv\Scripts\python.exe -m pytest -q --tb=short` outside the sandbox. One Starlette TestClient deprecation warning.
- [x] `.venv\Scripts\python.exe docs/experiments/027-sockets.py` started disposable Uvicorn workers. GET / returned 200 and admission, logout, expiry and diagnostic checks passed.
- [x] DELETE /session returned 204. Tests covered cookie removal, 403 Origin rejection, 401 replay and rotation. Separate logout and expiry trials reduced two idle sockets to zero. Both closed with 1008, replay failed over HTTP and WebSocket and another account answered Ping. The live expiry worker used five seconds. TestClient checked the production 1800-second boundary with a controlled clock.
- Database tables, seed data and screenshots are N/A. No schema or UI changes.

The checklist combines worker and service startup for this single-process project. Update only Item 028 in docs/aide/progress.md through 📋 → 🚧 → ✅.
