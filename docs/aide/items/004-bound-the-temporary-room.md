# Item 004 — Bound the temporary room

✅ Complete · [Queue 001](../queue/queue-001.md#item-004-bound-the-temporary-room) · [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers)

## Description

Build one in-memory room for a single Windows application process. Give each append a sequence number and keep the newest 100 messages. A reader needs a consistent view of the retained messages to determine whether it has fallen behind. Readers never remove messages.

## Dependencies

Use the [Windows baseline](002-establish-windows-application-baseline.md) and the [send and poll contract](../../architecture/send-and-poll.md) from item 003. The three-entry trace illustrates eviction. Use 100 entries for the actual room. Item 005 owns send validation and HTTP integration. Item 006 owns cursor handling and poll responses. Leave the browser, persistence and multi-worker support out of scope.

## Acceptance criteria

- [x] A fresh room is empty. The first append returns integer ID 1. A new instance starts independently.
- [x] Each append stores the supplied `message` unchanged with its `message_id`. Identical strings receive distinct consecutive IDs.
- [x] Concurrent callers receive unique consecutive IDs in append order. Each returned ID identifies that caller's text.
- [x] At 100 appends all entries remain. Append 101 evicts only ID 1. Subsequent appends continue the sequence and evict the oldest entry first.
- [x] A snapshot returns retained entries in ascending ID order. Repeated reads leave state intact and later writes cannot change an earlier snapshot.
- [x] The learner explains which reader misses data at the first eviction and why retaining 100 messages guarantees no fixed duration.

## Implementation steps

1. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Check prior knowledge of shared state. Predict what happens if two writers read the same next ID. Compare an unbounded list, manual trimming and a bounded deque. Agree on the learner's exercise before coding.
2. Write the empty-room and capacity tests in `tests/test_room.py`. Have the learner predict the first and last retained IDs before running them.
3. Add a room class in `room.py` with a per-instance counter and ordered storage. Consider `collections.deque(maxlen=100)` and immutable records. Keep the counter independent of retained length.
4. Protect ID allocation, insertion and eviction together with one lock. Copy the retained records under the same lock for snapshots. Expose the assigned ID to the caller. Leave application wiring to item 005.
5. Exercise concurrent writers, review the learner's attempt and compare observations with predictions. Record the chosen design and trade-offs below.

## Testing strategy

Use a fresh room per pytest case and synthetic text. Assert exact sequences and text associations.

| Case | Expected outcome |
| --- | --- |
| Empty and repeated text | Initial snapshot is empty. Two appends of `" Hi "` preserve spaces and return 1 and 2. |
| Capacity | Append M1 through M100. Save a snapshot with IDs 1–100. Append M101 and read twice. Both reads contain exactly M2–M101. The saved snapshot still contains M1–M100. |
| Continued eviction | Append M102. Count remains 100 and IDs are 3–102. |
| Simultaneous appends | Start eight threads with distinct text at a shared barrier. Collect every result with timeouts and propagate worker errors. Sorted returned IDs and snapshot IDs both equal 1–8. Match each stored message to its returned ID without assuming thread launch order. |
| Isolation | Create another room after filling the first. It is empty and assigns 1 independently. |

Review the lock scope as well as the test results. A passing thread schedule alone cannot prove atomicity.

## Testing prerequisites

### Required services

No external services, Docker images, databases, APIs or queues are required. Unit tests run in process. For the baseline smoke check only, run FastAPI 0.169.0 with Uvicorn 0.58.0 on loopback port 8000 using the command below.

### Environment configuration

Run PowerShell at the repository root on Windows with Python 3.12 (baseline 3.12.10). Use the existing virtual environment or create it with `python -m venv .venv`. No environment variables, secrets or new configuration files are required. Stop Uvicorn before testing. Reserve port 8000 only for the smoke check.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python -m pip check
& $python -m compileall -q main.py room.py tests
& $python -m pytest -q tests/test_room.py
& $python -m pytest -q
```

### Manual validation checklist

- [x] Build succeeds. Confirm `room.py` exists and compilation exits successfully.
- [x] Tests pass. Verify both pytest runs exit successfully, including the existing routing tests.
- [x] Services started. No external setup required.
- [x] Application runs. Start `& $python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1`.
- [x] Feature verified. Review the concurrent results and confirm each writer's text matches its assigned ID.
- [x] Data verified. Check the snapshot assertions before and after eviction against the table above.
- [x] Health checks pass. In a second PowerShell window run `curl.exe -i http://127.0.0.1:8000/` and `curl.exe -i http://127.0.0.1:8000/missing`. Expect 200 with the Standalone Chat heading and 404 respectively. Stop Uvicorn with Ctrl+C.

### Expected outcomes

After append 101, the room holds 100 entries with IDs 2–101. A reader at 1 can still retrieve every subsequent message. A reader at 0 needs ID 1, which has been evicted. Explain how item 006 can detect the gap using `after < oldest_retained_id - 1`.

## Project-specific adaptations

Use pytest snapshots for storage evidence and the existing page for the application smoke check. No chat endpoints, database queries, dedicated health route or UI screenshots are needed for this item.

## Validation Results

- [x] Service started: N/A for external services
- [x] Application started successfully: 29 December 2026 using the single-worker command above, stopped after checks
- [x] Database tables verified: N/A
- [x] Seed data verified: N/A
- [x] API endpoints verified: GET / returned 200 with the expected heading. GET /missing returned 404.
- [x] Screenshots captured: N/A
- [x] Evidence recorded: 29 December 2026. Python 3.12.10, pip check and compilation passed. Both baseline tests passed before implementation. All four room tests and all six suite tests passed after implementation. Eight writers received unique IDs 1 through 8 with matching text. Append 101 retained 100 records (2 through 101). Append 102 retained 3 through 102.
- [x] Learning reviewed on 29 December 2026. The learner independently identified M1 as the eviction, cursor 0 as missing M1 and message count as the retention limit. The learner interpreted next_id as a read position. Reviewed how two unlocked writers can both assign 7. Revisit the distinction between the writer counter and reader cursor during item 005.

## Decisions & Trade-offs

29 December 2026. Used a bounded deque to avoid manual trimming and a separate counter to preserve sequence across evictions. One lock serializes ID assignment, insertion, eviction and counter advancement against snapshot reads. Each snapshot copies at most 100 references into a tuple. Frozen records keep earlier snapshots stable. Copies briefly delay writers. Revisit storage before adding workers or durable history.

A separate unlocked counter experiment forced both writers to read 7 at a barrier. Both returned 7. The room test checks results across one schedule. Reviewing the lock scope explains why a second writer cannot read the same counter during an append.

Sandboxed TestClient stalled during socket setup. The full suite passed outside the sandbox with the existing Starlette httpx deprecation warning. No dependency changes.

## Completion reminder

Update [progress.md](../progress.md#stage-1--polling-between-two-browsers) for item 004 (📋 → 🚧 → ✅). Mark it in progress when implementation starts and link dated evidence when complete. Leave the combined Stage 1 API deliverable open.
