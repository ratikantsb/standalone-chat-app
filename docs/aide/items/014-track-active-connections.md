# Item 014 — Track active connections in one process

✅ Complete · [Queue 002](../queue/queue-002.md#item-014-track-active-connections-in-one-process)

## Description

Give the worker a way to find accepted live sockets and release references when handlers exit. Preserve polling and the existing handshake. Defer messages, writers and heartbeat detection.

## Dependencies

[Item 013](013-check-websocket-origins.md#validation-results) and the [upgrade contract](../../architecture/websocket-events.md#opening-and-closing).

## Acceptance criteria

- [x] Assign distinct server-generated opaque IDs only after acceptance. Keep the actual sockets available within the worker.
- [x] Demonstrate two simultaneous sessions, one normal disconnect and one forced handler failure. Assert counts 2, 1, 0 and the surviving socket's identity.
- [x] Preserve the origin gate and HTTP tests. Explain process isolation and record evidence.

## Implementation steps

1. Recall the Origin gate. Predict membership after each event and explain how splitting connections between workers affects it.
2. Compare handler-local references with a worker registry. Choose cleanup that covers exceptional exits.
3. Exercise two connections with a test-only failure. Check the prior handshake and polling behavior.

## Testing strategy

Use two TestClient WebSocket sessions against the same app. Observe membership in process without a public inspection route. Inject a failure in the second handler and verify the exception reaches the test.

## Testing prerequisites

### Required services

One Uvicorn 0.58.0 loopback worker for smoke checks. No database, Docker, broker or external API.

### Environment configuration

Windows PowerShell, Python 3.12, free port 8000. No secrets, environment variables or extra configuration. From the repository root create the environment with `python -m venv .venv` if absent. Run `$python = '.\.venv\Scripts\python.exe'` and `& $python -m pip install -r requirements.txt`.

### Manual validation checklist

- [x] Run `& $python -m pip check` and `& $python -m compileall -q main.py room.py tests`.
- [x] With Uvicorn stopped run `& $python -m pytest -q` and `& $python -m pytest -q tests/test_websocket.py -k registry` to verify membership and cleanup.
- [x] Start the app with `& $python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --log-level warning`.
- [x] In another shell repeat the [live probe](013-check-websocket-origins.md#live-probe). Run `curl.exe -i http://127.0.0.1:8000/` and repeat for /missing. Stop the worker with Ctrl+C.

### Expected outcomes

The registry empties after both handlers exit. The allowed handshake returns 101, missing and wrong-port origins return 403 and duplicate headers return 400. Expect 200 HTML and 404 for the missing path.

## Project-specific adaptations

Registry assertions replace stored data checks. No production error trigger or UI changes.

## Decisions & Trade-offs

- Prior knowledge includes the origin decision. Learner exercise offered before coding: trace both sockets, choose a cleanup point and predict a worker split.
- Handler-local references cannot enumerate peers. Use an app-owned dictionary keyed by random UUID4 hex strings. One event loop performs each mutation without awaiting. No cross-process coordination or extra service is needed for this lab.
- A normal return alone misses exceptions. Use finally for both paths and let failures propagate. Half-open detection remains item 017.

## Validation Results

- [x] Service and application started
- [x] Database tables and seed data — N/A
- [x] API endpoints and registry verified
- [x] Screenshots — N/A

31 December 2026, Windows, Python 3.12.10, base 624b04e plus item 014. One loopback worker. Dependency and compilation checks passed. All 54 tests passed in 1.38 s with the existing Starlette httpx warning. The targeted registry test also passed separately.

- In both in-process runs B opened first, then A. Two distinct sockets had distinct UUID4 keys. A exited normally, leaving only B under its original key. A test replacement for B's close method raised RuntimeError on premature data. The error propagated and the registry was empty. No production failure switch was added.
- Separate live smoke run, one attempt per case. GET / returned 200 and /missing returned 404. The Python probe observed 101 with normal close 1000, missing and wrong-port origins each returned 403 and duplicate Origin returned 400. Worker stopped.
- Worker split prediction only. Each process owns its own dictionary, so if A and B land on separate workers each sees one socket and local broadcasts cannot reach the other. Keep one worker until cross-process fan-out is designed.
- Learning review, 31 December 2026. Correct trace after review (2, 1, 0). The learner placed cleanup in the server API. Clarified that registration happens on connection and removal belongs in the handler's finally block on exit. The learner correctly predicted one connection per worker after review. Independent on cross-worker delivery. The learner explained that Worker 1 cannot reach B directly and proposed Redis Pub/Sub so Worker 2 can deliver the message through B's local socket. This remains a design exercise. The app runs with one worker.

## Completion reminder

Update only item 014 in [progress](../progress.md#stage-2--live-exchange) from 📋 to 🚧 to ✅ and link dated results.
