# 020 — Compare scheduling and delivery delay

## Description

Repeat [010](../../experiments/010-polling.md) over live sockets. Isolate the effect of blocking the event loop in a separate local experiment.

## Acceptance criteria

- Compare idle message GETs and remote DOM delays across matched schedules. Account for control traffic and lost or duplicated rows.
- Measure another task's progress during equal blocking and asynchronous waits. Explain task, thread and process choices.
- Publish raw observations, failures, limits, diagrams and replay steps. Link learning ratings from the item 020 row.

## Implementation steps

1. Extend the browser runner and check observations against the original schedule.
2. Run the scheduling probe away from the app and document both results.
3. Update only item 020 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use 010 for the polling control, 017 for heartbeat settings and 018–019 for live delivery. Adapt validation to a two-profile measurement and a local Python probe. Keep timing thresholds out of pytest.

## Testing prerequisites

### Required services and environment

Windows, Python 3.12, Node 26, Chrome under Program Files and an unobstructed desktop for two 540 × 660 windows. Run `python -m venv .venv` and `.venv\Scripts\python.exe -m pip install -r requirements.txt`. Only one local Uvicorn 0.58.0 worker needs TCP 8000. No Docker, external services, secrets, custom variables or config files.

### Manual validation checklist and expected outcomes

- [x] Compile with `.venv\Scripts\python.exe -m compileall -q main.py tests docs/experiments` and run `.venv\Scripts\python.exe -m pytest -q` with the server stopped.
- [x] Start the app with `.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --ws-max-size 8192 --ws-per-message-deflate false --ws-ping-interval 2 --ws-ping-timeout 2 --log-level warning`.
- [x] Run `node docs/experiments/010-polling.cjs --live` in a second shell. Expect GET / 200, /missing 404, eight visible windows, zero polls and 20 single remote insertions. Stop the worker.
- [x] Run `.venv\Scripts\python.exe docs/experiments/020-scheduling.py`. Expect progress during asynchronous sleep and a delayed second task during blocking sleep.

## Decisions & Trade-offs

Reuse the original runner, clock and validation with an explicit live flag. Recheck the saved polling control to preserve its measured phases. Separate dates and revisions limit causal claims. The scheduling probe runs outside Uvicorn so a deliberate block cannot affect browser measurements. Keep polling as the teaching baseline and use live mode for connected delivery without periodic reads.

## Validation Results

- [x] Fresh worker started and stopped. GET / returned 200, /missing returned 404 and both /ws sessions remained open.
- [x] Compilation, Node syntax check, both trace summaries and 77 pytest tests passed. Starlette issued the existing httpx deprecation warning.
- [x] [Delivery and scheduling results](../../experiments/020-live.md) include the failed Chrome startup, retry, matched windows and replay. No database, seed data or UI screenshots apply.

## Learning ratings

1 January 2027 · The baseline predicted fewer idle reads and less waiting. The open question was whether a second task could progress during an equally long wait. The learner review took place after instrumentation began.

- **Independent** on distinguishing blocking sleep from a yielding sleep. The learner identified that time.sleep blocks the worker and asyncio.sleep permits progress.
- **With hints** on choosing an executor. After guidance the learner suggested a process pool for the calculation and asked why another task could still delay heartbeats. Review covered cooperative scheduling and using a thread for blocking file reads. Retest the explanation independently.
- **Pending** on independently explaining the delivery evidence. Use the largest polling delay to separate scheduling time from request time, then explain what an open socket still costs while idle.
