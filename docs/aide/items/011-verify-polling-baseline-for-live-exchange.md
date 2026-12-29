# Item 011 — Verify the polling baseline for live exchange

✅ Complete · [Queue 002](../queue/queue-002.md#item-011-verify-the-polling-baseline-for-live-exchange) · [Stage 2 prerequisite](../roadmap.md#stage-2--live-exchange)

## Description

Can we reproduce Stage 1 and explain which costs push could remove? The ten completed items have dated evidence but the stage summary is still open. Preserve the HTTP implementation and timing data. Leave WebSockets and new benchmarks to later items.

## Dependencies

Use [items 001–010 and their evidence](../progress.md#stage-1--polling-between-two-browsers), the [HTTP contract](../../architecture/send-and-poll.md) and the [timing report](../../experiments/010-polling.md).

## Acceptance criteria

- [x] Map every Stage 1 check to dated evidence and reconcile the stage totals.
- [x] Record the revision, environment, build, pytest and two-profile results. Show a rejected send leaves both readers and the room unchanged.
- [x] Recheck the stored measurements and retest gaps. Record the learner's explanation of idle traffic and delivery wait before advancing.

## Implementation steps

1. Review prior request traces and predict the next cursor after two accepted sends and one rejection. Ask the learner to compare three transports after an idle minute.
2. Audit the five Stage 1 checks. Distinguish evidence already available from missing checks.
3. Run the checklist below. Investigate mismatches and record failed attempts alongside retests.
4. Review the learner's answer, rate each gap and update progress with links. Leave unresolved criteria open.

## Testing strategy

Use pytest for route and room guarantees, two isolated browser profiles for display and draft behavior, and an independent HTTP snapshot for stored state. Validate the original timing samples separately from this functional replay.

## Testing prerequisites

### Required services

No external services or Docker. Run FastAPI 0.169.0 under Uvicorn 0.58.0 on loopback port 8000 using the command below.

### Environment configuration

Use Windows PowerShell from the repository root, Git, Python 3.12, curl.exe and Chrome. Reserve port 8000. No environment variables, secrets or extra configuration files are needed. If the virtual environment is absent, run `python -m venv .venv` followed by `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

## Manual validation checklist

- [x] Record `git rev-parse HEAD` and `git status --short`. Run `.\.venv\Scripts\python.exe -m pip check`.
- [x] Build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] With Uvicorn stopped run `.\.venv\Scripts\python.exe -m pytest -q` and `.\.venv\Scripts\python.exe docs/experiments/010-summary.py`.
- [x] Start the only service and application with `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`.
- [x] Check `curl.exe -i http://127.0.0.1:8000/` for 200 HTML and `curl.exe -i http://127.0.0.1:8000/missing` for 404.
- [x] Open the root URL in two fresh profiles. Send `A011` from A and `B011` from B. Inspect both lists after polling. Submit 501 copies of x from A and check the draft and error.
- [x] Inspect `curl.exe -i http://127.0.0.1:8000/message/fetch-new/` and repeat with `?after=2`. Stop with Ctrl+C.

## Expected outcomes

Both sends return 201 with IDs 1 and 2. Each profile shows both strings once in order. The oversized POST returns 422 with `message_too_long` and preserves the draft. Both reads return 200 with `next_after` 2. Only the full snapshot contains the two records.

## Project-specific adaptations

Replace database checks with room snapshots. Use synthetic text, a single worker and the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Record learning separately from test results.

## Decisions & Trade-offs

Keep the HTTP baseline unchanged. The application, tests and dependency pins match the measured revision d12ec51. Revalidating the saved samples preserves the original workload and avoids treating a functional replay as a new latency trial. The predicted cursor is 2 because rejection allocates no ID.

## Stage 1 evidence review

| Check | Evidence and disposition |
| --- | --- |
| Windows setup | [002](002-establish-windows-application-baseline.md) reproduced two environments on 27 December. |
| Bounded API and rendering | [Contract](../../architecture/send-and-poll.md) and items 003–008 cover limits, eviction, cursors, rejection and literal display on 29 December. Replayed below. |
| Exchange and restart | [009](009-verify-restart-behavior-and-diagnostics.md#validation-results) verified an empty room after restart on 29 December. Exchange and rejection retested below. |
| Traffic and delay | [010](010-measure-polling-traffic-and-delivery-delay.md#validation-results) compares equal windows and includes the guided long-poll prediction. |
| Learning | [001](001-trace-local-http-exchange.md) established request ownership. Item 010 independently traced both requests and isolated 1895 ms of polling wait in a hypothetical retest. Independent long-poll comparison remains open. |

## Validation Results

30 December 2026 · Windows, Python 3.12.10, Node 26.13.1 · `4d8614f89ca8852eee704f3cd474ddc757b4263a` · Only queue, item and progress documentation differed.

- [x] pip check and compilation passed. The sandbox pytest run stalled and was stopped. Outside the sandbox, pytest with `-o faulthandler_timeout=8` passed 44 tests in 1.91 s with the existing Starlette httpx deprecation warning.
- [x] Revalidated eight stored 10-second windows. Two readers made 20 idle GETs per window at 1 s and 10 at 2 s. Median remote delays were 536.1 and 508.5 ms respectively. All 20 sends appeared once. Push could avoid periodic empty GETs and waiting for the next poll. Its actual latency remains unmeasured.
- [x] One Uvicorn worker served 200 HTML and 404 for the missing path. A temporary Node launcher adapted the [Chrome runner](../../experiments/010-polling.cjs) for two headless profiles. The first attempt lost the response recorder on B. Waiting 2.5 seconds before installing both recorders on a fresh run resolved it. Both browsers and the server stopped afterward.
- [x] Both POSTs returned 201 with IDs 1 and 2. Both lists showed A011 then B011 exactly once before and after the 422 rejection. A retained 501 characters and showed "Use 500 characters or fewer." Both GETs returned 200 with cursor 2, two snapshot records and zero follow-up records.
- [x] Database tables, seed data and screenshots · N/A.
- [x] 30 December 2026 · Independent on WebSocket push and the short-poll snapshot. The learner identified the held HTTP request and proposed five server-side checks. With hints on long polling, reviewed waiting for a new message or timeout and issuing a fresh GET after each response.
- [x] 30 December 2026 · Independent on request counts (3, 1, 0 after upgrade), pending requests and the persistent WebSocket. Short polling may reuse an idle TCP connection. The learner correctly predicted short-poll delivery at second 30 and WebSocket delivery at second 21.
- [x] Long-poll timing with hints. The learner predicted second 30. The pending GET returns at second 21 when the message arrives. Independent on retest, 30 December 2026. The learner correctly explained that the first request times out at second 30 with no messages and the next returns the new message at second 45.

## Completion reminder

Update [progress](../progress.md) for Item 011 from 📋 to 🚧 at execution and ✅ after verification.
