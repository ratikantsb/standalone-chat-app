# Item 017 — Detect and clean up stale sockets

✅ Complete · [Queue 002](../queue/queue-002.md#item-017-detect-and-clean-up-stale-sockets)

## Description

Detect silent connection loss without expiring a responsive idle browser. Bound a stuck write even when no further traffic fills the queue.

## Dependencies

[Item 016](016-broadcast-through-bounded-queues.md), [live contract](../../architecture/websocket-events.md) and the pinned SansIO backend.

## Acceptance criteria

- [x] Configure Ping interval and Pong deadline. Compare two idle peers, suppressing Pongs on only one without closing TCP.
- [x] Measure cleanup from the first ignored Ping and compare with normal closure. Verify the responsive peer still exchanges text.
- [x] Bound data and close writes. Verify registry removal, queue release and writer completion for clean, timeout and stalled paths.
- [x] Preserve validation, ordering and overflow behavior. Explain timeout trade-offs and how a half-open connection differs from a clean close.

## Implementation steps

1. Recall the bounded queue. Predict which idle peer survives and what happens when neither data nor Close arrives.
2. Compare chat inactivity, transport heartbeats and application deadlines. Configure the live worker and ensure teardown releases pending work.
3. Inject a stalled write in tests. Exercise real loopback Ping and Pong frames, compare cleanup times and record evidence.

## Testing strategy

Use a single in-process Uvicorn worker with real TCP clients so the probe can observe registry and task state without adding a diagnostic endpoint. Keep fault injection in tests and the probe only.

## Testing prerequisites

### Required services

Uvicorn 0.58.0 and websockets 16.0 on loopback port 8000. No external service, Docker, database or broker.

### Environment configuration

Windows PowerShell, Python 3.12 and free port 8000. No environment variables, secrets or additional configuration. From the repository root create a missing environment with `python -m venv .venv`. Set `$python = '.\.venv\Scripts\python.exe'` and run `& $python -m pip install -r requirements.txt`.

### Manual validation checklist

- [x] Run `& $python -m pip check` and `& $python -m compileall -q main.py room.py tests docs/experiments/017-heartbeats.py`.
- [x] With Uvicorn stopped run `& $python -m pytest -q`.
- [x] Run `& $python docs/experiments/017-heartbeats.py`. It starts and stops the app. Check timings, close codes, counts and released resources.
- [x] Start the [live worker](../../architecture/websocket-events.md#limits-and-validation-order). In another shell check `curl.exe -i http://127.0.0.1:8000/` and /missing. Run the 015 and 016 probes per [item 016](016-broadcast-through-bounded-queues.md#manual-validation-checklist). Stop with Ctrl+C.

### Expected outcomes

200 HTML, 404 for /missing, registry 2 to 1 to 0. Only the unresponsive peer times out. The survivor receives its echo and closes normally. No pending writer or retained queue remains.

## Project-specific adaptations

Simulate a silent WebSocket peer on healthy TCP. This exercises missing Pongs without changing network settings.

## Decisions & Trade-offs

- The learner previously explained full-queue eviction. Exercise offered before coding on a quiet pair and a missing Close. Overflow alone cannot detect a stalled single write.
- Use native control frames so quiet responsive clients stay connected. Choose a 2 s interval and 2 s Pong deadline for repeatable loopback checks. Detection can take roughly 4 s from loss. Short timers cost traffic and can misclassify a delayed event loop. Revisit outside this lab.
- Bound each data and Close write independently at 2 s. Use 1013 for a stalled writer, preserving the existing overload policy. Cleanup precedes the best-effort Close. Backend heartbeat failure uses 1011.

## Validation Results

- [x] Service and application started
- [x] Database and seed data — N/A
- [x] HTTP, WebSocket and cleanup checks
- [x] Screenshots — N/A

31 December 2026, Windows Python 3.12.10, base 05bc167 plus item 017. Dependency and compilation checks passed. All 76 tests passed in 1.99 s with the existing Starlette httpx warning. Tests shortened the data deadline to 200 ms and Close deadline to 20 ms. A blocked send with just one waiting item triggered 1013, emptied the queue and left the other peer usable. A separately blocked Close returned after its deadline.

[Live probe](../../experiments/017-heartbeats.py), three fresh pairs on one worker. Measured from intercepting the Pong for the first Ping or initiating normal Close until the registry entry was gone, the writer finished and the queue drained. Measurements include scheduling and client close processing. Zero indicates rounding to milliseconds.

| Trial | Missing Pong (1011) | Clean Close (1000) |
| --- | ---: | ---: |
| 1 | 2.062 s | 0.000 s |
| 2 | 2.015 s | 0.000 s |
| 3 | 2.000 s | 0.015 s |

- Each pair went from two entries to one to zero. The quiet responder exchanged a chat after the timeout. Weak references confirmed both queues and writers were collectible before worker shutdown. The probe suppressed only Pong and could still receive Close. A real network outage may prevent the client observing 1011.
- Separate live regression run returned 200 HTML and 404. The validation probe observed two valid broadcasts and no rejected broadcasts. Both peers received 40 ordered events, with 10 A-first and 10 B-first pairs. Workers stopped.
- Learning review, 31 December 2026. Independent on retaining A. With hints on B. The learner identified possible silent loss. A clean Close signals departure directly. A half-open socket may produce neither data nor Close, so waiting on chat alone can leave a stale entry. The Pong deadline bounds that wait while allowing idle sessions. On retest the learner identified the lack of a signal after Wi-Fi loss. Clarified that TCP can also report failure without a WebSocket Close. Passed the heartbeat timing retest after review. The learner correctly predicted about 4 seconds from loss just after a Pong, allowing 2 seconds to the next Ping and 2 seconds for its reply.

## Completion reminder

Update only item 017 in [progress](../progress.md#stage-2--live-exchange) from 📋 to 🚧 to ✅ with dated evidence.
