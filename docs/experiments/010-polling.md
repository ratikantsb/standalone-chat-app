# Polling traffic and remote display delay

29 December 2026 · [Item 010](../aide/items/010-measure-polling-traffic-and-delivery-delay.md) · [Request diagrams](../architecture/send-and-poll.md#request-paths) · [Progress](../aide/progress.md#stage-1--polling-between-two-browsers)

## Setup and replay

Application revision `d12ec511b4a4679cbd2fdffa646381283565561e`. Windows 10.0.26300, Python 3.12.10, FastAPI 0.169.0, Uvicorn 0.58.0, Node 26.13.1, Chrome 159. One fresh worker on 127.0.0.1:8000. Two separate temporary profiles in side-by-side 540 × 660 windows. No external load. The two pages used the real form and scheduler.

Follow the [setup checklist](../aide/items/010-measure-polling-traffic-and-delivery-delay.md#manual-validation-checklist). The measured run used a temporary Python launcher with one Uvicorn server thread and warning-level logs. For matching verbosity, add `--log-level warning` to the launch command and set the uvicorn.chat logger to WARNING in the launcher. Use the default logging setup for routine application work.

Run these commands from the root in a second PowerShell window. Chrome must be installed under Program Files. The [runner](010-polling.cjs) temporarily keeps its own windows on top. It closes Chrome at the end and leaves disposable profile directories under the system temporary directory.

```powershell
node docs/experiments/010-polling.cjs | Set-Content -Encoding UTF8 010-local.jsonl
.\.venv\Scripts\python.exe docs/experiments/010-summary.py 010-local.jsonl
```

Run `.\.venv\Scripts\python.exe docs/experiments/010-summary.py` without an argument to verify the [recorded observations](010-measured.jsonl) using the [summary checks](010-summary.py).

## Measurement design

Prediction before testing — doubling the interval should roughly halve idle requests and increase typical delay. Each setting used a 10 s idle window followed by a 10 s messaging window. Order was 1, 2, 2, 1 seconds. Each window reselected its interval about 300 ms before time zero. The scheduler waits after each response, so this phase affects which sends wait longest.

The target offsets were 350, 2010, 3300, 5250 and 7300 ms, alternating A→B, B→A, A→B, B→A, A→B. Each short synthetic message carried a unique trial and index. Submission was programmatic. A capturing form listener and a MutationObserver on the other page recorded timestamps using performance.timeOrigin + performance.now() on one host. Reported milliseconds are relative to the same scheduled epoch per window, rounded to tenths. The endpoint is DOM insertion observed before paint. No acknowledgements were used as delivery timestamps.

Each raw polls array holds A then B. Each entry records start, response end and HTTP status from Resource Timing. Count starts in [0, 10000) ms, excluding initial snapshots. Read the buffer 250 ms later. Missing rows are counted separately. Reject hidden pages, non-200 polls, or submission drift of 100 ms or more.

## Failed starts

Seven startup attempts produced no accepted windows. The initial combined readiness check failed. Separate checks showed both pages hidden with ordinary positioning, then one hidden after bringing the windows on top. Waiting and attempting a page move did not solve this. Minimizing and restoring each new window before the readiness check produced two visible pages. The runner checks document visibility throughout each accepted run. No visibility override was used.

## Results

All eight windows passed visibility and schedule checks. Maximum observed send drift was 20.1 ms. All 120 measured polls returned 200. The final snapshot contained 20 accepted messages. Remote observations had zero missing or duplicate rows.

| Window | Interval | Workload | GETs A / B | Remote delays in submission order (ms) |
| --- | --- | --- | --- | --- |
| 1 | 1 s | Idle | 10 / 10 | — |
| 2 | 1 s | Five sends | 10 / 10 | 370.5, 747.4, 466.9, 542.5, 547.3 |
| 3 | 2 s | Idle | 5 / 5 | — |
| 4 | 2 s | Five sends | 5 / 5 | 1370.2, 1726.7, 427.5, 500.6, 455.6 |
| 5 | 2 s | Idle | 5 / 5 | — |
| 6 | 2 s | Five sends | 5 / 5 | 1366.7, 1722.2, 426.0, 516.4, 488.3 |
| 7 | 1 s | Idle | 10 / 10 | — |
| 8 | 1 s | Five sends | 10 / 10 | 371.7, 751.0, 464.4, 547.1, 529.7 |

| Interval | Idle GETs across two readers in 20 s | Remote samples | Mean ms | Median ms | Max ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 s | 40 | 10 | 533.9 | 536.1 | 751.0 |
| 2 s | 20 | 10 | 900.0 | 508.5 | 1726.7 |

### Why the median moved in the unexpected direction

At two seconds, the last three sends in each window landed relatively close to a poll. Six of ten delays were below 520 ms, enough to pull the median below the one-second result. The other four waited over 1.3 s. The fixed schedule sampled similar phases twice. It cannot establish that two-second polling generally improves median latency.

For T4-1, A finished a GET at 1719.6 ms. B submitted at 2014.3 ms. A started its next GET at 3728.0 ms and finished at 3738.4 ms. A observed the row at 3741.0 ms. Of the 1726.7 ms total, 1713.7 ms elapsed before the next GET. The GET itself took 10.4 ms. This separates the waiting period from the request duration without assuming an exact server commit time.

### Decision and limits

Keep the two-second default for this teaching baseline and retain the faster option. The shorter interval reduced the observed maximum at twice the idle traffic. No production setting follows from ten samples per interval. Both profiles shared a host, a nearly synchronized polling phase, a low-latency loopback path and a small room. There was no user typing, physical display measurement or network jitter study. This does not test the separate 100-send responsiveness budget.

**Predictions for the next comparison.** Long polling could hold B’s read open until an append or timeout, reducing idle GETs and the wait for the next read while occupying pending requests. Push could notify B over an established connection, eliminating periodic message GETs while requiring connection management, reconnect and replay. Neither alternative was measured.
