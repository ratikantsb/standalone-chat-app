# Item 037 — Read bounded history by cursor

## Description

Implement [queue 004](../queue/queue-004.md) for GET /threads/{thread_id}/messages using the [private history contract](../../architecture/private-history.md). Predict that an exclusive position boundary will prevent repeats even when two conversations share positions.

## Acceptance criteria

- Both members receive 200 with descending send objects and next_before. Return null on empty, exact and final pages. Otherwise return the oldest visible position.
- Accept one optional before and limit each in canonical positive decimal form. Cap before at 9007199254740991 and limit at 50 with default 20. Reject unknown, repeated or malformed input with 422.
- Read at most limit + 1 rows from the authorized thread. Exclude interleaved messages. Return 401 for invalid sessions and identical 404 responses for outsiders and unknown threads. Prevent caching.

## Implementation steps

1. Add a parameterized SQLite read below an exclusive boundary.
2. Validate query values and dispatch through private_operation.
3. Exercise both participants and a third account. Update only Item 037 in docs/aide/progress.md through 📋 → 🚧 → ✅.

## Dependencies and testing strategy

Reuse Items 031–036, the unique thread/position key and the pair fixture. Compare complete GET objects against POST replies and storage snapshots before and after denied reads. Paging strategy comparisons and UI belong to 038 and 039.

## Testing prerequisites

Windows with Python 3.12 and requirements.txt installed in .venv. Stop Uvicorn. Adapt the service checklist to TestClient with temporary SQLite and synthetic credentials. No external services, Docker, network ports, environment variables, configuration files or user secrets required.

## Manual validation checklist and expected outcomes

- [ ] Compile with `.\.venv\Scripts\python.exe -m compileall -q main.py accounts.py account_store.py tests`.
- [ ] Run `.\.venv\Scripts\python.exe -m pytest -q tests/test_thread_membership.py -k history` and then `.\.venv\Scripts\python.exe -m pytest -q`.
- [ ] Confirm fixture startup and GET / returning 200 at http://127.0.0.1:8000 in process. No separate service command.
- [ ] Send 21 messages. Verify positions 21 through 2 and cursor 2, then only position 1 and null. Compare with the second thread and check unchanged database snapshots on denial.

## Decisions & Trade-offs

Use the existing read transaction and membership check. A thread predicate on the message query also prevents rows at identical positions in other conversations from appearing. A cursor alone grants no access.

Order by descending position because timestamps can tie. Use the oldest visible position as the exclusive boundary. Using the extra row as that boundary would skip it on the next page. The extra row stays internal and indicates whether another page exists. An omitted cursor uses the schema maximum plus one inside SQLite so the same query includes every legal position.

Inspect every query pair before converting values. A dictionary alone could hide duplicate keys and unrestricted integer conversion could accept signs or leading zeros. Limit input to 16 ASCII digits before conversion.

## Learning review

2 January 2027 · **Independent** on the visible page and cursor. The learner identified positions 21 through 2, excluded position 1 and chose next_before=2.

**With hints** on the extra row and exclusive boundary. SQLite reads up to 21 rows for a limit of 20. Position 1 tells the server another page exists. The next query uses position < 2, which includes 1. Using position < 1 would skip it entirely.

## Validation Results

2 January 2027 · [History tests](../../../tests/test_thread_membership.py)

- [x] TestClient started the account app and GET / returned 200.
- [x] Empty and exactly 20 rows returned null cursors. With 21 rows Alice received 21 through 2 and Bob fetched 1 using before=2. Each conversation matched its own POST responses.
- [x] Invalid queries returned 422, absent and expired sessions returned 401 and Cara received the same 404 as a missing thread. Accounts, threads and messages remained unchanged.
- [x] Compilation, both focused tests and all 132 suite tests passed. One existing Starlette TestClient deprecation warning remains.
- External services, seed data and screenshots N/A.
