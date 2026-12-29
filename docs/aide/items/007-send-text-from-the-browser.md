# Item 007 — Send text from the browser

✅ Complete · [Queue 001](../queue/queue-001.md#item-007-send-text-from-the-browser) · [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers)

## Description

Let a user submit synthetic text from the home page and see whether the server accepted it. Preserve work when a send fails. Keep the page usable without a reload.

## Dependencies

Use the [send contract](../../architecture/send-and-poll.md#send) and [item 005](005-accept-validated-http-sends.md). Use [item 006](006-read-new-messages-by-cursor.md) for independent data verification. Leave automatic polling and message display to item 008.

## Acceptance criteria

- [x] Keep the existing heading. Provide a labelled multiline field, visible limit guidance, submit button and accessible status area. Support keyboard use and narrow screens.
- [x] Plain JavaScript sends one same-origin JSON POST to `/message/send/` per submission with only the exact message string. Prevent overlapping submissions and navigation.
- [x] Show the assigned ID and clear the submitted draft only on 201 with a positive integer message_id. Never advance a reader cursor or claim recipient delivery.
- [x] Preserve the draft on HTTP errors, connection failures and malformed acknowledgements. Show understandable feedback, restore controls and avoid automatic retries. Allow 501 characters to reach the API.
- [x] The learner explains what a 422 and a missing response establish about acceptance and why retrying can duplicate a send.

## Implementation steps

1. Use the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Predict fetch behavior for rejection and connection loss. Offer failure handling as an exercise.
2. Add a failing page test. Extend the existing HTML in main.py with semantic controls and responsive styles.
3. Handle submit, await fetch, inspect the response and update feedback through textContent. Protect the draft while pending and restore controls on every exit.
4. Inspect requests in a browser, verify room contents independently and review the predictions.

## Testing strategy

Use pytest and TestClient to check the page and existing API. Exercise JavaScript in a browser. Inspect request bodies, status, response JSON and draft contents. Try whitespace, padded Unicode, 500 and 501 code points, rapid resubmission and a stopped server.

## Testing prerequisites

### Required services

Only FastAPI 0.169.0 and Uvicorn 0.58.0 on 127.0.0.1 TCP port 8000 with one worker. No external services, Docker, database or queue.

### Environment configuration

Windows PowerShell at repository root, Python 3.12, Chrome or Edge with DevTools, curl.exe and a free port 8000. No secrets, environment variables or new config files. Create the environment if absent.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Manual validation checklist

- [x] Build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] With Uvicorn stopped run `.\.venv\Scripts\python.exe -m pytest -q`.
- [x] Services started — no external commands needed.
- [x] Start a fresh app with `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`.
- [x] Open http://127.0.0.1:8000/ and DevTools Network. Send Hi. Inspect the JSON request and acknowledgement. Check the status and empty field.
- [x] Paste 501 letters generated with `('a' * 501) | Set-Clipboard` or equivalent. Send and check rejection, unchanged draft and enabled controls.
- [x] In another terminal run `curl.exe -i http://127.0.0.1:8000/message/fetch-new/` to verify only Hi was stored. Check GET / returns 200 HTML and GET /missing returns 404.
- [x] Keep the page open, stop Uvicorn with Ctrl+C, enter a short draft and submit. Inspect the failed connection, preserved draft and feedback.

## Expected outcomes

A fresh send returns 201 and `{"message_id":1}`. Oversized input returns 422 and `{"error":"message_too_long"}`. The snapshot contains ID 1 only with next_after 1. The stopped server gives no HTTP status. Neither failure clears the draft.

## Project-specific adaptations

Compile Python and verify JavaScript separately in a browser. Use the room snapshot for data checks and the home route for health. Capture synthetic examples only.

## Decisions & Trade-offs

- Keep inline JavaScript and CSS in the existing single page. This avoids a build step. Revisit separation as the page grows.
- Count code points with Array.from and allow oversized submissions so the API can explain the rejection. Native maxlength counts UTF-16 units.
- Lock editing and submission while waiting. This briefly limits editing but protects drafts against duplicate clicks and clearing newer changes. No automatic retries after uncertain outcomes.

## Validation Results

29 December 2026

- [x] Service and application started — Uvicorn 0.58.0, one worker on 127.0.0.1:8000. Stopped before the final send.
- [x] Database tables and seed data — N/A
- [x] Headless Chrome sent POST /message/send/ with application/json and {"message":"Hi"}. The 201 returned message_id 1. A 501-letter draft received 422 message_too_long. GET /message/fetch-new/ still contained only Hi with next_after 1. Home returned 200 and /missing returned 404.
- [x] Chrome retained whitespace on rejection, preserved both spaces around 498 emoji on success and issued one POST per rapid double submission. A simulated 201 with an empty object and a real connection failure both preserved drafts and restored controls. No horizontal overflow at 360 pixels.
- [x] Screenshots captured — [accepted](007-accepted.png), [oversized](007-oversized.png), [server stopped](007-offline.png).
- [x] The initial page test failed on the missing form. pip check and compileall passed. pytest -q passed 42 tests in 1.27 seconds with the existing Starlette TestClient httpx deprecation warning. Browser checks ran separately via a temporary Node and Chrome DevTools harness.
- [x] Learner review — independently recognized that 422 does not trigger catch, a connection failure can leave the browser without a response, and retries without idempotency risk duplicates. The mentor clarified that 422 is an HTTP error confirming rejection here. A retry can duplicate a message if the server accepted the original send before the reply was lost.

## Completion reminder

Update [progress](../progress.md) for item 007 from 📋 to 🚧 at implementation start and ✅ after verification. Link evidence and record the learner review.
