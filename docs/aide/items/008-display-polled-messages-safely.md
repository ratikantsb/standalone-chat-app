# Item 008 — Display polled messages safely

✅ Complete · [Queue 001](../queue/queue-001.md#item-008-display-polled-messages-safely) · [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers)

## Description

Show the shared room on the existing home page. Two browser profiles must be able to exchange messages in both directions without reloading. Keep each reader’s position consistent with what the page actually displayed, including when a response is slow or fails.

## Dependencies

Follow the [browser contract](../../architecture/send-and-poll.md#browser-behavior), [item 006 poll route](006-read-new-messages-by-cursor.md) and [item 007 send form](007-send-text-from-the-browser.md). Preserve the single-worker in-memory API. Leave the restart and diagnostics drill to item 009 and timed comparisons to item 010.

## Acceptance criteria

- [x] Each page starts with `GET /message/fetch-new/` without a query. Display an empty state for an empty room. Subsequent reads use `?after=<next_after>` from the last successfully displayed result.
- [x] Default to two seconds and provide a labelled interval control with at least one other positive setting. Keep at most one poll in flight per page, including during interval changes, retries and recovery. A slow GET must leave the send form usable.
- [x] Both profiles see the same messages in ascending ID order. Render untrusted strings through `textContent` or text nodes. Preserve whitespace, line breaks and Unicode. Wrap long text without horizontal page overflow.
- [x] Render each ID once. Equal text with different IDs appears twice. Empty reads and replayed IDs add no rows. Advance the local cursor only after a successful render. A send acknowledgement never advances it.
- [x] Surface poll status accessibly and independently of send feedback. Polling must preserve the current draft and keyboard focus.
- [x] Apply the recovery rules below. A failed update must leave the last successful view and position intact.
- [x] The learner explains why rendering precedes cursor advancement, how literal text protects the page and how the scheduler avoids overlapping GETs.

## Implementation steps

1. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Predict what happens when a GET takes longer than the interval. Compare a repeating timer with scheduling after completion. Offer the literal-text renderer or replay test as an independent exercise.
2. Add a failing page test in `tests/test_main.py`. Extend the HTML in `main.py` with a message list, labelled timing control and visible status. Keep the existing form and POST handling independent.
3. Track the per-page cursor, displayed IDs, recovery mode and pending timer. Start with a snapshot. Use one scheduling path for success, failure and interval changes. Cancel stale timers and guard against concurrent reads.
4. Check HTTP status before consuming success data. Validate the response shape, integer IDs, order, text and cursor consistency. Prepare DOM updates off-page, apply them, then commit the corresponding IDs and cursor. Prevent a partial render from losing messages on retry.
5. Exercise the browser scenarios below, inspect the network waterfall and record results, limitations and learner reasoning. Update the [contract](../../architecture/send-and-poll.md) if implementation details need clarification.

## Testing strategy

Run the existing pytest suite and check the new controls through TestClient. Use a real browser for JavaScript behavior. Use controlled response overrides or a temporary browser test harness for hard-to-reproduce failures. Record the requested URLs, visible rows and next request after each case.

| Scenario | Expected behavior |
| --- | --- |
| Empty snapshot then two distinct sends of identical text | Start at zero. Show two rows with distinct IDs. Replaying a response or polling while idle adds none. |
| Local POST returns ID 5 while the last displayed ID is 3 | Next GET still uses 3 and displays both 4 and 5. |
| Offline, 5xx, malformed JSON, inconsistent payload or forced render exception | Show an error. Retry the same read after the interval. Restore normal status after success without skipping or duplicating rows. |
| 400 invalid cursor | Show a corrective action and stop automatic requests until the invalid query is corrected. Verify a fresh read can resume polling. |
| 410 expired cursor | Show “Some messages are no longer available.” Request a snapshot without a query. |
| 409 future cursor | Warn that the room may have restarted. Request a snapshot without a query. |
| Recovery snapshot fails, then succeeds | Keep the warning visible and retry without a query. Replace the list, displayed IDs and cursor together on success, including for an empty snapshot. |
| Response latency exceeds the selected interval | Changing the interval during the slow read creates no second GET or extra timer. Verify the next read uses the new setting. |

## Testing prerequisites

### Required services

Only the local FastAPI 0.169.0 application with Uvicorn 0.58.0 on TCP port 8000, one worker. No Docker, database, external API or queue.

### Environment configuration

Use Windows PowerShell at the repository root, Python 3.12 (tested with 3.12.10), curl.exe and two independent Chrome or Edge profiles with DevTools. Keep both pages visible. Reserve loopback port 8000. No secrets, environment variables or new configuration files are required. Create the virtual environment if absent.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Manual validation checklist

- [x] Build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] With Uvicorn stopped, run `.\.venv\Scripts\python.exe -m pytest -q`. Confirm all tests pass.
- [x] Services started — no separate services required.
- [x] Start a fresh app with `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`.
- [x] Open http://127.0.0.1:8000/ in both profiles. In Network, verify each starts without a query and then requests `after=0` at the default setting.
- [x] Send `<b>Hello</b>` from A. After B displays it, send `Hi 😀` from B. Inspect both lists and confirm the tags appear literally with no generated bold element. Leave an unsent draft in A while B replies.
- [x] Wait for two empty reads per page. Verify two rows remain and the draft is unchanged. Run `curl.exe -i http://127.0.0.1:8000/message/fetch-new/` and `curl.exe -i http://127.0.0.1:8000/message/fetch-new/?after=2`.
- [x] In A throttle requests above the selected interval, change the interval mid-request and inspect at least three completed polls. Capture a waterfall showing no overlap. Restore normal speed.
- [x] Take A offline, send from B, then reconnect A. Verify the missed message appears once. Exercise the remaining controlled failures in the table and capture evidence.
- [x] Verify `curl.exe -i http://127.0.0.1:8000/` returns 200 HTML and `curl.exe -i http://127.0.0.1:8000/missing` returns 404. Stop Uvicorn with Ctrl+C.

## Expected outcomes

The initial snapshot is empty. After the two sends, a fresh snapshot returns 200 with IDs 1 and 2. The follow-up at 2 returns 200 with `{"messages":[],"next_after":2}`. Both profiles show the two original strings exactly once each. Peak concurrent polls per page is one. The offline reader catches up from its last successful position.

## Project-specific adaptations

Compilation covers Python. Browser checks cover scheduling, DOM safety and recovery. Use synthetic messages and the snapshot endpoint for data verification. Record timing evidence for overlap only. The full performance experiment belongs to item 010.

## Decisions & Trade-offs

- Schedule a single timeout after each completed poll. A pending guard covers interval changes. The selected delay excludes network and render time, so slow responses reduce polling frequency.
- Use the last rendered ID to skip replayed IDs because the room assigns consecutive IDs. Validate each batch and construct detached text nodes before changing the list. A snapshot replaces the list and resets the cursor. Incremental reads leave older displayed rows in the page until reload or recovery, so long sessions can accumulate DOM nodes.
- Keep the recovery flag separate from the last displayed cursor. A failed snapshot retries without a query. A 400 pauses until the user requests a fresh snapshot. Warnings about gaps and restarts persist.

## Validation Results

29 December 2026

- [x] Service and application started — temporary Uvicorn 0.58.0, one worker on 127.0.0.1:8000. Shut down after each run.
- [x] Database tables and seed data — N/A
- [x] API endpoints verified — both pages loaded, POST returned IDs 1 and 2, snapshot contained two records, after=2 returned an empty array with next_after 2. Missing route returned 404.
- [x] Evidence — [reader A with draft](008-reader-a.png), [reader B with literal tags](008-reader-b.png), [recovery](008-recovery.png), [waterfall plotted from Chrome resource timings](008-waterfall.svg).
- [x] New page test initially failed on the missing list. pip check and compileall passed. pytest -q passed 43 tests in 1.36 seconds with the existing Starlette TestClient httpx deprecation warning.
- [x] A temporary Node harness used two isolated headless Chrome contexts. Both displayed literal tags and Unicode. Empty polls preserved rows and draft focus. An offline reader caught up once after reconnecting. Identical text with distinct IDs appeared twice. A second run verified that POST 5 left cursor 3 intact until GET displayed 4 and 5. A 500-character multiline message wrapped without horizontal overflow.
- [x] Verified the two-second default and one- and five-second settings. With 2300 ms simulated latency, changed from one to two seconds during a read. Three requests ran at 7270–9599, 11616–13922 and 15925–18231 ms since navigation. Peak concurrent polls for that sequence was one.
- [x] Controlled browser responses exercised replay, 500, malformed JSON, inconsistent cursor, failed DOM insertion, 410 with failed then successful recovery, 409 with empty recovery and 400 with manual reload. These cases used browser overrides. Offline recovery used real requests.
- [x] Learner review — independently identified overlapping requests, HTML injection and missed messages after premature cursor advancement. The mentor clarified that the page can skip messages still retained in the room. The assistant implemented the renderer and replay check for review.

## Completion reminder

Update [docs/aide/progress.md](../progress.md) for item 008 from 📋 to 🚧 when implementation starts and to ✅ after verification. Link the evidence and record the learning outcome.
