# 022 — Isolate the account application from the shared room

## Description

Give the account build its own FastAPI entry point. Keep the shared-room lab reproducible. Define route ownership, trust boundaries and errors before adding persistence or credentials.

## Acceptance criteria

- Serve an account landing page at / even with the legacy live query.
- Reject shared HTTP routes and anonymous socket upgrades, including same-origin requests.
- Document current and planned interfaces, verify both builds independently and preserve the lab suite.

## Implementation steps

1. Compare route separation with hiding controls. Predict whether a direct request could still reach a registered handler. Ask the learner to trace the request and upgrade.
2. Define the account contract and implement a separate application with only the landing route.
3. Test both entry points and record evidence. Update only item 022 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use [021](021-verify-live-baseline.md) and the pinned Windows stack. Pair TestClient route checks with real loopback HTTP and WebSocket probes. Adapt data validation to route isolation. SQLite starts in 023.

## Testing prerequisites

### Required services and environment

Windows PowerShell, Python 3.12.10, Chrome for visual inspection and free loopback TCP port 8000. Run `python -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt`. Only Uvicorn 0.58.0 is needed. No external services, Docker, secrets, environment variables or configuration files.

### Manual validation checklist and expected outcomes

- [x] Run `.venv\Scripts\python.exe -m compileall -q accounts.py main.py tests` and `.venv\Scripts\python.exe -m pytest -q` with Uvicorn stopped.
- [x] Start `.venv\Scripts\python.exe -m uvicorn accounts:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`.
- [x] Open http://127.0.0.1:8000/ and /?mode=live. Expect the same 200 account HTML with no chat controls. GET /missing returns 404.
- [x] POST /message/send/ and GET /message/fetch-new/ return 404. Upgrade ws://127.0.0.1:8000/ws with the page Origin and expect HTTP 403. Verify no room state or routes.
- [x] Stop the account worker. Follow the [lab launch instructions](021-verify-live-baseline.md#separate-shared-room-replay) with main:app and verify shared send, poll and socket exchange still work.

## Decisions & Trade-offs

Use [accounts:app](../../../accounts.py) with an independent route table and keep main:app unchanged. Hiding the form alone leaves direct requests routable. Separate entry points preserve the pinned lab commands at the cost of selecting the correct module at launch. The [interface contract](../../architecture/local-accounts.md) distinguishes the current landing route from planned account endpoints.

## Validation Results

1 January 2027 · Windows, Python 3.12, baseline a779554 plus the 022 changes.

- [x] Compilation and 84 tests passed, including seven [account checks](../../../tests/test_accounts.py). One existing Starlette httpx deprecation warning remains.
- [x] Started both workers sequentially and stopped each. GET / returned 200 and /missing returned 404 on both. No database or seeds apply.
- [x] Account HTML was identical with mode=live. Shared POST and GET returned 404. The allowed-Origin upgrade returned HTTP 403. TestClient observes a pre-accept ASGI close internally.
- [x] The lab returned 201 on send and 200 on poll with the submitted text. Two live peers received the same chat event.
- [x] Inspected the [Chrome landing page](022-accounts.png).

## Learning review

1 January 2027 · **Independent** on Origin versus identity. The learner explained that anyone can visit the allowed origin. The server needs a separate session check to identify the account. **With hints** on route isolation. The walkthrough showed how direct requests still reach registered handlers when the form is hidden.
