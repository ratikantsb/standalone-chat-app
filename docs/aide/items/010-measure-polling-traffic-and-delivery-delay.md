# Item 010 — Measure polling traffic and delivery delay

✅ Complete · [Queue 001](../queue/queue-001.md#item-010-measure-polling-traffic-and-delivery-delay) · [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers)

## Description

Quantify how polling frequency affects idle traffic and time from submitting a message to its appearance in the other page’s DOM. Explain the two HTTP paths and compare alternatives without changing the application protocol.

## Dependencies

Use the [send and poll contract](../../architecture/send-and-poll.md), [two-reader UI](008-display-polled-messages-safely.md) and [restart procedure](009-verify-restart-behavior-and-diagnostics.md). Review the [experiment guidelines](../vision.md#18-testing-and-experimentation-strategy). Keep a single loopback worker and synthetic data.

## Acceptance criteria

- [x] Repeat idle and messaging trials twice at each of 1 s and 2 s. Keep both profiles visible, the same window length and fixed send offsets. Exclude startup snapshots.
- [x] Count idle poll starts by reader. Pair each submission with the first matching remote DOM insertion on a common clock. Record missing and duplicate rows separately.
- [x] Record revision, environment, workload, raw observations, summaries, failures, limitations and an evidence-based delay explanation. Label predictions separately.
- [x] Update both request paths in Mermaid and link dated tests, artifacts and learning ratings in progress.
- [x] The learner traces both paths, diagnoses one delay and predicts the impact of long polling and push.

## Implementation steps

1. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Ask the learner to predict the effect of doubling the interval and offer a delay analysis or diagram exercise.
2. Compare manual stopwatch timing with browser instrumentation. Prefer common-origin timestamps across pages. Validate the cursor, visibility and schedule before accepting samples.
3. Run equal windows, switch order on the repeat, save observations under docs/experiments and document invalid trials. Stop on paging, stalled automation or visibility loss.
4. Compare counts, latency distribution and missing data. Update diagrams, record trade-offs and review the learner’s explanation.

## Testing strategy

Run the existing suite. Observe actual GETs and unique synthetic form submissions in two visible profiles. Verify counts against timestamps, check a sample delay by subtraction, reject hidden runs and flag send failures. Use a fresh worker for each full experiment. Avoid claiming the separate 100-send responsiveness target from this small comparison.

## Testing prerequisites

### Required services

FastAPI 0.169.0 and Uvicorn 0.58.0 on 127.0.0.1 TCP 8000 with one worker. No Docker, database or external service.

### Environment configuration

Windows PowerShell at the project root, Python 3.12, Chrome, Node.js 26, curl.exe, a free port 8000 and room for two visible windows. No secrets, environment variables or new configuration files. Create the environment if absent.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Manual validation checklist

- [x] Build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] With Uvicorn stopped run `.\.venv\Scripts\python.exe -m pytest -q`.
- [x] Services started — no separate service commands required.
- [x] Start with `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`.
- [x] Verify `curl.exe -i http://127.0.0.1:8000/` returns 200 HTML and /missing returns 404.
- [x] Run `node docs/experiments/010-polling.cjs` in another terminal. Keep both windows visible and undisturbed. Record output and any failures.
- [x] Check `curl.exe -i http://127.0.0.1:8000/message/fetch-new/` against successful sends. Stop Uvicorn with Ctrl+C.

## Expected outcomes

Eight accepted windows, four idle and four messaging. Each successful send has an ID and either a measured remote delay or a missing flag. Prediction before trials — doubling the interval roughly halves idle requests and increases typical wait. A send just after a read can wait nearly a full interval plus processing time.

## Project-specific adaptations

Use compilation for the build, snapshots for data checks and DOM observation for timing. Keep instrumentation external to the served page. Use the learner’s interpretation of a measured delay as the debugging exercise.

## Decisions & Trade-offs

- Use two visible disposable Chrome profiles and browser timestamps. A manual stopwatch would add reaction time and mix UI observation with network delay. A DOM observer cannot establish physical paint time.
- Repeat 10-second idle and messaging windows in reversed interval order. Fixed offsets make runs comparable but can favor particular phases. Keep the default unchanged pending broader evidence.
- Retain the visibility gate. Seven starts failed before any samples were accepted. Restoring the windows after positioning resolved the issue. See the [experiment record](../../experiments/010-polling.md).

## Validation Results

29 December 2026 · Application revision d12ec51

- [x] Service and application — Uvicorn 0.58.0, one worker on 127.0.0.1:8000. GET / returned 200 and /missing returned 404. The temporary launcher stopped the server after the run.
- [x] Database tables and seed data — N/A
- [x] API endpoints — 120 measured GETs returned 200. The final snapshot contained 20 records through ID 20. All 20 matched remote rows exactly once.
- [x] Screenshots — N/A. The [raw data](../../experiments/010-measured.jsonl) records profile geometry and visibility for each window.
- [x] pip check and compileall passed. pytest -q passed all 44 tests in 1.18 s with the existing Starlette TestClient httpx deprecation warning. The [summary checks](../../experiments/010-summary.py) validated all eight windows. See the [report](../../experiments/010-polling.md#results) and [both diagrams](../../architecture/send-and-poll.md#request-paths).
- [x] Independent — estimated 500 GETs per second for 1,000 readers polling every two seconds and explained server-initiated delivery over a persistent two-way connection.
- [x] With hints — predicted fewer requests with long polling. Reviewed how a pending GET waits for a message or timeout and why the server must manage open connections.
- [x] Independent on retest after guidance — initially attributed T4-1 to database load. After reviewing the measured timeline, the learner correctly traced a new hypothetical example from submission at 100 ms to display at 2010 ms. Of 1910 ms total, 5 ms went to storage, 1895 ms to waiting for the next poll and 10 ms to fetching and displaying. The learner predicted that WebSocket push could bypass the polling wait. Actual push latency remains unmeasured.

## Completion reminder

Update [progress](../progress.md) for item 010 from 📋 to 🚧 when implementation starts and ✅ after verification. Link results and learning ratings.
