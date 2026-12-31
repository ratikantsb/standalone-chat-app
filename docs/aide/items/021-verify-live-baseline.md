# 021 — Verify the live baseline before adding accounts

## Description

Preserve a reproducible shared-room baseline before Stage 3. Reconcile the [Stage 2 checklist](../progress.md#stage-2--live-exchange) against items 011–020.

## Acceptance criteria

- Map every checklist entry to evidence and separate implementation results from learning ratings.
- Pass compilation, pytest and both saved trace summaries at the recorded revision.
- Retest delayed heartbeats and the longest polling sample. Record gaps and a standalone replay path.

## Implementation steps

1. Record the revision and review earlier verification and learning notes.
2. Run the checks below and compare saved observations with the reports.
3. Document decisions and retest results. Update only 021 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use [Queue 002](../queue/queue-002.md), the [polling control](../../experiments/010-polling.md) and [live comparison](../../experiments/020-live.md). Expect matching counts and no missing rows. Use saved traces to detect drift in analysis. Fresh browser runs would measure a different workload environment. The learner diagnoses a delayed heartbeat and decomposes T4-1 before review.

## Testing prerequisites

### Required services and environment

Windows PowerShell, Git, Python 3.12.10 and loopback access for asyncio. From the repository root run `python -m venv .venv` and `.venv\Scripts\python.exe -m pip install -r requirements.txt` for a new environment. No external services, Docker, database, secret, custom variables or config files. Tests use FastAPI TestClient. Only the separate room replay needs Uvicorn 0.58.0, free TCP 8000 and two browser profiles.

### Manual validation checklist and expected outcomes

- [x] With Uvicorn stopped, run `.venv\Scripts\python.exe -m compileall -q main.py tests docs/experiments` and `.venv\Scripts\python.exe -m pytest -q`. Expect zero failures.
- [x] Run `.venv\Scripts\python.exe docs/experiments/010-summary.py` and repeat with argument `docs/experiments/020-live.jsonl`. Expect eight windows each, 20 remote rows each, no misses or duplicates and zero live polls.
- [x] Verify the largest delay from raw timestamps and compare scheduling observations. Record unanswered questions.
- [x] Check the application in process with pytest. Expect GET / 200, /missing 404 and healthy WebSocket exchange.

### Separate shared-room replay

From the repository root create a detached copy with `git worktree add --detach ../chat-live-021 fed69114166f1293b4d42e7f535e14f200523cab`. In that copy repeat the environment setup above. Start the only service with

```powershell
.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --ws-max-size 8192 --ws-per-message-deflate false --ws-ping-interval 2 --ws-ping-timeout 2 --log-level warning
```

Check http://127.0.0.1:8000/ for the polling page. Open http://127.0.0.1:8000/?mode=live in two profiles. Send one synthetic line each and verify two rows per profile without refresh. Stop with Ctrl+C before using the port for accounts. Follow [020 replay](../../experiments/020-live.md#replay) for a fresh timed run.

## Decisions & Trade-offs

Pin the replay to the commit that contains both traces and the summary script. A detached worktree keeps the old room available without exposing its routes in the future account application. Reuse the browser evidence and rerun the scheduling probe separately. This checks the stored data and current test behavior without claiming fresh browser measurements.

## Validation Results

1 January 2027 · Windows, Python 3.12.10, revision `fed69114166f1293b4d42e7f535e14f200523cab`. Only planning and evidence files changed locally.

- [x] TestClient started the app in process. Compilation passed and pytest reported 77 passed in 2.11 seconds with one existing Starlette httpx deprecation warning.
- [x] GET / returned 200, /missing returned 404 and /ws exchange tests passed. External services, database tables, seeds and new screenshots are inapplicable.
- [x] Both summaries validated eight windows and 20 remote observations each with zero missing or duplicate rows. The [polling trace](../../experiments/010-measured.jsonl) contained 120 polls including 60 idle polls. The [live trace](../../experiments/020-live.jsonl) contained zero polls. Maximum remote delays were 1726.7 ms and 17.4 ms respectively.

## Stage 2 reconciliation

| Checklist entry | Evidence and assessment |
|---|---|
| Baseline and live protocol | Verified. [011](011-verify-polling-baseline-for-live-exchange.md) preserved polling, [012](012-define-versioned-websocket-events.md) defined v1, [013](013-check-websocket-origins.md) checked Origin and [014](014-track-active-connections.md) tracked worker-local connections. |
| Queues and cleanup | Verified. [016](016-broadcast-through-bounded-queues.md) bounded each queue and [017](017-detect-and-clean-up-stale-sockets.md) observed cleanup after close and suppressed Pong. |
| Exchange and rejection | Verified. [015](015-validate-incoming-live-messages.md) covered malformed input, [018](018-exchange-live-text.md) exchanged literal text in two profiles and [019](019-measure-slow-reader-isolation.md) kept both healthy peers at 21/21. |
| Isolation and delivery guarantees | Measured. In 019, C went from 0 to 16 queued events then back to 0 when cleanup discarded the backlog. Registry size fell from 3 to 2 on eviction. [020](020-compare-scheduling-and-delivery-delay.md) measured DOM insertion separately. A completed write only establishes local transport acceptance. The room has no durable commit or replay. |
| Learning check | Partial. Item 017 simulated a missing Pong with a responsive transport. Item 020 distinguished blocking and yielding waits. Independent explanation remains under review. |

## Learning retest

1 January 2027 · Two learner prompts covered a heartbeat due during three seconds of computation and the slowest recorded poll. The following are verification notes for review.

- Running `.venv\Scripts\python.exe docs/experiments/020-scheduling.py` gave zero ticks in both 203 ms blocking waits. The two asynchronous waits measured 187 ms each with five and six ticks. All requested 200 ms. Timer resolution affects the observed intervals. A non-yielding loop delays heartbeat callbacks even as a separate task. A process pool suits sustained Python computation and a thread can isolate a blocking file read. This probe measured timer progress, not a network outage.
- In T4-1, 3728.0 − 2014.3 = 1713.7 ms elapsed before the GET. The request took 10.4 ms and DOM observation another 2.6 ms. Live mode removes that periodic wait while retaining Ping/Pong traffic.
- **Independent** on identifying the dominant delay in T4-1. The learner correctly chose waiting for the next poll (99.2% of the total).
- **Independent** on why splitting the same work into chunks does not inherently speed it up. **With hints** on heartbeat scheduling and executor selection. The learner suggested yielding or using a thread. Review clarified that yielding gives ready tasks a turn without guaranteeing heartbeat priority.
- **Independent** on idle traffic. The learner identified Pings even when no chat messages are sent. **With hints** on delivery guarantees. After reviewing acknowledgements, the learner correctly concluded that a successful write without recipient confirmation leaves delivery unknown.
- Earlier gaps include 012 event semantics, 013 Origin versus identity, 015 encoded envelope overhead, 018 rendering and 019 isolation.
