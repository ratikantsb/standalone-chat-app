# Queue 004 — Private history

One developer week for [Stage 4](../roadmap.md#stage-4--private-history). Work in order on Windows with one loopback worker, disposable SQLite files and synthetic accounts. Use HTTP and manual refresh. Live private delivery and recovery from lost replies belong to Stage 5.

Follow the [working agreement](../roadmap.md#working-agreement). Before each change, predict an outcome, compare alternatives, trace a failure and agree on a learner-owned exercise. Link dated results and learning ratings in [progress](../progress.md#stage-4--private-history).

### Item 031: Trace identity into the private history contract
Revisit the [pending lifecycle explanation](../items/030-account-lifecycle.md#learning-ratings) with a guessed thread ID. Trace authentication and authorization across HTTP and sockets. Define open, send and history requests, response fields, limits and errors. Use three local accounts to show why successful peer lookup alone cannot establish membership.

### Item 032: Add private thread and message tables
Diagram keys and constraints. Extend SQLite startup for empty and existing account stores. Preserve account IDs, enforce distinct participants and unique unordered pairs, and constrain message IDs and per-thread positions. Test repeated startup and rejected invalid rows with foreign keys enabled.

### Item 033: Open one thread from either side
Open a thread for the signed-in caller and a known peer. Reject anonymous, self and unknown targets. Race opposite-direction requests through separate connections and verify both return the same thread ID with exactly one stored pair.

### Item 034: Enforce membership on private operations
Implement one shared membership check for reading and writing. Exercise both participants, an outsider who knows the ID, an expired session and a missing thread. Verify denied operations expose no private data and leave storage unchanged.

### Item 035: Commit ordered text messages over HTTP
Validate bounded text and trusted Origin. Derive the sender from the session, enforce membership and use parameterized SQL to commit thread, sender, content, time, ID and per-thread position together. Return success only after commit. Test forged senders, outsider writes, literal SQL-like text and tied timestamps.

### Item 036: Prove rollback and concurrent write isolation
Force a failure after a write but before commit. Check visibility from a second connection, verify no success response or partial state, then send again. Race both senders across enough messages for three pages. Compare successful IDs with stored rows and explain SQLite writer contention and connection limits.

### Item 037: Read bounded history by cursor
Return the newest page and fetch older messages using an exclusive per-thread cursor and server-enforced limit. Test empty, exact-boundary and final pages, malformed cursors and third-party reads. Verify that interleaved messages from another thread never appear.

### Item 038: Compare paging strategies during inserts
Read the same three-page fixture using offset and cursor queries. Insert a newer message after page one. Compare each traversal with the original ordered IDs, count skips and repeats, and confirm refresh finds the new row. Inspect SQLite query plans before adding any optional index and record the trade-off.

### Item 039: Send and refresh private history in two profiles
Connect exact peer selection to thread opening, a keyboard-accessible send form, manual refresh and older pages. Render text safely and show empty, denied and failed states. In two browser profiles exchange text and verify switching peers, logout and expiry clear stale history.

### Item 040: Replay private history after restart
Run the [Stage 4 checks](../progress.md#stage-4--private-history) from an empty store. Restart on the same file, sign both users back in and compare both complete ordered ID sequences with committed rows for omissions and repeats. Recheck outsider denial and inspect logs for text and secret markers. Publish setup, diagrams, failure evidence and learning ratings, including why equal timestamps cannot determine order.
