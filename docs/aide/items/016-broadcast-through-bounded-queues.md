# Item 016 — Broadcast through bounded per-connection queues

✅ Complete · [Queue 002](../queue/queue-002.md#item-016-broadcast-through-bounded-per-connection-queues)

## Description

Deliver accepted sends to every connected peer including the sender. Isolate stalled writers on one loopback worker.

## Dependencies

[Registry](014-track-active-connections.md), [validation](015-validate-incoming-live-messages.md) and [ordering contract](../../architecture/websocket-events.md#ordering).

## Acceptance criteria

- [x] One finite FIFO and one writer per peer. Return errors privately and echo each accepted send once in shared sequence order.
- [x] Race two senders and compare both complete streams. Preserve the order of repeated intentional sends.
- [x] Block a third writer, fill its queue, evict only that peer with 1013 and demonstrate continued delivery and cleanup.
- [x] Explain capacity, memory trade-offs and overflow. Preserve HTTP and validation behavior.

## Implementation steps

1. Recall the worker registry. Predict the orders seen by A and B and choose a policy for C when it stalls.
2. Compare serial writes, unbounded buffering and bounded queues. Keep acceptance and enqueueing together and handle shutdown on all exit paths.
3. Test the forced failure in process and race fresh sends on Windows. Record counts and limitations.

## Testing strategy

Use a controlled stalled send to avoid dependence on TCP buffer sizes. Use real loopback sockets for concurrent sends. Defer heartbeats to 017 and slow-reader measurements to 019.

## Testing prerequisites

### Required services

One Uvicorn 0.58.0 worker with websockets 16.0. No Docker, database, broker or external API.

### Environment configuration

Windows PowerShell, Python 3.12, free loopback port 8000. No secrets, variables or configuration files required. Create a missing environment with `python -m venv .venv`. Set `$python = '.\.venv\Scripts\python.exe'` and run `& $python -m pip install -r requirements.txt`.

### Manual validation checklist

- [x] Run `& $python -m pip check` and `& $python -m compileall -q main.py room.py tests docs/experiments/016-broadcast.py`.
- [x] With Uvicorn stopped run `& $python -m pytest -q`. Verify overflow and registry assertions.
- [x] Start the app using the [single worker command](../../architecture/websocket-events.md#limits-and-validation-order).
- [x] In a second shell run `.\.venv\Scripts\python.exe docs/experiments/015-validation.py` and repeat with 016-broadcast.py. Compare sequences and counts.
- [x] Check `curl.exe -i http://127.0.0.1:8000/` and /missing. Stop with Ctrl+C.

### Expected outcomes

200 HTML, 404 for /missing, identical chat streams, private validation errors and no missing or duplicate events for healthy peers.

## Project-specific adaptations

Compare received JSON directly. No browser rendering or persistence claims.

## Decisions & Trade-offs

- Item 015 counts valid sends. Use that worker-local count as the sequence. Learner exercise offered before implementation on simultaneous order and C's overflow policy.
- Serial writes let C delay A and B. Unbounded queues can retain unlimited data. Start with 16 waiting events per peer plus one in flight, enough for eight paired sends in this small lab. At the 8192-byte ceiling that is up to 128 KiB queued wire payload per peer, excluding object and transport overhead. Revisit with item 019 measurements.
- Disconnect on overflow with 1013 so a gap is visible. A larger queue delays eviction and increases memory and lag. No replay is available.

## Validation Results

- [x] Service and application started
- [x] Database tables and seed data — N/A
- [x] API and failure checks
- [x] Screenshots — N/A

31 December 2026, Windows Python 3.12.10, base f0dfd58 plus item 016. Dependency and compilation checks passed. Four initial TestClient shutdowns raised CancelledError while awaiting child cleanup. Shielding the join from parent scope cancellation resolved this. Two subsequent runs passed all 74 tests in 1.75 and 1.48 seconds with one existing Starlette httpx warning.

- In process, C stalled on its first write and held 16 queued copies after send 17. Send 18 evicted C with 1013. Both healthy clients received all 18 identical texts with consecutive sequence numbers and then B's follow-up. The writer was cancelled and the registry emptied on exit.
- Two live single-worker runs returned 200 and 404. Updated the item 015 probe to consume two valid echoes and peer copies before checking silence on rejection. Both runs passed validation and close checks. Workers stopped.
- [Concurrent probe](../../experiments/016-broadcast.py) ran 20 paired races per run. Both peers received identical streams of 40 consecutive events each time. B won all first-run races. Alternating submission order in run two produced 10 A-first and 10 B-first pairs. This demonstrates agreement, with no fairness or latency guarantee.
- Learning review, 31 December 2026. With hints on ordering and overflow. The learner predicted click-time order and considered waiting or dropping. Reviewed how network delay can reverse click order, why waiting blocks healthy peers and why silent drops hide gaps. Independent on ordering retest. The learner correctly predicted B first on both peers when the server accepts B first despite A clicking first. Passed the overflow retest after review. The learner explained that disconnecting C protects healthy peers and makes the interruption visible. The stall was injected in process. Live slow-reader measurements remain item 019.

## Completion reminder

Update only item 016 in [progress](../progress.md#stage-2--live-exchange) from 📋 to 🚧 to ✅ and link evidence.
