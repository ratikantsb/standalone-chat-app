# 019 — Measure slow-reader isolation

## Description

Repeat a bounded three-peer exchange with C reading normally and with C's writer deliberately blocked. Compare delivery to A and B across both trials.

## Acceptance criteria

- Measure registry size, individual queue depths and cumulative receipts before the stall, at capacity, after overflow and after another exchange.
- Verify only C is evicted on overflow with close 1013. A and B must each receive every ordered event and continue in both directions.
- Check captured diagnostics for synthetic payload and credential markers. Explain the evidence and its limits.

## Implementation steps

1. Extend the broadcast test with matched trials and numeric observations.
2. Assert delivery, cleanup and log hygiene. Record the measurements below.
3. Update only item 019 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Use items 014–017 for the registry, protocol, queues and cleanup. Adapt the service checklist to FastAPI TestClient so the test can intercept one writer and inspect the registry without a debug endpoint.

## Testing prerequisites

### Required services and environment

No external services, Docker images, listening ports, environment variables, secrets or configuration files. Stop Uvicorn. Use Windows Python 3.12 with loopback access for asyncio. From the repository root run `python -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

### Manual validation checklist and expected outcomes

- [x] Build with `.venv\Scripts\python.exe -m compileall -q main.py tests`.
- [x] Start the app in process with `.venv\Scripts\python.exe -m pytest -q -s tests/test_broadcast.py`. No separate service startup is needed.
- [x] Check GET / returns 200 and three /ws clients connect in each trial.
- [x] Compare printed samples. Only stalled C reaches 16 queued events and leaves the registry. A and B receive equal totals in both trials. Check final cleanup and marker assertions.
- [x] Run `.venv\Scripts\python.exe -m pytest -q` for regressions.

## Decisions & Trade-offs

The [broadcast test](../../../tests/test_broadcast.py) alternates senders and waits for each healthy receipt before sending again. Both trials use the same 21 payloads. After a shared warmup, the stalled trial suspends only C's send_json. This makes backpressure reproducible without relying on TCP buffer sizes. The probe measures application isolation under paced input. It cannot establish network throughput or browser render speed.

## Validation Results

- [x] TestClient started the application. External services, tables, seeds and screenshots are inapplicable.
- [x] GET / returned 200 and /ws accepted three clients per trial.
- [x] Compilation succeeded. Both focused trials and all 77 suite tests passed on 31 December 2026. Starlette warned about the existing httpx TestClient dependency.

Triples below follow A, B, C order. Receipts count validated chat events. Depths count waiting events at each sample.

| Send | Control depths | Control peers | Control receipts | Stalled depths | Stalled peers | Stalled receipts |
|---|---|---|---|---|---|---|
| 1 · warmup | 0/0/0 | 3 | 1/1/1 | 0/0/0 | 3 | 1/1/1 |
| 2 · first write after warmup | 0/0/0 | 3 | 2/2/2 | 0/0/0 | 3 | 2/2/1 |
| 18 · capacity | 0/0/0 | 3 | 18/18/18 | 0/0/16 | 3 | 18/18/1 |
| 19 · overflow | 0/0/0 | 3 | 19/19/19 | 0/0/0 | 2 | 19/19/1 |
| 21 · continued exchange | 0/0/0 | 3 | 21/21/21 | 0/0/0 | 2 | 21/21/1 |

C's writer took send 2 out of the queue before blocking. Sends 3–18 filled only C's queue. Send 19 still reached A and B while C closed with 1013. The overflow flag and cancelled writer distinguish eviction from the write deadline. C's final zero depth reflects discarded backlog. B then sent to A and A replied, both retaining the control sequence and receipt counts. Both registries ended empty after client teardown.

The in-process INFO capture contained uvicorn.chat request diagnostics and no synthetic message, Authorization or cookie markers in either run. This check covers the captured application logs only.
