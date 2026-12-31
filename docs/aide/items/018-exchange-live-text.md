# 018 — Exchange live text in two browser profiles

## Description

Expose the [v1 socket](../../architecture/websocket-events.md) in a separate mode on the existing page. Keep polling available independently.

## Acceptance criteria

- Show connection state and send failures. Render literal text only from server chat events.
- Exchange synthetic markup both ways without refresh, once per profile per event with zero polls.
- Verify disconnect on shutdown and explain restart loss.

## Implementation steps

1. Select transport before startup and share safe row creation.
2. Handle socket lifecycle, submission, echo and rejection.
3. Run the checks below and record evidence. Update only item 018 in progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Items 011–017 provide the baseline and socket. Use pytest for regression and two isolated Chrome profiles for DOM and network evidence. This checklist adapts the template to volatile loopback state.

## Testing prerequisites

### Required services and environment

No external services, Docker, secrets, variables or configuration files. Use Python 3.12 with `.venv\Scripts\python.exe -m pip install -r requirements.txt`, Chrome and free loopback port 8000.

### Manual validation checklist and expected outcomes

- [x] Build with `.venv\Scripts\python.exe -m compileall -q main.py tests`.
- [x] Run `.venv\Scripts\python.exe -m pytest -q` before startup.
- [x] Start the only service and application with `.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --ws-max-size 8192 --ws-per-message-deflate false --ws-ping-interval 2 --ws-ping-timeout 2 --log-level warning`.
- [x] Check GET http://127.0.0.1:8000/ returns 200.
- [x] Open /?mode=live directly in both profiles with Network recording. Send distinct HTML-like strings from each. Verify two literal rows each, no inserted tags or message HTTP requests after two polling intervals.
- [x] Submit whitespace and verify visible failure without a new row. Stop Uvicorn and check both show disconnected. Restart and reload for empty lists.

## Decisions & Trade-offs

The query parameter selects the transport before startup. Navigation resets the page so HTTP timers and live events cannot mix. Only incoming chat events create rows, including the sender echo. The shared textContent renderer preserves markup literally. A local send clears the composer but cannot prove delivery. Rejections are visible and reconnect requires a reload because v1 has no replay or acknowledgement.

## Validation Results

- [x] Service and application started
- [x] Database tables and seeds are inapplicable
- [x] Endpoints verified
- [x] Screenshots captured

31 December 2026 · Python 3.12.10 compiled successfully. Sandboxed pytest stalled in asyncio socketpair creation. With loopback access all 76 tests passed with one existing Starlette TestClient deprecation warning.

Two isolated headless Chrome profiles connected to /ws. GET / returned 200 before and after restart. [A](018-a.png) sent `<img src=x> A` and [B](018-b.png) sent `<b>B</b>`. After four more seconds both DOMs showed those two strings once each in order without refresh. Each list contained zero img or b elements and each Resource Timing log showed zero /message/ requests. Whitespace in A showed a local failure. Sending `{}` via B's socket showed invalid_envelope. Neither added a row.

Terminating the worker left both pages disconnected with Send disabled and the old rows still visible. The worker loses its sockets, registry, pending queues and sequence counter. Live text never enters the HTTP room or persistent storage. Reloading after restart cleared both DOMs and opened new connections with no history.
