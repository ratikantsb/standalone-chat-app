# Item 006 — Read new messages by cursor

✅ Complete · [Queue 001](../queue/queue-001.md#item-006-read-new-messages-by-cursor) · [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers)

## Description

Implement `GET /message/fetch-new/` so two readers can catch up independently. Each reader supplies its own last processed ID. The server returns messages in append order and reports when eviction has left a gap. A read never consumes a message.

## Dependencies

Follow the [poll contract](../../architecture/send-and-poll.md#poll) from item 003. Use the [100-message room](004-bound-the-temporary-room.md) through `request.app.state.room` and the [validated send route](005-accept-validated-http-sends.md). Keep one worker. Browser code, automatic retries, persistence and restart detection are outside this item.

## Acceptance criteria

- [x] With no query, return 200 and all retained messages, even after eviction. A fresh empty room returns `{"messages":[],"next_after":0}`.
- [x] For a valid explicit cursor, return only IDs strictly greater than `after`, ascending. Preserve exact text and repeated sends. Each record has only integer `message_id` and string `message`. Integer `next_after` is the latest ID in the same snapshot, or zero for an empty room.
- [x] A caught-up read returns 200, an empty array and the same position. Two clients can replay the same query against unchanged data and receive identical results. Successful and failed reads preserve the room and next send ID.
- [x] Apply the following checks in order. Errors contain only the specified JSON field. All poll responses use UTF-8 `application/json` and `Cache-Control: no-store`.

| Condition | HTTP | Exact body |
| --- | --- | --- |
| Query supplied without exactly one `after` and no other keys, or value fails the full ASCII pattern `0\|[1-9][0-9]*` | 400 | `{"error":"invalid_cursor"}` |
| Valid position above latest ID | 409 | `{"error":"future_cursor"}` |
| Nonempty room and position below oldest retained ID minus one | 410 | `{"error":"expired_cursor"}` |

- [x] The learner explains where each position lives, why a send acknowledgement cannot safely advance it and why a fresh snapshot after a gap cannot recover evicted records.

## Implementation steps

1. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Predict what a paused reader sees when another reader polls twice. Compare returning the whole room on every read with filtering by cursor. Offer the two-reader test as an independent exercise.
2. Add failing route tests in `tests/test_main.py` using the existing room fixture. Start with an empty room and an ordered response after two sends.
3. Add the GET handler in `main.py`. Inspect all query pairs before conversion so duplicates and unexpected keys remain visible. Preserve the distinction between omitted and explicit zero. Handle very long valid decimal values without triggering an integer conversion failure.
4. Call `Room.snapshot()` once per valid query. Derive bounds, check for gaps, filter records and build the response from that immutable tuple. Keep the existing lock and storage API. Store no reader state on the server.
5. Run the tests and live sequence below. Review the learner's prediction, record observations and update the implementation status in the contract.

## Testing strategy

Use two FastAPI TestClient instances sharing one fresh room per case. Track A and B positions separately in the test. Check exact status, JSON, field types and headers for successes and errors.

- **Independent reads.** Both start at 0. Send M1 and let B advance to 1. Send M2. A reads IDs 1 and 2, replays from 0, then gets an empty result from 2. B still receives ID 2 from 1. Include identical Unicode messages with surrounding whitespace.
- **Invalid input.** Cover `?after=`, `?after=-1`, `?after=01`, `?after=1.0`, encoded whitespace, a non-ASCII digit, unknown keys, mixed keys and repeated values. A duplicate future value must yield 400 before range checks. Test 409 for 1 in an empty room and for a 5,000-digit positive decimal in process.
- **Retention boundary.** At 100 sends, zero still works. After send 101, zero expires, 1 returns IDs 2–101, 100 returns only 101 and 101 returns an empty list. Omission returns IDs 2–101. Compare snapshots before and after reads and confirm the next send gets 102.
- **Concurrent append.** Use a controlled snapshot wrapper that appends M2 after capturing M1 but before returning that tuple. The first response must contain only M1 with position 1. Reading from 1 must then return M2. Avoid timing-dependent sleeps.

## Testing prerequisites

### Required services

No external services, Docker images, databases, queues or third-party APIs. Live checks use FastAPI 0.169.0 and Uvicorn 0.58.0 on loopback TCP port 8000 with one worker. TestClient runs in process.

### Environment configuration

Use PowerShell at the repository root on Windows, Python 3.12 (tested with 3.12.10), curl.exe and a free port 8000. No secrets, environment variables or extra configuration files are needed. Create the virtual environment if absent and install the pinned dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Manual validation checklist

- [x] With Uvicorn stopped, build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] Run `.\.venv\Scripts\python.exe -m pytest -q` and verify the full suite passes.
- [x] Services started — no separate service commands required.
- [x] Start a fresh application with `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`.
- [x] In a second PowerShell window, run this sequence once without other writers. Each saved variable represents a different reader.

```powershell
$base = 'http://127.0.0.1:8000'
$poll = "$base/message/fetch-new/"
$send = "$base/message/send/"
$a = (Invoke-RestMethod -Uri $poll).next_after
$b = (Invoke-RestMethod -Uri $poll).next_after
Invoke-RestMethod -Uri $send -Method Post -ContentType application/json -Body '{"message":"M1"}'
$b = (Invoke-RestMethod -Uri "${poll}?after=$b").next_after
Invoke-RestMethod -Uri $send -Method Post -ContentType application/json -Body '{"message":"M2"}'
curl.exe -i "${poll}?after=$a"
curl.exe -i "${poll}?after=$b"
curl.exe -i "${poll}?after=2"
curl.exe -i "${poll}?after=-1"
curl.exe -i "${poll}?after=3"
3..101 | ForEach-Object {
    $body = @{message = "M$_"} | ConvertTo-Json -Compress
    Invoke-RestMethod -Uri $send -Method Post -ContentType application/json -Body $body -ErrorAction Stop | Out-Null
}
curl.exe -i "${poll}?after=0"
$recovery = Invoke-RestMethod -Uri $poll
$recovery.messages.Count
$recovery.messages[0]
$recovery.messages[-1]
$recovery.next_after
```

- [x] Verify data against the outcomes below, including the first and last recovered records and the error headers.
- [x] Check `curl.exe -i http://127.0.0.1:8000/` for 200 HTML containing Standalone Chat and `curl.exe -i http://127.0.0.1:8000/missing` for 404. Stop Uvicorn with Ctrl+C.

## Expected outcomes

Both initial positions are 0. The first two sends return 201 with IDs 1 and 2. A receives M1 and M2, B receives only M2, and the read from 2 returns `{"messages":[],"next_after":2}`. All three reads return 200 with position 2. The next three curl polls return 400 invalid_cursor, 409 future_cursor and, after eviction, 410 expired_cursor. Recovery returns 100 records from M2 through M101 with position 101.

## Project-specific adaptations

Use compilation as the build check, the home page for health and HTTP responses plus room snapshots for data verification. The live exercise uses the actual 100-entry limit. The three-entry contract trace remains a teaching example.

## Decisions & Trade-offs

- Each reader supplies its own cursor. Filtering at most 100 records reduces idle payloads while keeping reads independent. Readers must retain their positions and handle gaps.
- Validate all query pairs before conversion. Framework integer coercion would accept forms such as leading zeros. Compare digit counts first so extremely long valid decimal strings return 409 safely.
- Use one immutable snapshot for bounds, records and next_after. An append after capture waits until the next poll for visibility. This prevents a reader from skipping a concurrent write.

## Validation Results

29 December 2026

- [x] Service started — Uvicorn 0.58.0 on 127.0.0.1:8000 with one worker.
- [x] Application started successfully — temporary uvicorn.Server with automatic shutdown. Used HTTPX to assert live responses in place of manual curl inspection.
- [x] Database tables and seed data — N/A
- [x] API endpoints verified — the initial poll test failed with 404 before implementation. Live POSTs returned 201 for IDs 1–101. Polls from 0, 1 and 2 after two sends returned [1, 2], [2] and [] with position 2. Invalid, future and expired positions returned 400, 409 and 410 with the expected JSON and no-store headers. Home returned 200 and /missing returned 404.
- [x] Screenshots captured — N/A
- [x] pip check and compileall passed. pytest -q passed 41 tests in 1.17 seconds with the existing Starlette TestClient httpx deprecation warning. Tests used Windows loopback access outside the restricted sandbox.
- [x] Two TestClients verified independent replay. A controlled append after snapshot capture appeared on the next poll. After 101 live sends, explicit zero expired while position 1 and a fresh snapshot both returned IDs 2–101.
- [x] Learner review — independently predicted B resumes at 2 while A continues after 3, explained that advancing to 5 skips unseen message 4 and recognized that eviction makes message 1 unavailable. The learner proposed server-side storage for cross-device resume. The mentor clarified that each client currently holds its own position and sends it as after. The assistant wrote the two-reader test for review.

## Completion reminder

Update [docs/aide/progress.md](../progress.md) for item 006 from 📋 to 🚧 when work begins and to ✅ after verification. Link the evidence and record the learner review.
