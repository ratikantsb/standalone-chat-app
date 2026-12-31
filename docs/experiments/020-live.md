# Live traffic, display delay and scheduling

1 January 2027 IST · [Item 020](../aide/items/020-compare-scheduling-and-delivery-delay.md) · [Event paths](../architecture/websocket-events.md#two-fresh-traces) · [Stage 2](../aide/progress.md#stage-2--live-exchange)

## Delivery results

The [recorded polling comparison](010-polling.md) predicted push would eliminate periodic GETs and the wait for the next poll. The [live trace](020-live.jsonl) supports that prediction on loopback. Each row combines two idle windows (20 seconds across the same pair) and ten remote samples from two active windows.

| Transport and matched windows | Idle GETs, A + B | Mean ms | Median ms | Max ms |
|---|---:|---:|---:|---:|
| Poll 1 s, 1–2 and 7–8 | 40 | 533.85 | 536.10 | 751.0 |
| Live, same windows | 0 | 5.01 | 3.25 | 17.4 |
| Poll 2 s, 3–6 | 20 | 900.02 | 508.50 | 1726.7 |
| Live, same windows | 0 | 3.44 | 3.65 | 4.7 |

The live trace retains the baseline interval in `ms` only to identify matched windows. Both profiles stayed visible and connected. Each displayed 20 rows. All 20 remote submissions matched exactly one insertion with the expected sequence. Resource Timing recorded no /message/ requests even during sends. Two upgrades and periodic Ping/Pong control frames still cost traffic. We did not count frame bytes.

The [runner](010-polling.cjs) alternates idle and active 10-second windows. A starts each active window and senders alternate at 350, 2010, 3300, 5250 and 7300 ms. Both trials use a capturing form listener and remote MutationObserver with performance.timeOrigin + performance.now(). The difference measures submission to DOM insertion before paint. Reject hidden profiles and drift of 100 ms or more. The live server queues copies immediately after validation. The browser can insert text when its message handler runs without waiting for the next scheduled GET. A successful write alone proves neither remote rendering nor durability.

## Scheduling probe

The [standalone probe](020-scheduling.py) arms a second task's 20 ms timer before each 200 ms wait. It records ten ticks per run and counts only those before the waiting task resumes.

| Wait in run order | Elapsed ms | First tick ms | Ticks during wait |
|---|---:|---:|---:|
| time.sleep | 203 | 203 | 0 |
| asyncio.sleep | 203 | 31 | 6 |
| asyncio.sleep | 203 | 15 | 7 |
| time.sleep | 203 | 203 | 0 |

The wait durations were equal. The blocking call held the event-loop thread throughout. Awaiting the timer suspended just the waiting task, letting the loop dispatch other work. Windows timer resolution and scheduling affect the measured ticks. A 20 ms timer is an approximate target.

Use async tasks for cooperating socket operations. A blocking file library can run via asyncio.to_thread with bounded concurrency. A long Python loop without suspension can delay all writers and heartbeat handling even inside a task. On ordinary CPython 3.12 the GIL limits parallel execution of Python code in threads. A process pool can parallelize sustained CPU work at the cost of startup, copying and coordination. Keep room ownership in the worker and return computation results to it.

## Failed trials and limits

The first Chrome Target.getTargets call timed out before any windows were recorded. The unchanged retry passed all eight. See also [polling startup failures](010-polling.md#failed-starts). The polling data came from revision d12ec51 on a different day. Live used bc9dffc with the new runner option, Windows 10.0.26300, Python 3.12.10, Chrome 159 and Node 26.13.1. Fixed offsets, separate runs, one host, small synthetic messages and short samples limit generalization. These results establish no WAN latency, capacity or paint-time guarantee.

## Replay

Start a fresh worker using the [checklist](../aide/items/020-compare-scheduling-and-delivery-delay.md#manual-validation-checklist). Keep the two temporary Chrome windows visible. The runner holds them on top and closes them on exit. Disposable profile directories remain in the system temp folder. From the root in a second PowerShell window run

```powershell
node docs/experiments/010-polling.cjs --live | Set-Content -Encoding UTF8 020-local.jsonl
.venv/Scripts/python.exe docs/experiments/010-summary.py 020-local.jsonl
```

Stop Uvicorn with Ctrl+C. Recheck both stored datasets and run the independent probe with

```powershell
.venv/Scripts/python.exe docs/experiments/010-summary.py
.venv/Scripts/python.exe docs/experiments/010-summary.py docs/experiments/020-live.jsonl
.venv/Scripts/python.exe docs/experiments/020-scheduling.py
```

For a fresh polling control follow [010 replay](010-polling.md#setup-and-replay) without the live flag.
