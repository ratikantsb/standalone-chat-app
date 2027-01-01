# Item 029 — Use local accounts in two browser profiles

## Description

Expose the existing local account lifecycle on the account page. See [queue 003](../queue/queue-003.md#item-029-use-local-accounts-in-two-browser-profiles).

## Acceptance criteria

- Register, sign in, restore a live session on reload and sign out using the account API.
- Select one peer by exact handle. Render server handles as text. Show invalid credentials, unknown handles and expired sessions.
- Two isolated browser profiles can select each other. Logout and expiry clear the affected selection and signed-in view. Keep the room disabled.

## Dependencies

Items 024–028 provide registration, worker sessions, lookup and revocation.

## Implementation steps

1. Replace the placeholder with accessible forms and status text.
2. Connect the forms to same-origin endpoints and clear stale state on failed lookup or session loss.
3. Update page tests and verify separate browser contexts with synthetic accounts.

## Testing strategy

Run route tests and exercise the real page with independent cookie stores. Include a bad password, partial handle, reload, logout and expiry.

## Testing prerequisites

### Required services and environment configuration

Windows, Python 3.12, Chrome and writable local storage. Install with `.venv\Scripts\python.exe -m pip install -r requirements.txt`. SQLite is embedded. No Docker, external service, environment variables, secrets or configuration files. Reserve loopback port 8000. Use only synthetic passwords of 15–128 characters.

### Manual validation checklist and expected outcomes

- [ ] Build with `.venv\Scripts\python.exe -m compileall -q accounts.py account_store.py main.py tests`.
- [ ] With workers stopped run `.venv\Scripts\python.exe -m pytest -q`. Expect all tests to pass.
- [ ] Start the sole service and application with `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log` (Uvicorn 0.58.0).
- [ ] Open http://127.0.0.1:8000/ in two profiles. Expect HTTP 200 and sign-in controls.
- [ ] Register alice and bobby separately. Check a wrong password then sign in correctly. Reload and confirm GET /session returns distinct IDs across profiles.
- [ ] Look up bob and expect no match. Select bobby and alice reciprocally. Check GET /accounts/lookup returns the selected handle and corresponding ID.
- [ ] Sign out alice. Confirm only her view clears and GET /session returns 401 there. Let bobby expire after 30 minutes and check the expiry message.

## Decisions & Trade-offs

Keep the single page in accounts.html beside accounts.py. The disposable socket probe copies it too. Registration leaves the handle ready for explicit sign-in and clears the password. Peer selection uses the canonical handle as text and stays in page memory. Reload restores the account session and clears selection.

Poll GET /session every ten seconds while signed in so idle expiry works without consuming a socket slot. This adds six requests per minute per active tab. Background timer throttling can delay the notice. A lookup returning 401 clears the view immediately.

## Validation Results

2 January 2027 · Windows, Python 3.12 and headless Chrome

- [x] Compilation and all 117 pytest tests passed with one existing Starlette TestClient deprecation warning. The updated 027-sockets.py passed admission, logout, expiry and diagnostic checks.

- [x] A disposable single-worker Uvicorn instance returned HTTP 200 at the loopback root. No seed data or schema changes.
- [x] Two isolated Chrome contexts registered Alice and Bobby, rejected incorrect passwords and signed in with distinct account IDs. Reload restored Alice's session. The partial handle bob failed and BoBbY selected @bobby. Bobby selected @alice.
- [x] Signing out Alice cleared her view. GET /session returned 401 for Alice and 200 for Bobby, whose selection remained visible. Bobby's idle view subsequently cleared with an expiry notice. The temporary worker used a 15-second deadline. The application retains 30 minutes.
- [x] Captured [the selected peer](029-accounts.png).

This checklist combines service and app startup for the single worker. Update only Item 029 in docs/aide/progress.md through 📋 → 🚧 → ✅.
