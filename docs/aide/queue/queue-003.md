# Queue 003 — Local accounts

One developer week for [Stage 3](../roadmap.md#stage-3--local-accounts). Work in order on native Windows with one loopback worker, disposable SQLite files and synthetic credentials. Keep private threads and message history for Stage 4.

Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy) and [working agreement](../roadmap.md#working-agreement). Before each implementation, record a prediction, alternatives, failure paths and a learner-owned exercise. Review the attempt and link dated tests, decisions and learning ratings in [progress](../progress.md#stage-3--local-accounts).

### Item 021: Verify the live baseline before adding accounts
Reconcile the Stage 2 checklist against items 011–020. Run pytest and both saved trace summaries at the recorded revision. Retest outstanding explanations using a delayed heartbeat and the longest polling sample. Record remaining gaps and how to replay the shared room separately.

### Item 022: Isolate the account application from the shared room
Define the local account routes, trust boundaries and error contract. Start the account build on loopback and verify its landing page works while shared sends, polling and anonymous room sockets are unavailable. Keep the earlier lab runnable separately.

### Item 023: Create the SQLite account store
Choose and document handle normalization and length rules. Create stable account IDs, unique normalized handles and a password hash field. Test initialization twice, conflicting inserts and reopening a disposable file with unchanged IDs.

### Item 024: Register accounts with protected passwords
Apply input limits and cross-site request checks to registration. Evaluate a maintained Argon2id library on the laptop and pin the chosen package. Verify two registrations, duplicate rejection, password verification and absence of plaintext credentials in stored records and diagnostics.

### Item 025: Sign in and rotate revocable sessions
Verify credentials and issue an expiring server-side session with a protected cookie. Document loopback cookie settings. Test failed sign-in, cross-site rejection, rotation on repeat sign-in, rejection of the old cookie and stable account identity across sessions.

### Item 026: Resolve an exact handle for a signed-in user
Require a valid session and return only the public fields needed to select one peer. Test a known handle, unknown handle, partial input, anonymous access and expiry. Confirm no listing, password hashes or session details are exposed.

### Item 027: Authenticate and bound account sockets
Check the trusted Origin and current session before accepting a connection. Track sockets by session and enforce a per-account limit. Verify two authorized sockets, rejection of invalid origins and sessions, cleanup on close and no shared-room broadcast.

### Item 028: Close every session socket on logout and expiry
Protect logout against cross-site requests, revoke the session and clear its cookie. Recheck validity on active sockets. In separate logout and expiry trials reduce two idle sockets to zero, reject reuse and keep an unrelated session connected.

### Item 029: Use local accounts in two browser profiles
Add registration, sign-in, exact peer selection and logout to the account page. Render handles safely and show invalid credentials, unknown handles and expired sessions. Verify independent profiles can select each other and signing out clears the affected view.

### Item 030: Replay and document the account lifecycle
Start from an empty database and replay Stage 3 acceptance checks in two profiles. Restart, sign back in and compare stable IDs. Inspect logs for credential and session markers. Publish setup, diagrams and failure evidence. Trace HTTP and socket dependencies, distinguish authentication from authorization and record learning ratings.
