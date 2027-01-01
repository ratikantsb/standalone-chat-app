# Private history HTTP contract

[Item 031](../aide/items/031-private-history-contract.md) defines the Stage 4 target for accounts:app. Items 032–037 implement storage and HTTP operations. The existing [account endpoints](local-accounts.md) remain the starting point. Manual refresh is sufficient for this stage.

## SQLite schema

[Item 032](../aide/items/032-private-history-tables.md) adds the following STRICT tables alongside existing accounts. Startup creates missing tables in a single transaction. It leaves existing table definitions untouched. Use account_store.connection for every operation because SQLite foreign key enforcement is connection-local.

```mermaid
erDiagram
    accounts ||--o{ threads : account_low
    accounts ||--o{ threads : account_high
    accounts ||--o{ messages : sender
    threads ||--o{ messages : contains
    accounts {
        TEXT account_id PK
        TEXT handle UK
        TEXT password_hash
    }
    threads {
        TEXT thread_id PK
        TEXT account_low FK
        TEXT account_high FK
    }
    messages {
        TEXT message_id PK
        TEXT thread_id FK
        TEXT sender_id FK
        INTEGER position
        TEXT created_at
        TEXT text
    }
```

Sort the two account IDs before insertion. The check `account_low < account_high` excludes self-pairs and reversed rows. A unique constraint on both columns prevents duplicate pairs even when two callers race.

Thread and message primary keys each require 32 lowercase hexadecimal digits. A message ID identifies one row globally. The separate unique key on `(thread_id, position)` allows (A, 1) and (B, 1) but rejects another (A, 1). The send transaction must allocate the next position. The constraint alone permits gaps.

Foreign keys prevent orphan references. An existing sender can still be outside the pair, so the membership check in Item 034 remains essential. Item 035 supplies UTC timestamps and validates whitespace. SQLite enforces a nonempty timestamp and bounded text. Embedded NUL is rejected because SQLite length stops at the first NUL.

## Where identity becomes permission

[Item 034](../aide/items/034-enforce-thread-membership.md) implements the common guard. Message handlers in Items 035 and 037 should call `accounts.private_operation(request, response, thread_id, operation)` after validating their inputs. It dispatches `account_store.run_thread_operation` to a worker thread. The synchronous callback receives the open connection, checked thread ID and authenticated account ID. Scope all message SQL to that thread, materialize results before returning and leave commit or rollback to the connection context.

GET uses a read transaction with SQLite query_only enabled. Mutations require the exact Origin and acquire the write reservation via BEGIN IMMEDIATE before the membership query. This avoids upgrading a read transaction under contention. A denied write can briefly hold the writer reservation. The guard rechecks the session before releasing results. An expiry after a committed write can yield 401 even though the write persisted.

FastAPI routes GET /accounts/lookup to lookup_peer. The handler calls require_account, which reads the HttpOnly chat_session cookie and checks the worker's session map and monotonic deadline via session_account. Missing, expired and revoked tokens yield 401. After validating one exact handle, lookup runs find_peer in a thread and checks the session again before returning. Alice and Cara can receive identical public details for Bob. Neither result identifies a conversation.

For a thread operation, derive the caller from that session. Load the requested thread with a parameterized predicate matching its ID **and** either participant to the caller. Use the same rule for reads and sends. Check membership within the transaction that reads or writes messages. Reject missing and inaccessible threads identically before returning history or allocating a position. Recheck session validity before dispatching work and before releasing private read results. A later logout cannot undo an already committed write.

For /ws the ASGI WebSocket scope selects account_socket. It checks the single exact Origin, token and two-slot account limit before acceptance. Pre-accept denial appears as HTTP 403 under Uvicorn and close code 1008 in TestClient. The handler rechecks idle sessions every 250 ms and closes unsupported application frames with 1008. Cara may open an account socket even if she knows no thread IDs. Stage 5 must check the live session and membership separately for each private operation and recipient before delivery.

Restart empties sessions and sockets. SQLite keeps the account IDs. Stage 4 will store participants by these IDs so fresh sign-in restores the same permissions. A guessed ID, a successful lookup and a connected socket supply no membership evidence.

## Common request rules

Use the loopback account origin `http://127.0.0.1:8000`. Both POSTs require exactly one matching Origin, then a valid session. GET requires a valid session. Accept one application/json content type for POST, UTF-8 JSON objects only, at most 4096 body bytes including escapes. Reject duplicate fields, extra keys, invalid Unicode and wrong types. POSTs accept no query arguments. Return JSON with Cache-Control: no-store. Never log message text, credentials or cookies.

IDs are opaque strings of 32 lowercase hexadecimal characters, matching existing account IDs. A client may supply peer and thread identifiers only in the designated places. The server supplies sender, message ID, timestamp and position.

## Open a pair

Implemented in [Item 033](../aide/items/033-open-private-thread.md). The handler rechecks authentication after reading the request body and after SQLite returns. If the session ends during a committed open, a 401 can still follow the commit. Sign back in and open the same pair to recover its ID.

The store sorts the IDs and inserts from the matching peer account. A missing peer produces no row. On a pair conflict SQLite keeps the original row. Both paths select the stored ID by pair within the same transaction and return it only after commit. Other database errors produce 503. Opening a thread creates no messages.

`POST /threads` with exactly `{"peer_id":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}` uses the ID returned by lookup. Require a different existing account. Canonically order both account IDs and enforce a unique pair in SQLite. Concurrent opposite opens must resolve to one committed thread. Return 200 for both new and existing pairs. The peer is relative to the caller.

```json
{"thread_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","peer_id":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}
```

Opening Bob as Cara addresses the Cara/Bob pair. It cannot select the Alice/Bob thread.

## Send text

[Item 035](../aide/items/035-commit-ordered-text.md) implements HTTP sends. The handler checks Origin and session before streaming the body. The shared guard checks them again before dispatch. Inside BEGIN IMMEDIATE, the membership query and insert share one connection. The next position is one greater than the thread's maximum, starting at 1. SQLite serializes writers, so another send cannot allocate the same position between the query and insert. This assumes append-only history. Timestamps have millisecond precision and may tie.

The connection context commits before the worker returns the message. A commit failure yields 503 and rolls back. A 201 confirms storage only. The recipient may be offline. Messages are stored as server-readable text. Use synthetic data on loopback.

`POST /threads/{thread_id}/messages` with exactly `{"text":"Meet at six?"}`. Preserve whitespace and spelling. Apply the [local text bounds](send-and-poll.md) of 1–500 decoded Unicode code points with at least one non-whitespace character. Reject embedded NUL with 422 invalid_input. The byte cap also applies.

Return 201 only after the transaction commits the following message as a unit. Use UTC RFC 3339 time for display. Assign positive, strictly increasing positions unique within the thread. Concurrent writes can share a timestamp. Order by position even when timestamps tie.

```json
{
  "message_id": "cccccccccccccccccccccccccccccccc",
  "thread_id": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "sender_id": "dddddddddddddddddddddddddddddddd",
  "position": 21,
  "created_at": "2027-01-02T08:30:00.000Z",
  "text": "Meet at six?"
}
```

A failed transaction rolls back without success. If the reply disappears after commit, refresh history before deciding whether to send again. Repeating a send can create another message.

## Read history

`GET /threads/{thread_id}/messages?before=21&limit=20`. Both parameters are optional and may appear once. Reject other keys. Use positive decimal integers without signs or leading zeros. Limit defaults to 20 and cannot exceed 50. Bound positions and cursors at 9007199254740991 for exact browser integer comparisons. The exclusive before cursor is a position in this thread. Omit it for the latest page. Treat it as a numeric boundary even when no row has that position.

Return 200 with exactly `messages` (an array of the send response objects, descending position) and `next_before` (the oldest returned position if more rows exist, otherwise null). Fetch at most limit plus one to detect another page. Empty history returns `{"messages":[],"next_before":null}`. Render in ascending order for reading.

With positions 1–21 and limit 20, page one returns 21 through 2 and next_before 2. Inserting 22 before the second request leaves only 1 below 2. A fresh request without a cursor includes 22. No offset or cross-thread ordering is implied.

## Errors

Use the existing JSON shape `{"detail":"invalid_session"}`. Return no private payload or exception text on failure.

| HTTP | Detail | Condition |
|---|---|---|
| 403 | invalid_origin | Missing, duplicate or foreign POST Origin |
| 401 | invalid_session | No live caller |
| 415 | unsupported_media_type | Invalid POST content type |
| 413 | body_too_large | Body exceeds byte cap |
| 422 | invalid_input | Malformed IDs, self pair, bad body, sender override or invalid query |
| 404 | peer_not_found | Well-formed unknown peer |
| 404 | thread_not_found | Unknown thread or caller outside the pair |
| 503 | storage_unavailable | Database unavailable or transaction failed |

## Acceptance matrix for the planned routes

Assume one Alice/Bob thread, valid request shapes and trusted POST Origin. Inspect stored IDs and row counts before and after each denied request.

| Caller | Lookup Bob today | Read Alice/Bob | Send to Alice/Bob |
|---|---|---|---|
| Alice | 200 | 200 | 201 as Alice |
| Bob | 404, self excluded | 200 | 201 as Bob |
| Cara with guessed ID | 200 | 404, no messages | 404, no write |
| Any old cookie after restart | 401 | 401 | 401 |

After fresh sign-in repeat the first three rows against the same database. Compare Cara's errors with an unused, well-formed thread ID. A currently unrouted URL returning 404 cannot prove membership enforcement.
