# Standalone chat progress

**30 December 2026** · 1 of 5 MVP stages complete · 1 of 15 roadmap stages complete

Stage 1 is complete. Next is Stage 2 live exchange. Stages 1–2 are loopback experiments with synthetic data. Stage 5 closes the local MVP. Later stages depend on evidence and need. Stage 10 can follow Stage 5 directly.

📋 Planned · 🚧 In Progress · ✅ Complete · ⏸️ Deferred · ❌ Excluded

## Evidence for each stage

Follow the [roadmap working agreement](roadmap.md#working-agreement) and [mentoring cycle](vision.md#15-development-and-mentoring-philosophy). Update each status and checkbox as evidence arrives. Link dated results beside the relevant check.

- Before coding, record prerequisites, prediction, interfaces, failure paths, alternatives and the learner-owned exercise. Review the attempt before offering a worked solution.
- Rerun applicable checks. Cover each guarantee with success and failure cases using disposable data. Check per-user limits and verify opaque diagnostic IDs reveal no content, credentials or session secrets.
- Link the work item, Spec Kit artifacts, design decisions, updated diagrams, contracts, guides and [experiment record](vision.md#18-testing-and-experimentation-strategy). Include unsuccessful trials and the decision to keep or revert each change.
- Rate each learning outcome **pending**, **with hints** or **independent**. Record a dated explanation, debugging exercise and trade-off answer under a changed assumption. Retest gaps before dependent work.
- Preserve the native Windows baseline. Stop at sustained paging, generator saturation or the declared safety limit on the 8 GB laptop. Agree costs before paid trials.

## Delivery stages

### Stage 1 — Polling between two browsers

✅ Complete · Independent on transport retest · **Vision level 1** · **Dependencies** None

Trace a message through a temporary shared room on loopback.

✅ [Item 001 — Trace a local HTTP exchange](items/001-trace-local-http-exchange.md) · 27 December 2026 · [Two-profile trace passed](items/001-trace-local-http-exchange.md#browser-trace-27-december-2026). Request paths, failure diagnosis and polling trade-offs explained independently. Layer roles reviewed with hints.

✅ [Item 002 — Establish the Windows application baseline](items/002-establish-windows-application-baseline.md) · 27 December 2026 · [Two Windows environments verified](items/002-establish-windows-application-baseline.md#review-and-evidence). Both tests passed and the learner explained worker-local state.

✅ [Item 003 — Define the send and poll contract](items/003-define-send-and-poll-contract.md) · 29 December 2026 · [Contract and trace](../architecture/send-and-poll.md) verified offline. Eviction and cursor timing explained independently. Reviewed the effect of an early cursor update with hints.

✅ [Item 004 — Bound the temporary room](items/004-bound-the-temporary-room.md) · 29 December 2026 · [All six tests and HTTP smoke checks passed](items/004-bound-the-temporary-room.md#validation-results). Eviction and retention explained independently. Reviewed duplicate ID assignment with guidance.

✅ [Item 005 — Accept validated HTTP sends](items/005-accept-validated-http-sends.md) · 29 December 2026 · [26 tests and live HTTP checks passed](items/005-accept-validated-http-sends.md#validation-results). Creation explained independently. Reviewed retries and delivery limits with hints.

✅ [Item 006 — Read new messages by cursor](items/006-read-new-messages-by-cursor.md) · 29 December 2026 · [41 tests and live HTTP checks passed](items/006-read-new-messages-by-cursor.md#validation-results). Independently explained skipped messages and eviction. Reviewed client-held cursors and cross-device resume with guidance.

✅ [Item 007 — Send text from the browser](items/007-send-text-from-the-browser.md) · 29 December 2026 · [42 tests and Chrome checks passed](items/007-send-text-from-the-browser.md#validation-results). Distinguished HTTP responses from connection failures and identified duplicate retry risk. Reviewed when acceptance is uncertain.

✅ [Item 008 — Display polled messages safely](items/008-display-polled-messages-safely.md) · 29 December 2026 · [43 tests and two-reader Chrome checks passed](items/008-display-polled-messages-safely.md#validation-results). Independently identified overlapping polls, HTML injection and skipped messages after early cursor advancement.

✅ [Item 009 — Verify restart behavior and diagnostics](items/009-verify-restart-behavior-and-diagnostics.md) · 29 December 2026 · [44 tests, restart drill and diagnostic checks passed](items/009-verify-restart-behavior-and-diagnostics.md#validation-results). Distinguished server memory from browser state after the drill. Reviewed counter initialization and tracing rejected requests with guidance.

✅ [Item 010 — Measure polling traffic and delivery delay](items/010-measure-polling-traffic-and-delivery-delay.md) · 29 December 2026 · [44 tests and eight windows verified](items/010-measure-polling-traffic-and-delivery-delay.md#validation-results). [Report](../experiments/010-polling.md) · [Raw observations](../experiments/010-measured.jsonl) · [Request paths](../architecture/send-and-poll.md#request-paths). Independent on request rate and push delivery. Long polling reviewed with hints. Independently traced both requests and diagnosed the polling wait on retest.

**Deliverables**

- [x] Record native Windows setup, pinned Python dependencies, launch and pytest commands. Start with FastAPI, Uvicorn and plain browser JavaScript.
- [x] Implement a bounded in-memory HTTP send and poll API with a sequence cursor, input limits and safe text rendering.

**Acceptance criteria**

- [x] Exchange synthetic text both ways. Reject oversized input and show that restarting clears the room.
- [x] Compare idle request counts and render delay at two polling intervals over equal runs. Draw both request paths and predict the effect of long polling.

**Learning check**

- [x] Trace TCP/IP and HTTP from both browsers. Compare polling, long polling and push. [Item 011 retest](items/011-verify-polling-baseline-for-live-exchange.md#validation-results) · 30 December 2026.

### Stage 2 — Live exchange

📋 Planned · Learning pending · **Vision level 2** · **Dependencies** 1

Push text between two connected profiles without polling.

✅ [Item 011 — Verify the polling baseline for live exchange](items/011-verify-polling-baseline-for-live-exchange.md) · 30 December 2026 · [Replay passed](items/011-verify-polling-baseline-for-live-exchange.md#validation-results). Independently distinguished a timeout from delivery on message arrival.

✅ [Item 012 — Define versioned WebSocket events](items/012-define-versioned-websocket-events.md) · 31 December 2026 · [Offline verification](items/012-define-versioned-websocket-events.md#validation-results). Learning review pending.

✅ [Item 013 — Check origins during the WebSocket upgrade](items/013-check-websocket-origins.md) · 31 December 2026 · [Live verification](items/013-check-websocket-origins.md#validation-results). Learning review pending.

✅ [Item 014 — Track active connections in one process](items/014-track-active-connections.md) · 31 December 2026 · [Registry verification](items/014-track-active-connections.md#validation-results). Counts correct after review. Split counts correct. Independently explained cross-worker delivery with Redis Pub/Sub.

✅ [Item 015 — Validate incoming live messages](items/015-validate-incoming-live-messages.md) · 31 December 2026 · [Validation results](items/015-validate-incoming-live-messages.md#validation-results). Independent on both layers. Overhead retest pending.

✅ [Item 016 — Broadcast through bounded queues](items/016-broadcast-through-bounded-queues.md) · 31 December 2026 · [Broadcast verification](items/016-broadcast-through-bounded-queues.md#validation-results). Independent on ordering retest. Passed overflow retest after review.

✅ [Item 017 — Detect and clean up stale sockets](items/017-detect-and-clean-up-stale-sockets.md) · 31 December 2026 · [Cleanup timings](items/017-detect-and-clean-up-stale-sockets.md#validation-results). Silent loss identified. Passed heartbeat timing retest after review.

✅ [Item 018 — Exchange live text in two browser profiles](items/018-exchange-live-text.md) · 31 December 2026 · [Two-profile results](items/018-exchange-live-text.md#validation-results). Learning review pending.

✅ [Item 019 — Measure slow-reader isolation](items/019-measure-slow-reader-isolation.md) · 31 December 2026 · [Matched trials](items/019-measure-slow-reader-isolation.md#validation-results). Learning review pending.

✅ [Item 020 — Compare scheduling and delivery delay](items/020-compare-scheduling-and-delivery-delay.md) · 1 January 2027 · [Results and replay](../experiments/020-live.md) · [Failed trials and limits](../experiments/020-live.md#failed-trials-and-limits) · [Learning ratings](items/020-compare-scheduling-and-delivery-delay.md#learning-ratings).

**Deliverables**

- [ ] Keep the polling baseline reproducible. Add versioned WebSocket events, origin checks and an in-process registry.
- [ ] Bound each outbound queue, disconnect stalled readers and clean up on timeout or close.

**Acceptance criteria**

- [ ] Exchange text both ways without refresh. Reject malformed frames and stall one client while a healthy pair continues chatting.
- [ ] Measure queue depth and registry size before and after disconnect. Explain event loop scheduling and why a socket write cannot prove persistence.

**Learning check**

- [ ] Reproduce a half-open connection. Compare heartbeats, blocking handlers, async tasks, threads and processes for I/O and CPU work.

### Stage 3 — Local accounts

📋 Planned · Learning pending · **Vision level 3** · **Dependencies** 2

Let two people sign in separately and find a known handle.

✅ [Item 021 — Verify the live baseline before adding accounts](items/021-verify-live-baseline.md) · 1 January 2027 · [Stage 2 evidence](items/021-verify-live-baseline.md#stage-2-reconciliation) · [Learning retest](items/021-verify-live-baseline.md#learning-retest). Independently identified polling delay, chunking costs and idle Pings. Reviewed heartbeat scheduling and delivery guarantees with hints.

✅ [Item 022 — Isolate the account application from the shared room](items/022-isolate-account-application.md) · 1 January 2027 · [Loopback results](items/022-isolate-account-application.md#validation-results) · [Route contract](../architecture/local-accounts.md). [Learning review](items/022-isolate-account-application.md#learning-review) independent on Origin versus identity, with hints on route isolation.

✅ [Item 023 — Create the SQLite account store](items/023-create-sqlite-account-store.md) · 1 January 2027 · [Store verification](items/023-create-sqlite-account-store.md#validation-results) · [Competing writes](items/023-create-sqlite-account-store.md#learning-review) reviewed with hints.

✅ [Item 024 — Register accounts with protected passwords](items/024-register-accounts.md) · 1 January 2027 · [Measurements](items/024-register-accounts.md#decisions--trade-offs) · [Registration checks](items/024-register-accounts.md#validation-results). [Independent on salting and verification](items/024-register-accounts.md#learning-review).

✅ [Item 025 — Sign in and rotate revocable sessions](items/025-sign-in-and-rotate-sessions.md) · 1 January 2027 · [Session checks](items/025-sign-in-and-rotate-sessions.md#validation-results) · [Cookie policy](../architecture/local-accounts.md#sign-in-and-session-checks). [Replay and stable identity reviewed with hints](items/025-sign-in-and-rotate-sessions.md#learning-review).

✅ [Item 026 — Resolve an exact handle for a signed-in user](items/026-resolve-exact-handle.md) · 1 January 2027 · [Lookup checks](items/026-resolve-exact-handle.md#validation-results) · [Independent on lookup versus conversation access](items/026-resolve-exact-handle.md#learning-review).

✅ [Item 027 — Authenticate and bound account sockets](items/027-authenticate-and-bound-account-sockets.md) · 1 January 2027 · [Admission and cleanup checks](items/027-authenticate-and-bound-account-sockets.md#validation-results) · [Independent on per-account capacity](items/027-authenticate-and-bound-account-sockets.md#learning-review).

✅ [Item 028 — Close every session socket on logout and expiry](items/028-close-session-sockets.md) · 1 January 2027 · [Logout and expiry trials](items/028-close-session-sockets.md#validation-results).

✅ [Item 029 — Use local accounts in two browser profiles](items/029-browser-accounts.md) · 2 January 2027 · [Two-profile checks](items/029-browser-accounts.md#validation-results).

✅ [Item 030 — Replay and document the account lifecycle](items/030-account-lifecycle.md) · 2 January 2027 · [Replay and failure evidence](items/030-account-lifecycle.md#validation-results) · [Independent lifecycle trace pending](items/030-account-lifecycle.md#learning-ratings).

**Deliverables**

- [ ] Add a local SQLite schema with stable account IDs, unique handles and maintained password hashing. Provide registration and exact lookup without listing accounts.
- [ ] Use revocable sessions with cookie protections, rotation, expiry and cross-site request checks. Disable the shared room in the account build.

**Acceptance criteria**

- [ ] Register in two profiles, reject a duplicate handle and resolve a peer. Reject anonymous lookup and untrusted socket origins.
- [ ] Open two sockets for one session. Verify zero active sockets for it after logout and again after expiry in a fresh run. Explain how identity survives a session change.

**Learning check**

- [ ] Trace framework routing, dependencies, validation and errors across REST and socket events. Distinguish authentication from authorization.

### Stage 4 — Private history

📋 Planned · Learning pending · **Vision level 3** · **Dependencies** 3

Give a pair one persistent thread with a browser form and manually refreshed history.

✅ [Item 031 — Trace identity into the private history contract](items/031-private-history-contract.md) · 2 January 2027 · [Contract](../architecture/private-history.md) · [Three-account checks](items/031-private-history-contract.md#validation-results) · [Independent on membership, restart and socket admission with hints](items/031-private-history-contract.md#learning-review).

✅ [Item 032 — Add private thread and message tables](items/032-private-history-tables.md) · 2 January 2027 · [Upgrade and constraint checks](items/032-private-history-tables.md#validation-results) · [Independent on unordered pairs, position uniqueness with hints](items/032-private-history-tables.md#learning-review).

✅ [Item 033 — Open one thread from either side](items/033-open-private-thread.md) · 2 January 2027 · [Concurrent opens and restart](items/033-open-private-thread.md#validation-results) · [Independent on shared history, concurrent opens with hints](items/033-open-private-thread.md#learning-review).

✅ [Item 034 — Enforce membership on private operations](items/034-enforce-thread-membership.md) · 2 January 2027 · [Membership and expiry checks](items/034-enforce-thread-membership.md#validation-results) · [Thread existence with hints, independent on expiry](items/034-enforce-thread-membership.md#learning-review).

✅ [Item 035 — Commit ordered text messages over HTTP](items/035-commit-ordered-text.md) · 2 January 2027 · [Ordered sends and commit failure](items/035-commit-ordered-text.md#validation-results) · [Independent on commit timing, ordering with hints](items/035-commit-ordered-text.md#learning-review).

✅ [Item 036 — Prove rollback and concurrent write isolation](items/036-write-isolation.md) · 2 January 2027 · [Rollback and 60 concurrent sends](items/036-write-isolation.md#validation-results) · [Independent on isolation and position predictions, needs practice on lock timeouts](items/036-write-isolation.md#learning-review).

✅ [Item 037 — Read bounded history by cursor](items/037-bounded-history.md) · 2 January 2027 · [Pagination and access checks](items/037-bounded-history.md#validation-results) · [Independent on page and cursor selection, with hints on exclusive boundaries](items/037-bounded-history.md#learning-review).

**Deliverables**

- [ ] Enforce pair uniqueness and shared membership rules. Derive the sender from the session and use parameterized writes.
- [ ] Commit content, sender, thread, time, message ID and a stable per-thread order together. Page backwards by cursor with a server limit.

**Acceptance criteria**

- [ ] Open the pair concurrently in opposite directions and verify one thread. Deny a third account reads and writes. Force a failed transaction and verify no success response.
- [ ] Send concurrently across three pages and insert during pagination. Compare both recovered ID sequences after restart for gaps and repeats. Explain why timestamps can tie.

**Learning check**

- [ ] Diagram keys and constraints. Test transaction isolation, compare offset and cursor paging under inserts, inspect SQL plans and explain pool limits.

### Stage 5 — Local MVP

📋 Planned · Learning pending · **Vision level 3** · **Dependencies** 4

Complete a private conversation without developer tools.

**Deliverables**

- [ ] Route live sends through the same authorization and transaction logic. Recheck session and membership before operations and delivery. Acknowledge only after commit, then attempt fan-out.
- [ ] Show pending, confirmed, failed and uncertain states. Offer manual reload and document server-readable plaintext, retention and the absence of automatic retry or receipts.

**Acceptance criteria**

- [ ] From an empty install run the full [release demonstration](vision.md#9-mvp-definition). Test third-party denial over HTTP and sockets, logout during use, failed writes and a lost reply after commit. Recover the latter by reload.
- [ ] Run the MVP checks below. Independently diagram send, commit, disconnect and recovery, then explain what changes if the process dies before fan-out.

**MVP checks**

- [ ] Use one loopback process, one SQLite database and separate browser profiles. Exchange 100 sequential small text messages while connected. Require 100 renders, report missing IDs separately and compare send-to-render p95 with the provisional target below 500 ms. Document the clock method and investigate misses before revising the target.
- [ ] Restart the server, sign back in and match both ordered histories against all committed IDs. Confirm no failed write was acknowledged. Render markup as literal text.
- [ ] Complete sign-in, recipient selection, composition, sending and history review by keyboard. Check labels, visible focus, non-color cues and screen reader announcements.
- [ ] Reproduce startup and automated tests from a clean checkout. Close the MVP only after product, engineering and independent learning checks pass.

**Learning check**

- [ ] Trace both browser profiles from registration and exact-handle selection through two-way live text. Locate the boundaries between transport, rules, registry and durable storage.

### Stage 6 — Safe retries

📋 Planned · Learning pending · **Vision level 4** · **Dependencies** 5

Resolve uncertain sends without duplicating a committed effect.

**Deliverables**

- [ ] Persist a client operation ID across retries and define its account scope, lifetime and conflict rules.
- [ ] Enforce uniqueness transactionally and return the original committed result on a matching authorized retry.

**Acceptance criteria**

- [ ] Drop a reply and race two retries. Verify one row and one visible message. Reject changed content under the same key.
- [ ] Send identical text with two new keys and count two effects. Explain the limit of deduplication after key expiry.

**Learning check**

- [ ] Compare at-most-once attempts and at-least-once retries. Identify the protected effect and what can still repeat.

### Stage 7 — Reconnect and catch-up

📋 Planned · Learning pending · **Vision level 4** · **Dependencies** 6

Recover missed text while new messages arrive.

**Deliverables**

- [ ] Track per-device conversation cursors and resume bounded history reads with reconnect backoff.
- [ ] Merge replay and live events by durable identity and advance only over reconciled history.

**Acceptance criteria**

- [ ] Disconnect one device, send during its absence and reconnect mid-burst. Interrupt replay and repeat with a second device on the account.
- [ ] Compare each recovered sequence with storage. Require zero missing committed IDs and zero duplicate visible effects. Explain how a premature cursor update loses events.

**Learning check**

- [ ] Compare log replay with offline device queues and explain how two devices converge.

### Stage 8 — Small groups

📋 Planned · Learning pending · **Vision level 5** · **Dependencies** 7

Let invited accounts share a bounded group thread.

**Deliverables**

- [ ] Add group creation, invitation, removal and explicit history visibility rules.
- [ ] Apply membership changes to reads, sends, replay and queued delivery. Document the cutoff for events already in flight.

**Acceptance criteria**

- [ ] Exchange group text, remove a member during fan-out and reconnect them. Verify zero newly authorized reads or sends after removal.
- [ ] Count recipient writes per send and trace the cutoff. Explain why previously received copies may remain.

**Learning check**

- [ ] Compare fan-out on read and write for a heavily used group.

### Stage 9 — Receipt states

📋 Planned · Learning pending · **Vision level 5** · **Dependencies** 7

Distinguish commit, device receipt and reported viewing in direct chat.

**Deliverables**

- [ ] Define viewing consent, device aggregation and monotonic receipt transitions.
- [ ] Render accessible state labels and reconcile delayed acknowledgements across devices.

**Acceptance criteria**

- [ ] Test an offline device, repeated receipts and viewing disabled. Verify no read disclosure while disabled and zero state regressions.
- [ ] Measure receipt events per send and explain what each signal establishes about the recipient.

**Learning check**

- [ ] Explain why device receipt and reported viewing cannot establish human comprehension.

### Stage 10 — Single-process performance

📋 Planned · Learning pending · **Vision level 6** · **Dependencies** 5

Identify the first bottleneck under a reproducible workload.

**Deliverables**

- [ ] Build a simulated client harness for 2, 10 and 100 users as headroom allows. Separate idle sockets, active senders and fan-out.
- [ ] Capture latency percentiles, throughput, errors, CPU, memory, loop lag, database waits, queue depth and generator headroom.

**Acceptance criteria**

- [ ] Increase one variable until a stop condition, then verify recovery and thread isolation. Repeat the same workload after one targeted change.
- [ ] Compare resource estimates to observations, inspect the relevant query plan or runtime trace and defend keeping or reverting the change. Label paging-limited runs inconclusive.

**Learning check**

- [ ] Compare vertical and horizontal scaling and SQL and NoSQL for measured access patterns. Estimate sockets, CPU, memory, disk growth and peak bandwidth before measuring p50, p95 and p99 under sustained load.

### Stage 11 — Two-server routing lab

📋 Planned · Learning pending · **Vision level 7** · **Dependencies** 7, 10

Recover conversation history across a node failure.

**Deliverables**

- [ ] Run two local processes behind a proxy with shared durable storage. Pin peers apart and reproduce the registry miss.
- [ ] Add a cross-process signal for committed IDs and fetch authorized history on gaps. Keep the single-process launch path.

**Acceptance criteria**

- [ ] Verify bidirectional remote delivery, suppress a signal and stop one node mid-send. Reconnect through the survivor and reconcile all committed IDs without duplicates.
- [ ] Measure recovery time and explain why routing affinity alone cannot reach the other peer. Record whether the supported build benefits from distribution.

**Learning check**

- [ ] Compare stateful sockets with stateless requests. Test cache invalidation and missed publish-subscribe events. Model partitioning, sharding and consistent hashing under skew.

### Stage 12 — Notification worker lab

📋 Planned · Learning pending · **Vision level 8** · **Dependencies** 7, 8

Keep slow in-app notification work off the send path.

**Deliverables**

- [ ] Write a durable job alongside a group message. Run a local worker with bounded retries and quarantine.
- [ ] Deduplicate in-app notices by recipient and event. Recheck membership before publication and display.

**Acceptance criteria**

- [ ] Stop the worker, enqueue messages, remove one recipient and resume. Replay a completed job and inject a failing job. Verify no duplicate or revoked notices and continued progress.
- [ ] Measure backlog drain time and send latency with and without the worker. Explain where an external side effect could repeat.

**Learning check**

- [ ] Compare a database job table, work queues and replayable streams for backlog and redelivery.

### Stage 13 — Backup and restore

📋 Planned · Learning pending · **Vision level 9** · **Dependencies** 5

Recover a usable local installation from a protected backup.

**Deliverables**

- [ ] Declare tolerated downtime and data loss. Document backup access, expiry, key separation and recovery steps.
- [ ] Provide a repeatable restore into an empty isolated instance and a known set of committed IDs.

**Acceptance criteria**

- [ ] Restore, sign in, compare ordered history, deny an outsider and send again. Detect a damaged backup before replacing any working instance.
- [ ] Report elapsed recovery time and missing records against both limits. Explain which writes fall outside the backup window.

**Learning check**

- [ ] Explain disk protection, archival, deletion and backup expiry to a self-hosting operator.

### Stage 14 — Failover lab

📋 Planned · Learning pending · **Vision level 9** · **Dependencies** 11, 13

Test a storage outage when redundancy is under consideration.

**Deliverables**

- [ ] Use a disposable primary and replica with a documented single-writer failover procedure and explicit loss limits.
- [ ] Expose replication lag and reject operations when current authorization or writer ownership cannot be established.

**Acceptance criteria**

- [ ] Replicate a known conversation, isolate the primary and rehearse recovery. Verify no simultaneous writers and test revoked access after recovery.
- [ ] Compare observed loss and downtime to targets. Explain the availability cost of refusing ambiguous writes and retain the simpler baseline if appropriate.

**Learning check**

- [ ] Apply CAP during a partition. Identify which operations need current membership and which can converge later.

### Stage 15 — Self-hosting rehearsal

📋 Planned · Learning pending · **Vision level 10** · **Dependencies** 10, 11, 13

Prepare a versioned local release for a declared audience and feature set.

**Deliverables**

- [ ] Document workload, availability, security and recovery objectives, capacity and operating costs. Automate clean tests and versioned migrations.
- [ ] Rehearse trusted origins, HTTPS and secure sockets, protected configuration, abuse limits and secret rotation locally. Add symptom alerts linked to diagnostic steps.

**Acceptance criteria**

- [ ] Install from scratch, upgrade, induce overload, follow the alert procedure, roll back and restore. Verify access controls, history and agreed objectives after recovery.
- [ ] Record detection and recovery times. Defend two architectures and complete the closing review below before claiming support.

**Learning check**

- [ ] Explain backpressure, rate limits and graceful degradation. Compare operating a modular monolith and microservices. Review Linux processes, ports, permissions and configuration before containers. Relate CI, deployment strategies, cloud cost, infrastructure as code and orchestration to reproducibility.

## Optional product increments

Activate one increment per iteration when warranted. Apply the stage evidence checks and include adopted features in Stage 15.

- [ ] ⏸️ **Profiles and discovery** (after Stage 5) — Rename a profile while preserving its thread. Opt in and out of discovery and verify zero hidden results. Explain stable identity.
- [ ] ⏸️ **Presence and typing** (after Stage 7) — Expire transient indicators after abrupt disconnect. Measure stale time and verify outsiders see nothing. Justify the timeout.
- [ ] ⏸️ **Attachments** (after Stage 8) — Share a size-limited file, reject oversized input and deny downloads after removal. Measure storage cost and explain retention.
- [ ] ⏸️ **Edits and deletion** (after Stage 7) — Define version and tombstone rules first. Replay changes out of order on two devices and verify identical final views. Explain backup limits.
- [ ] ⏸️ **Search** (after Stage 8 and lifecycle rules) — Search as a member, then delete content or revoke access. Require zero unauthorized hits or snippets. Explain index freshness.
- [ ] ⏸️ **Push notification simulation** (after Stage 12) — Use a local provider stub. Test opt-out, retries and revocation with zero plaintext previews. Document duplicate and provider trust risks.
- [ ] ⏸️ **External identity feasibility** (after Stage 5) — Evaluate one provider per trial using current eligibility and a local mock. Test linking conflicts and recovery with local login intact. Assess Google and Facebook separately. Keep Instagram conditional on supported sign-in.
- [ ] ⏸️ **End-to-end encryption feasibility** (after Stage 7) — Model device verification, key changes, loss, group removal and metadata. Walk through recovery with synthetic scenarios and list affected search, moderation and preview guarantees. Require established protocols, maintained libraries and expert review before implementation.

## Conditional capacity and resilience studies

- [ ] ⏸️ Stage 10 extension — Use the [capacity scenarios](vision.md#16-scalability-and-capacity-planning) to investigate saturation at 1,000 users if feasible, plan separate generators for 10,000, model node loss at 100,000 and estimate regional costs and hot groups at 1,000,000. Label estimates separately from measured results.
- [ ] ⏸️ Stage 14 extension — When resources and objectives warrant it, rehearse high availability and disaster recovery across failure domains. Compare downtime and lost writes with declared limits.

## Closing review

📋 Planned · [Completion criteria](vision.md#24-definition-of-project-completion)

- [ ] Link the measured Stage 10 bottleneck study and Stage 11 routing and failure lab, even for a single-host release.
- [ ] Verify the agreed features, performance, security, availability and recovery objectives from published installation and restore instructions. Repeat drills for adopted workers and replicas.
- [ ] Independently trace a message, design the schema and protocol, estimate capacity, diagnose a networking or concurrency failure and defend two architectures. Explain consistency, retries, privacy, security and failure domains. Apply the reasoning to a collaborative editor.
- [ ] Publish a retrospective linking evidence, limits, accepted risks, learning gaps and deferred capabilities. Separate theoretical capacity from measurements.

## Excluded scope

Per the [vision non-goals](vision.md#22-explicit-exclusions-and-non-goals), these do not count toward completion.

- ❌ Managed chat backends, default microservices, mandatory adoption of every candidate technology and operating at a million users.
- ❌ Commercial parity, voice and video calling, native mobile clients, monetization and public social feeds.
- ❌ Custom cryptographic protocols, universal exactly-once claims and untested availability promises.
