# Item 009 — Verify restart behavior and diagnostics

✅ Complete · [Queue 001](../queue/queue-001.md#item-009-verify-restart-behavior-and-diagnostics) · [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers)

## Description

Demonstrate what survives a worker restart. Trace successful and rejected requests without exposing message text or secrets. Keep the drill reproducible with disposable data.

## Dependencies

Use the [two-reader page](008-display-polled-messages-safely.md), [temporary room](004-bound-the-temporary-room.md) and [restart contract](../../architecture/send-and-poll.md#browser-behavior). Use one loopback worker. Persistence, account state and the item 010 performance study remain outside scope.

## Acceptance criteria

- [x] Two isolated profiles send and display one synthetic message each before shutdown. Confirm failed polls while the server is down.
- [x] Start a new worker, reload both pages and verify zero old rows and an empty snapshot before sending again. Exchange new text both ways, starting again at ID 1.
- [x] Successful and rejected requests return unique opaque server-generated request IDs that match diagnostic entries. Preserve the existing JSON contract.
- [x] Inspect actual server output and verify no synthetic message, credential, cookie, caller ID or URL markers appear. Use allowlisted diagnostic fields and no raw request or response dumps.
- [x] Record replay steps and evidence. The learner explains process-local history, stale browser state, reused sequence numbers and the purpose of a request ID.

## Implementation steps

1. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Predict the first read after restart. Compare raw access logs with a minimal structured event and offer the learner a log review.
2. Add regression tests for IDs, correlation and marker exclusion. Implement request diagnostics and account for Uvicorn access output.
3. Verify the suite, run the drill below and inspect both output streams. Record only sanitized evidence. Update item 009 in progress.

## Testing strategy

Use pytest and TestClient with isolated room state. Check valid and rejected sends, reads, malformed query and missing route. Compare the response ID with the log event and reject reuse of a supplied ID. Run two distinct Uvicorn processes sequentially to verify real process loss independently of fixture resets.

## Testing prerequisites

### Required services

FastAPI 0.169.0 with Uvicorn 0.58.0 on 127.0.0.1 TCP port 8000, one worker. No Docker, external services, database or queue.

### Environment configuration

Windows PowerShell at the repository root, Python 3.12, curl.exe and two separate Chrome or Edge profiles. Reserve port 8000. No environment variables, secrets or new configuration files required. Use synthetic values only. Create the environment if absent.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Manual validation checklist and replay

- [x] Build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] With Uvicorn stopped run `.\.venv\Scripts\python.exe -m pytest -q`.
- [x] Services started — no separate service commands required.
- [x] Run `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`. Inspect both output streams throughout.
- [x] Open http://127.0.0.1:8000/ in two profiles. Send before-A then before-B from their respective pages. Check both pages show IDs 1 and 2. Match the Network response X-Request-ID for each send with the corresponding log.
- [x] From another shell run the probes below. Use only fake markers. Confirm the rejected requests leave the room unchanged.

```powershell
$base = 'http://127.0.0.1:8000'
'{"message":"probe-body","extra":true}' | curl.exe -i -H 'Content-Type: application/json' -H 'Authorization: Bearer probe-auth' -H 'Cookie: sid=probe-cookie' -H 'X-Request-ID: probe-caller' --data-binary '@-' "$base/message/send/"
curl.exe -i "$base/message/fetch-new/?after=probe-query"
curl.exe -i "$base/message/fetch-new/"
curl.exe -i "$base/missing"
```

- [x] Stop with Ctrl+C, keep both pages open until poll failures appear, then repeat the same launch command. Verify the new process and reload both pages before sending. Repeat the snapshot GET and check both empty views.
- [x] Send after-A then after-B from the respective pages. Verify both views and repeat the snapshot GET. Check GET / returns 200 HTML and /missing returns 404.
- [x] Stop the new worker. Match rejection IDs and statuses and check both runs for all message and probe markers. Keep raw logs out of version control.

## Expected outcomes

Before restart the snapshot contains only before-A and before-B. The probes return 422, 400, 200 and 404 respectively. The new worker returns 200 with `{"messages":[],"next_after":0}`. The final snapshot contains only after-A and after-B at IDs 1 and 2 with next_after 2. Each request has a distinct diagnostic ID even when message IDs repeat. Marker matches total zero.

## Project-specific adaptations

Use compilation as the build, GET / as health and the snapshot API for data checks. Preserve synthetic screenshots separately from diagnostic logs. A numeric cursor alone cannot reliably identify a restart if the new room has caught up.

## Decisions & Trade-offs

- Use a random UUID4 per HTTP response. Return X-Request-ID and log only request_id, operation and status. Unknown paths use other. A caller-provided ID never determines the event ID. Message IDs can repeat across restarts and cannot identify failed sends.
- Disable the process-wide uvicorn.access logger during the application lifespan and restore its previous state on shutdown. Its default formatter includes raw queries. This assumes one app per worker with lifespan enabled. Revisit logging configuration before sharing a process or adding proxies. The checks cover normal HTTP responses and handled rejections. They do not establish safety for unhandled exceptions, debug traces or malformed transport traffic.
- Keep storage unchanged. Room creates a bounded deque and initializes the next ID to 1. Stopping the worker releases this memory. A browser retains its already rendered DOM until it replaces the view.

## Validation Results

29 December 2026 · Working tree based on b0f8d20 · One restart on Windows

- [x] Service and application started — Uvicorn 0.58.0 on 127.0.0.1:8000, one worker per launch. A temporary Node harness launched separate Python processes 14460 and 17948 sequentially using uvicorn.Server. Both shut down cleanly. Chrome used two isolated headless contexts.
- [x] Database tables and seed data — N/A. No database is configured.
- [x] API results — GET / returned 200, missing path 404. Four browser sends returned 201. Rejected send 422 and invalid cursor 400 left the original two records intact. Three API snapshots showed exactly the before pair, an empty array with next_after 0, then the after pair. IDs restarted at 1.
- [x] Diagnostics — 32 distinct UUID4 events across both runs. All 29 captured response IDs matched event IDs and statuses. Three setup requests were outside the header comparison. Zero matches for synthetic messages or probe markers across stdout and stderr. Raw logs stayed in memory.
- [x] Build and tests — initial test failed on missing X-Request-ID. pip check and compileall passed. pytest -q passed 44 tests in 1.44 seconds with the existing Starlette TestClient httpx deprecation warning.
- [x] Learner review — after the drill, the learner distinguished the worker’s volatile deque from the browser’s rendered rows and identified the lack of persistence. With guidance, reviewed how Room initializes its separate counter to 1 and why a 422 has a request ID even though no message ID was assigned. The learner raised privacy concerns. The mentor clarified that either identifier can link records and logs must still exclude sensitive fields.

### Browser evidence

| Phase | Reader A | Reader B |
| --- | --- | --- |
| Before shutdown | [Two messages](009-before-a.png) | [Two messages](009-before-b.png) |
| Worker stopped | Two stale rows confirmed | [Offline with two stale rows](009-offline.png) |
| Reloaded after restart | [Empty](009-empty-a.png) | [Empty](009-empty-b.png) |
| Fresh exchange | [New pair](009-after-a.png) | [New pair](009-after-b.png) |

### Selected diagnostic events

| Operation | Status | Matched X-Request-ID |
| --- | --- | --- |
| send | 201 | 6313f2585a1e484fac4ba2adcc878344 |
| send | 422 | 99cc18fb4566447cac3a8c357127f37b |
| poll | 400 | c96833cf170546f58a63b92681742969 |
| send after restart | 201 | 2952ce7a79c24358bc38770eb85a304c |

## Completion reminder

Update [progress](../progress.md) for item 009 from 📋 to 🚧 when implementation starts and ✅ after verification. Link evidence and the learning outcome.
