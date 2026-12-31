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

Uvicorn selects the application at startup. The account module imports no room code and mounts no lab router. Its only route is GET / (200 HTML). Query parameters including mode=live cannot select another application. Unknown HTTP paths including /message/send/ and /message/fetch-new/ return 404 with `{"detail":"Not Found"}`. Unsupported methods on / return 405. An upgrade to /ws is declined before acceptance (HTTP 403 under Uvicorn). No WebSocket session exists to receive an error event.

## Planned account contract

The following paths remain unavailable in 022. Use synthetic data on loopback. Treat browser fields, cookies and socket frames as untrusted. Check cross-site requests before changing state. Check the socket Origin against the exact page origin and verify the session separately. Resolve identity server-side and check permissions for every protected operation.

| Item | Request | Success | Expected failures |
|---|---|---|---|
| 024 | POST /accounts | 201 created | 409 duplicate handle |
| 025 | POST /session | 200 with rotated session cookie | 401 invalid credentials |
| 026 | GET /accounts/lookup?handle=… | 200 minimal exact match | 401 invalid session, 404 unknown handle |
| 027 | Upgrade /ws with session | 101 account socket | 403 before acceptance for invalid session or origin |
| 028 | DELETE /session | 204 and close session sockets | 401 invalid session |

For account HTTP handlers use a stable JSON detail code such as `{"detail":"invalid_input"}` for 422 validation errors. Reject failed cross-site checks with 403. Keep authentication errors generic and omit submitted fields, credentials, cookies and stack traces from responses and diagnostics. Disable access logging in the local launch command. Account sockets must never join the lab broadcast.
