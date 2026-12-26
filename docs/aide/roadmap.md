# Standalone chat development roadmap

Follow the [product and learning vision](vision.md). Each numbered stage targets about one developer week and ends with a runnable local demonstration. Dependencies refer to stage numbers. Stages 1 and 2 use synthetic data on loopback. **Stage 5 is the first release.** Later stages are evidence-driven options. Stage 10 can benchmark the MVP immediately.

Keep the single-process Windows build runnable on the 8 GB laptop. Preserve a reproducible baseline before each lab. Stop at sustained paging, generator saturation or the experiment's declared safety limit. Split oversized experiments into smaller runnable increments. No public deployment or paid infrastructure is assumed.

## Working agreement

- Before implementation, follow [the mentoring cycle](vision.md#15-development-and-mentoring-philosophy). Check prerequisites, predict a result, trace the interfaces and failure paths, compare alternatives including keeping the baseline, and agree on the learner-owned portion. Offer hints and review the learner's work before supplying a solution.
- For each stage, update the relevant diagrams, contracts and operating instructions. Link decisions, Spec Kit artifacts and experiment reports. Record revision, environment, workload, baseline, changed variable, repetitions, results and limits, including unsuccessful trials.
- Run earlier applicable checks and add positive and failure tests for new guarantees. Use disposable stores and opaque diagnostic IDs. Check that logs exclude message bodies, credentials and session secrets.
- Ask for an independent explanation, debugging exercise and trade-off answer under a changed assumption. Record dated evidence as pending, with hints or independent. Revisit gaps before dependent work. Track actual status separately in AIDE progress.

## Delivery stages

### Stage 1 — Polling between two browsers

**Vision level 1** · **Dependencies** None

Trace a message through a temporary shared room on loopback.

**Deliverables**

- Record native Windows setup, pinned Python dependencies, launch and pytest commands. Start with FastAPI, Uvicorn and plain browser JavaScript.
- Implement a bounded in-memory HTTP send and poll API with a sequence cursor, input limits and safe text rendering.

**Acceptance criteria**

- Exchange synthetic text both ways. Reject oversized input and show that restarting clears the room.
- Compare idle request counts and render delay at two polling intervals over equal runs. Draw both request paths and predict the effect of long polling.

### Stage 2 — Live exchange

**Vision level 2** · **Dependencies** 1

Push text between two connected profiles without polling.

**Deliverables**

- Keep the polling baseline reproducible. Add versioned WebSocket events, origin checks and an in-process registry.
- Bound each outbound queue, disconnect stalled readers and clean up on timeout or close.

**Acceptance criteria**

- Exchange text both ways without refresh. Reject malformed frames and stall one client while a healthy pair continues chatting.
- Measure queue depth and registry size before and after disconnect. Explain event loop scheduling and why a socket write cannot prove persistence.

### Stage 3 — Local accounts

**Vision level 3** · **Dependencies** 2

Let two people sign in separately and find a known handle.

**Deliverables**

- Add a local SQLite schema with stable account IDs, unique handles and maintained password hashing. Provide registration and exact lookup without listing accounts.
- Use revocable sessions with cookie protections, rotation, expiry and cross-site request checks. Disable the shared room in the account build.

**Acceptance criteria**

- Register in two profiles, reject a duplicate handle and resolve a peer. Reject anonymous lookup and untrusted socket origins.
- Open two sockets for one session. Verify zero active sockets for it after logout and again after expiry in a fresh run. Explain how identity survives a session change.

### Stage 4 — Private history

**Vision level 3** · **Dependencies** 3

Give a pair one persistent thread with a browser form and manually refreshed history.

**Deliverables**

- Enforce pair uniqueness and shared membership rules. Derive the sender from the session and use parameterized writes.
- Commit content, sender, thread, time, message ID and a stable per-thread order together. Page backwards by cursor with a server limit.

**Acceptance criteria**

- Open the pair concurrently in opposite directions and verify one thread. Deny a third account reads and writes. Force a failed transaction and verify no success response.
- Send concurrently across three pages and insert during pagination. Compare both recovered ID sequences after restart for gaps and repeats. Explain why timestamps can tie.

### Stage 5 — Local MVP

**Vision level 3** · **Dependencies** 4

Complete a private conversation without developer tools.

**Deliverables**

- Route live sends through the same authorization and transaction logic. Recheck session and membership before operations and delivery. Acknowledge only after commit, then attempt fan-out.
- Show pending, confirmed, failed and uncertain states. Offer manual reload and document server-readable plaintext, retention and the absence of automatic retry or receipts.

**Acceptance criteria**

- From an empty install run the full [release demonstration](vision.md#9-mvp-definition). Test third-party denial over HTTP and sockets, logout during use, failed writes and a lost reply after commit. Recover the latter by reload.
- Run the MVP checks below. Independently diagram send, commit, disconnect and recovery, then explain what changes if the process dies before fan-out.

**MVP checks**

- Use one loopback process, one SQLite database and separate browser profiles. Exchange 100 sequential small text messages while connected. Require 100 renders, report missing IDs separately and compare send-to-render p95 with the provisional target below 500 ms. Document the clock method and investigate misses before revising the target.
- Restart the server, sign back in and match both ordered histories against all committed IDs. Confirm no failed write was acknowledged. Render markup as literal text.
- Complete sign-in, recipient selection, composition, sending and history review by keyboard. Check labels, visible focus, non-color cues and screen reader announcements.
- Reproduce startup and automated tests from a clean checkout. Close the MVP only after product, engineering and independent learning checks pass.

### Stage 6 — Safe retries

**Vision level 4** · **Dependencies** 5

Resolve uncertain sends without duplicating a committed effect.

**Deliverables**

- Persist a client operation ID across retries and define its account scope, lifetime and conflict rules.
- Enforce uniqueness transactionally and return the original committed result on a matching authorized retry.

**Acceptance criteria**

- Drop a reply and race two retries. Verify one row and one visible message. Reject changed content under the same key.
- Send identical text with two new keys and count two effects. Explain the limit of deduplication after key expiry.

### Stage 7 — Reconnect and catch-up

**Vision level 4** · **Dependencies** 6

Recover missed text while new messages arrive.

**Deliverables**

- Track per-device conversation cursors and resume bounded history reads with reconnect backoff.
- Merge replay and live events by durable identity and advance only over reconciled history.

**Acceptance criteria**

- Disconnect one device, send during its absence and reconnect mid-burst. Interrupt replay and repeat with a second device on the account.
- Compare each recovered sequence with storage. Require zero missing committed IDs and zero duplicate visible effects. Explain how a premature cursor update loses events.

### Stage 8 — Small groups

**Vision level 5** · **Dependencies** 7

Let invited accounts share a bounded group thread.

**Deliverables**

- Add group creation, invitation, removal and explicit history visibility rules.
- Apply membership changes to reads, sends, replay and queued delivery. Document the cutoff for events already in flight.

**Acceptance criteria**

- Exchange group text, remove a member during fan-out and reconnect them. Verify zero newly authorized reads or sends after removal.
- Count recipient writes per send and trace the cutoff. Explain why previously received copies may remain.

### Stage 9 — Receipt states

**Vision level 5** · **Dependencies** 7

Distinguish commit, device receipt and reported viewing in direct chat.

**Deliverables**

- Define viewing consent, device aggregation and monotonic receipt transitions.
- Render accessible state labels and reconcile delayed acknowledgements across devices.

**Acceptance criteria**

- Test an offline device, repeated receipts and viewing disabled. Verify no read disclosure while disabled and zero state regressions.
- Measure receipt events per send and explain what each signal establishes about the recipient.

### Stage 10 — Single-process performance

**Vision level 6** · **Dependencies** 5

Identify the first bottleneck under a reproducible workload.

**Deliverables**

- Build a simulated client harness for 2, 10 and 100 users as headroom allows. Separate idle sockets, active senders and fan-out.
- Capture latency percentiles, throughput, errors, CPU, memory, loop lag, database waits, queue depth and generator headroom.

**Acceptance criteria**

- Increase one variable until a stop condition, then verify recovery and thread isolation. Repeat the same workload after one targeted change.
- Compare resource estimates to observations, inspect the relevant query plan or runtime trace and defend keeping or reverting the change. Label paging-limited runs inconclusive.

### Stage 11 — Two-server routing lab

**Vision level 7** · **Dependencies** 7, 10

Recover conversation history across a node failure.

**Deliverables**

- Run two local processes behind a proxy with shared durable storage. Pin peers apart and reproduce the registry miss.
- Add a cross-process signal for committed IDs and fetch authorized history on gaps. Keep the single-process launch path.

**Acceptance criteria**

- Verify bidirectional remote delivery, suppress a signal and stop one node mid-send. Reconnect through the survivor and reconcile all committed IDs without duplicates.
- Measure recovery time and explain why routing affinity alone cannot reach the other peer. Record whether the supported build benefits from distribution.

### Stage 12 — Notification worker lab

**Vision level 8** · **Dependencies** 7, 8

Keep slow in-app notification work off the send path.

**Deliverables**

- Write a durable job alongside a group message. Run a local worker with bounded retries and quarantine.
- Deduplicate in-app notices by recipient and event. Recheck membership before publication and display.

**Acceptance criteria**

- Stop the worker, enqueue messages, remove one recipient and resume. Replay a completed job and inject a failing job. Verify no duplicate or revoked notices and continued progress.
- Measure backlog drain time and send latency with and without the worker. Explain where an external side effect could repeat.

### Stage 13 — Backup and restore

**Vision level 9** · **Dependencies** 5

Recover a usable local installation from a protected backup.

**Deliverables**

- Declare tolerated downtime and data loss. Document backup access, expiry, key separation and recovery steps.
- Provide a repeatable restore into an empty isolated instance and a known set of committed IDs.

**Acceptance criteria**

- Restore, sign in, compare ordered history, deny an outsider and send again. Detect a damaged backup before replacing any working instance.
- Report elapsed recovery time and missing records against both limits. Explain which writes fall outside the backup window.

### Stage 14 — Failover lab

**Vision level 9** · **Dependencies** 11, 13

Test a storage outage when redundancy is under consideration.

**Deliverables**

- Use a disposable primary and replica with a documented single-writer failover procedure and explicit loss limits.
- Expose replication lag and reject operations when current authorization or writer ownership cannot be established.

**Acceptance criteria**

- Replicate a known conversation, isolate the primary and rehearse recovery. Verify no simultaneous writers and test revoked access after recovery.
- Compare observed loss and downtime to targets. Explain the availability cost of refusing ambiguous writes and retain the simpler baseline if appropriate.

### Stage 15 — Self-hosting rehearsal

**Vision level 10** · **Dependencies** 10, 11, 13

Prepare a versioned local release for a declared audience and feature set.

**Deliverables**

- Document workload, availability, security and recovery objectives, capacity and operating costs. Automate clean tests and versioned migrations.
- Rehearse trusted origins, HTTPS and secure sockets, protected configuration, abuse limits and secret rotation locally. Add symptom alerts linked to diagnostic steps.

**Acceptance criteria**

- Install from scratch, upgrade, induce overload, follow the alert procedure, roll back and restore. Verify access controls, history and agreed objectives after recovery.
- Record detection and recovery times. Defend two architectures and complete the closing review below before claiming support.

## Optional product increments

Choose one row per local iteration when a user need warrants it. Apply the same working agreement. Include chosen increments in the release rehearsal.

| Increment | Requires | Demonstration and decision |
| --- | --- | --- |
| Profiles and discovery | 5 | Rename a profile while preserving its thread. Opt in and out of discovery and verify zero hidden results. Explain stable identity. |
| Presence and typing | 7 | Expire transient indicators after abrupt disconnect. Measure stale time and verify outsiders see nothing. Justify the timeout. |
| Attachments | 8 | Share a size-limited file, reject oversized input and deny downloads after removal. Measure storage cost and explain retention. |
| Edits and deletion | 7 | Define version and tombstone rules first. Replay changes out of order on two devices and verify identical final views. Explain backup limits. |
| Search | 8 and lifecycle rules | Search as a member, then delete content or revoke access. Require zero unauthorized hits or snippets. Explain index freshness. |
| Push notification simulation | 12 | Use a local provider stub. Test opt-out, retries and revocation with zero plaintext previews. Document duplicate and provider trust risks. |
| External identity feasibility | 5 | Evaluate one provider per trial using current eligibility and a local mock. Test linking conflicts and recovery with local login intact. Assess Google and Facebook separately. Keep Instagram conditional on supported sign-in. |
| End-to-end encryption feasibility | 7 | Model device verification, key changes, loss, group removal and metadata. Walk through recovery with synthetic scenarios and list affected search, moderation and preview guarantees. Require established protocols, maintained libraries and expert review before implementation. |

## Closing review

Use the [vision completion criteria](vision.md#24-definition-of-project-completion). Require the measured bottleneck study and two-server failure lab even if the supported release stays on one host. Repeat relevant drills for any adopted workers or replicas. Keep larger failure-domain exercises conditional on resources and agreed objectives.

Independently trace a message, design its schema and protocol, estimate capacity, diagnose a failure and defend consistency, privacy and recovery decisions. Transfer the reasoning to a collaborative editor. Publish a retrospective linking the release evidence, known limits, accepted risks and deferred work. Separate theoretical capacity from measured results.
