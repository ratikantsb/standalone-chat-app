# Item 013 — Check origins during the WebSocket upgrade

✅ Complete · [Queue 002](../queue/queue-002.md#item-013-check-origins-during-the-websocket-upgrade)

## Description

Gate the loopback WebSocket upgrade on the browser page's Origin. Preserve HTTP polling and leave registry, events and UI to later items.

## Dependencies

[Item 012 handshake](../../architecture/websocket-events.md#opening-and-closing), Windows PowerShell, Python 3.12 and Uvicorn 0.58.0.

## Acceptance criteria

- [x] Pin a compatible backend and accept only one exact http://127.0.0.1:8000 Origin at /ws.
- [x] Measure HTTP 101 for the allowed origin and 403 for absent or wrong-port origins before acceptance. Reject duplicate headers.
- [x] Preserve HTTP routes, test clean disconnect and explain the identity limitation.

## Implementation steps

1. Recall item 012's connecting and open states. Predict which requests reach open and explain what a Python client controls.
2. Compare keeping HTTP alone, accepting any page and checking a fixed origin before accept. Add the backend, route and regression tests.
3. Change only Origin across fresh connections. Record the handshake status and compare with predictions.

## Testing strategy

TestClient checks application decisions. Use a separate live client to inspect actual HTTP statuses and a browser to check the page origin.

## Testing prerequisites

### Required services

One local Uvicorn worker. No Docker, database, broker or external API.

### Environment configuration

From the repository root run `python -m venv .venv` if absent. Set `$python = '.\.venv\Scripts\python.exe'` and run `& $python -m pip install -r requirements.txt`. Use Chrome and free loopback port 8000. No secrets, environment variables or extra configuration.

### Manual validation checklist

- [x] Run `& $python -m pip check` and `& $python -m compileall -q main.py room.py tests`.
- [x] With the server stopped run `& $python -m pytest -q`.
- [x] Start the only service and app with `& $python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --log-level warning`.
- [x] Open http://127.0.0.1:8000/ in Chrome. In DevTools run `const s = new WebSocket("ws://127.0.0.1:8000/ws"); s.onopen = () => s.close(1000)`. Inspect Network for 101.
- [x] Run the live probe below in a second shell. Verify response codes and close status. No stored data.
- [x] Check `curl.exe -i http://127.0.0.1:8000/` and /missing. Stop Uvicorn with Ctrl+C.

### Live probe

```powershell
@'
from websockets.sync.client import connect
from websockets.exceptions import InvalidStatus

allowed = "http://127.0.0.1:8000"
for origin, extra in [(allowed, {}), (None, {}), ("http://127.0.0.1:8001", {}), (allowed, {"Origin": allowed})]:
    try:
        with connect("ws://127.0.0.1:8000/ws", origin=origin,
                     additional_headers=extra, proxy=None, open_timeout=3) as ws:
            ws.close()
            print(origin, ws.response.status_code, ws.close_code)
    except InvalidStatus as exc:
        print(origin, extra, exc.response.status_code)
'@ | .\.venv\Scripts\python.exe -
```

### Expected outcomes

200 HTML, 404 on /missing, allowed upgrade 101 then normal close 1000, missing and wrong port 403 without a socket opening.

## Project-specific adaptations

Handshake responses replace database and UI evidence. Use synthetic inputs only.

## Decisions & Trade-offs

- Prior knowledge includes HTTP polling and the proposed upgrade. Learner exercise offered before implementation: predict the three statuses and explain a Python client's control of Origin. Independent response pending.
- HTTP alone cannot exercise push. Unrestricted upgrades allow unrelated pages to connect. Compare the complete Origin before accepting, even when the client connects to loopback. This excludes alternate hostnames and ports until explicitly approved.
- Pin websockets 16.0 for Uvicorn SansIO and a synchronous probe. Use warning-level server logs to avoid logging request queries. Wait for disconnect after acceptance and close premature data with 1008 until event handling exists.

## Validation Results

- [x] Service and application started
- [x] Database tables and seed data — N/A
- [x] API endpoints verified
- [x] Screenshots — N/A

31 December 2026, base 347e83a plus item 013 changes, Windows, Python 3.12.10. One worker, one attempt per case, no latency claims.

- Sandbox blocked pip networking. Installed the pin outside the sandbox. pip check and compilation passed. The first test run passed 52 tests and failed one because HTTPX rejected a list-valued header. Supplying two header pairs fixed the fixture. All 53 passed in 1.38 s with the existing Starlette httpx deprecation warning.
- HTTP / returned 200 HTML and /missing returned 404. Chrome in a fresh headless profile reported 101 and close 1000. The Python probe also recorded 101 and 1000, then 403 for missing Origin and 403 for port 8001. Duplicate Origin returned 400 from the backend before application validation. Corrected the item 012 diagram. Browser and worker stopped.
- The Python success demonstrates that a non-browser can supply the same header. A browser sets Origin from its page. Matching it limits which pages can connect but proves no user identity.
- Learning review, 31 December 2026. With hints on identity. The learner connected Origin to an allow or deny decision. Reviewed why the successful Python probe identifies no user. Independent retest pending. Explain why a page loaded via localhost fails while the numeric loopback URL works. Weigh adding another exact origin against accepting arbitrary ports.

## Completion reminder

Update only item 013 in [progress](../progress.md#stage-2--live-exchange) from 📋 to 🚧 to ✅ and link the results.
