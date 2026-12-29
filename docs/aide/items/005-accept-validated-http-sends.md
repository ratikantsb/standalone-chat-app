# Item 005 — Accept validated HTTP sends

✅ Complete · [Queue 001](../queue/queue-001.md#item-005-accept-validated-http-sends) · [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers)

## Description

Connect `POST /message/send/` to one shared, temporary room. A sender should be able to tell whether the server accepted the text and which sequence number it assigned. Explain what remains unknown if the response is lost.

## Dependencies

Use the [Windows baseline](002-establish-windows-application-baseline.md), [item 003 wire contract](../../architecture/send-and-poll.md#send) and [item 004 room](004-bound-the-temporary-room.md). Leave polling to item 006. Browser changes, persistence, deduplication and multiple workers are outside this item.

## Acceptance criteria

- [x] Accept a UTF-8 JSON object containing only a string field named `message`. Preserve the decoded text exactly, including surrounding whitespace and combining characters. Count all Unicode code points without normalization. Allow 1–500 inclusive unless all characters are whitespace.
- [x] Append exactly once per valid request. Return 201 Created with only the assigned integer, e.g. `{"message_id":1}`. Two clients sending identical text to a fresh room receive IDs 1 and 2 in sequential request order.
- [x] Apply the rejection rules below in order. Return only `{"error":"<code>"}` without echoing input. Every rejection preserves all retained records and the next ID, even at capacity.
- [x] All send responses use UTF-8 JSON, `Content-Type: application/json` and `Cache-Control: no-store`. Existing home and missing routes retain their behavior.
- [x] The learner explains why 201 confirms only an append in volatile memory, why receipt or reading by another browser is unknown, and why retrying after a lost response can duplicate a message.

## Testing strategy

Use pytest and FastAPI TestClient in `tests/test_main.py`. Isolate each case with a fresh `Room` and share it across clients within a case. Check status, headers and exact decoded JSON for each response. Use raw request bytes for malformed inputs.

| First failing check | Example cases | Status | Error code |
| --- | --- | --- | --- |
| Media type | `text/plain` with body `Hi` | 415 | `unsupported_media_type` |
| JSON syntax | Empty body or truncated `{"message":` with JSON media type | 400 | `invalid_json` |
| Shape or text | Array, missing or extra key, number, null, escaped lone surrogate, empty string, whitespace only per `str.isspace()` including 501 spaces | 422 | `invalid_message` |
| Length | `"😀" * 500 + "x"` or 500 letters plus a space | 422 | `message_too_long` |

Test one character, padded decomposed text and 500 emoji as successes. Match each returned ID and exact text to `Room.snapshot()`. For each failure compare snapshots before and after, then send valid text and check the next consecutive ID. Include a full room where rejection retains IDs 1–100 and the next success leaves IDs 2–101.

## Implementation steps

1. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Have the learner predict the responses and room contents for a valid send, a rejection and a retry. Agree on a test for the learner to write.
2. Add the route tests and observe the missing route failure. Wire a single `Room` into the FastAPI application in `main.py` so tests can replace it and future reads can share it.
3. Validate media type, JSON and decoded content before calling `Room.append(message)`. Map failures to the contract locally. Check that framework defaults do not expose validation details.
4. Use the ID returned by the append directly. Run the suite and live checks below. Review predictions with the learner and record evidence and trade-offs.

## Testing prerequisites

### Required services

No external services, Docker images, databases or queues. Live checks use FastAPI 0.169.0 on Uvicorn 0.58.0 with one worker on loopback TCP port 8000. TestClient runs in process.

### Environment configuration

Use Windows PowerShell at the repository root, Python 3.12 (tested with 3.12.10), curl.exe and a free port 8000. No environment variables, secrets or extra configuration files are required. Create the environment if absent and install the pins.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Manual validation checklist

- [x] With Uvicorn stopped, build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] Run `.\.venv\Scripts\python.exe -m pytest -q` and confirm all tests pass.
- [x] Services started — no separate services required.
- [x] Start a fresh application with `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`.
- [x] In a second PowerShell window, run the following requests once in order with no other writers.

```powershell
$url = 'http://127.0.0.1:8000/message/send/'
foreach ($text in @('Hi', ('a' * 500), ('a' * 501), 'Hi')) {
    $body = @{message = $text} | ConvertTo-Json -Compress
    $body | curl.exe -i -H 'Content-Type: application/json' --data-binary '@-' $url
}
'{"message":' | curl.exe -i -H 'Content-Type: application/json' --data-binary '@-' $url
```

- [x] Verify the responses below and check the snapshot assertions for stored text and unchanged data after rejection.
- [x] Check health with `curl.exe -i http://127.0.0.1:8000/` and `curl.exe -i http://127.0.0.1:8000/missing`. Stop Uvicorn with Ctrl+C.

## Expected outcomes

Compilation and pip checks succeed. The live sequence returns 201 with ID 1, 201 with ID 2, 422 with `message_too_long`, 201 with ID 3 and 400 with `invalid_json`. The home page returns 200 HTML containing Standalone Chat and the missing path returns 404.

## Project-specific adaptations

The checklist uses compilation for the build, the home page for health and in-process snapshots for data verification until polling exists. Use synthetic text and record the learner's explanation alongside test results.

## Decisions & Trade-offs

- Store one Room on app.state. This reuses the locked append operation across requests and makes test isolation explicit. Multiple workers would have independent histories.
- Decode UTF-8 and JSON locally to control error precedence and avoid echoing input. Treat repeated keys as extra fields. Reject nonfinite JSON constants and unpaired surrogates. This requires manual validation and buffers the body before enforcing the character limit.
- Restore the original room explicitly after every test. A stricter fixture check exposed that monkeypatch cleanup removed the dynamic state attribute after the first case.

## Validation Results

29 December 2026

- [x] Service started — Uvicorn 0.58.0, one worker on 127.0.0.1:8000.
- [x] Application started successfully — temporary uvicorn.Server running main:app with automatic shutdown.
- [x] Database tables verified — N/A
- [x] Seed data verified — N/A
- [x] API endpoints verified — baseline POST returned 404. Live curl checks returned 201 (1), 201 (2), 422 (message_too_long), 201 (3), 400 (invalid_json), all JSON with no-store. GET / returned 200 HTML and /missing returned 404. Live checks preceded the duplicate-key refinement.
- [x] Screenshots captured — N/A
- [x] pip check and compileall passed. Windows asyncio stalled creating a socket in the sandbox. With loopback access, pytest -q passed all 26 tests in 1.34 s including duplicate keys and unchanged full-room snapshots. Existing TestClient httpx deprecation warning remains.
- [x] Learner review, 29 December 2026 — independently identified 201 as successful creation. The assistant wrote the tests. With hints, the learner recognized that a lost reply can leave a visible message and explained why a retry should reuse the original key if the server supports idempotency. The learner predicted guaranteed receipt. The mentor clarified that the recipient must successfully poll while the message remains available. The current send route accepts each valid retry as a new message.

## Completion reminder

Update [docs/aide/progress.md](../progress.md) from 📋 to 🚧 when implementation starts and to ✅ after verification. Link this item and record the evidence.
