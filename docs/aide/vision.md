# Standalone real-time chat — product and learning vision

**AIDE foundation · 27 December 2026 · Local-first, self-hostable, learner-led**

## 1. Project overview

Build an independent messaging service from scratch. The first release lets two people in separate browser profiles on one computer sign in, exchange private text in real time and recover their history after a restart. The long-term project investigates what it takes to operate that service reliably across devices, machines and failures.

A working product and the ability to independently explain, test, redesign and operate it carry equal weight. The first release corresponds to level 3. Levels 1 and 2 are learning experiments. Later levels are directions for inquiry, with scope governed by evidence.

## 2. Vision statement

Own the path from pressing Send to seeing a message on another device. At every stage, make it possible to answer where the message lives, who may see it, what could go wrong and how we know the system kept its promise.

## 3. Motivation and purpose

WhatsApp, Telegram, Slack and Discord inspire observable behaviors such as instant delivery, offline catch-up and synchronized history. Use these behaviors to form engineering questions. For instance, when a phone reconnects, how does it distinguish an unseen message from one it received before losing connectivity? Build and test an answer independently. Avoid claims about proprietary internals.

## 4. Product goals

- Make private conversation straightforward, responsive and recoverable. Show users what the service has actually confirmed.
- Keep the core service runnable by one person with control over identity, storage, routing and retention.
- Grow from local use toward a secure, accessible, observable deployment with a documented workload and tested recovery limits.
- Preserve a simple operating mode as experiments introduce additional infrastructure.

## 5. Learning goals

Build on nearly three years of Python web development, primarily Django, with less FastAPI experience. Use familiar REST, PostgreSQL, ORM, authentication, Celery, Docker and deployment concepts as starting points. Check understanding with predictions and demonstrations before spending time on introductory material.

Deepen understanding by tracing what frameworks normally handle. Compare a Django request with a long-lived asynchronous connection, an ORM query with its execution plan and a background job retry with a duplicated message. Graduate from explaining one request to defending a distributed design under changing workload, privacy, failure and cost constraints.

## 6. Target users

| User | Need | Evidence of value |
| --- | --- | --- |
| Individual developer and learner | Inspect internals and make independent design decisions | Can reproduce a failure and defend a fix without an assistant |
| Two local participants | Exchange private text and revisit it later | Can complete the conversation without developer tools |
| Later invited groups and multi-device users | Understand membership, delivery, privacy and synchronization | Can recover after an absence and explain message states |
| Self-hosting operator, initially the developer | Run, monitor, upgrade and recover the service economically | Can restore a usable instance from documented prerequisites and backups |

## 7. Functional requirements

- **Identity.** Register a local account, sign in and sign out. Distinguish a stable account identifier from mutable profile details. Resolve a known recipient without publishing a user directory.
- **Conversation.** Keep a single direct thread for a pair of accounts. Both participants can send and receive plain text while connected. Only authorized participants can access the thread through any interface.
- **History.** Store sender, conversation, server-assigned message identity, ordering information, time and content. Return bounded history in stable conversation order, including older pages. A timestamp alone cannot resolve concurrent sends reliably.
- **Feedback.** Show pending, server-confirmed and failed or uncertain sends distinctly. A server confirmation means the transaction committed. Later, delivered means an intended recipient device acknowledged receipt and read means a client reported viewing under a disclosed policy. Neither establishes human comprehension.
- **Recovery.** Initially restore committed history on explicit reload or sign-in. Later automate reconnect, replay and reconciliation across devices. Define how recent events, edits and deletions converge before exposing them.

## 8. Non-functional requirements

| Quality | Observable requirement |
| --- | --- |
| Correctness and durability | A committed message survives a normal process restart. A failed write cannot receive a success acknowledgement. Both participants see the same persisted order |
| Responsiveness | Provisional local budget of p95 below 500 ms from send action to recipient render across 100 connected, sequential small text sends on one machine. Report missing messages separately and revise the budget with evidence |
| Privacy and security | Reject unauthorized operations at every boundary. Keep content and secrets out of diagnostic output. Disclose trust boundaries |
| Usability and accessibility | Complete sign-in, compose, send and history review by keyboard. Provide visible focus, labelled controls and status cues independent of color. Check screen reader announcements |
| Resource use and scalability | Bound input, history pages and outbound buffering. Document workload, sustained throughput, saturation and degradation before claiming capacity |
| Maintainability and operability | Separate transport, business rules and storage. Reproduce setup and tests from a clean checkout. Define availability and recovery objectives before operating for others |

## 9. MVP definition

**Release boundary — two local browser users, two local accounts, one persistent private text conversation.** Run a single application process on loopback and a single local database. Use independent browser profiles to isolate sessions. Begin with an empty installation.

The release demonstration is complete when both people register, sign in, select each other by exact handle and exchange text in both directions without refreshing. After restarting the server and signing back in, both recover the same ordered history. A third test account cannot read or write the thread. Logging out ends live access. A disconnected browser reports uncertainty and can reload to check history.

Manual recovery is acceptable. History may contain messages written during an absence. The MVP makes no promise of automatic offline delivery, retry deduplication, recipient receipts, public hosting or end-to-end encryption. Private means access-controlled, with the server trusted to process plaintext.

## 10. Long-term product capabilities

| Scope | Capabilities | Reason for placement |
| --- | --- | --- |
| MVP | Local registration, authentication, exact-handle lookup, direct WebSocket text, durable history, server acknowledgement, access control and basic privacy | Smallest useful conversation that tests identity, transport and persistence together |
| Intermediate | Profiles and opt-in discovery, online/offline presence, typing, sent/delivered/read indicators, automatic reconnect, offline delivery and synchronization, small groups, in-app notifications | Builds on durable identity, membership, replay and clearly defined state |
| Advanced | Files and media, permission-aware search, edits and deletion, multi-device synchronization, push notifications, optional Google and Facebook SSO, horizontal scaling and distributed routing | Requires explicit policies for device state, content lifecycle, provider trust and cross-server coordination |
| Future | Instagram sign-in feasibility, end-to-end encryption, broader fault tolerance, high availability and disaster recovery across failure domains | Requires provider validation, security review or operational evidence beyond the local environment |

Evaluate each social provider against supported identity flows, eligibility, permissions, account linking and recovery at decision time. Treat Instagram as conditional on a suitable supported sign-in flow. Keep local accounts usable independently. Consider encryption constraints during early design even though encrypted messaging comes later.

## 11. Technical architecture vision

The first problem is to connect two authenticated browsers while preserving history across process restarts. An in-memory relay loses history. Separate services introduce remote failures before there is a distribution problem. Prefer one modular application with a relational store and replaceable transport and storage boundaries.

```mermaid
flowchart LR
    A[Browser A] <-->|HTTP and WebSocket| T
    B[Browser B] <-->|HTTP and WebSocket| T
    subgraph S[Single application process]
        T[HTTP and socket handlers] --> M[Session and conversation rules]
        M --> R[Live connection registry]
        R --> T
    end
    M <-->|Transactions and history| D[(SQLite)]
```

HTTP handles account operations and paged history. WebSockets carry live events and acknowledgements. Both use the same authorization rules. The database owns durable history. The registry only knows currently attached connections. A stopped process loses sockets, while committed records remain available.

For a send, authenticate the session, validate the event, check membership and commit a message with a stable order. Then acknowledge the sender and attempt live delivery. A crash between commit and either output explains the need for later replay. Avoid a global ordering guarantee across unrelated conversations.

## 12. Technology choices and justification

These are starting recommendations. Compare learning value, conceptual simplicity, maintenance, transferable industry practice, performance, scaling limits, operating effort and cost in context. Revisit a choice when evidence changes.

| When | Candidate and purpose | Alternative and decision trigger |
| --- | --- | --- |
| MVP | Python, FastAPI and a single ASGI server such as Uvicorn expose asynchronous request and socket handling in a familiar language | Django with Channels builds on existing expertise and integrated accounts. Prefer it if identity scaffolding dominates. Use maintained security components in either approach |
| MVP | Plain HTML, CSS and JavaScript expose browser events and socket state with little tooling | Adopt a UI framework if shared state and accessibility become hard to maintain |
| MVP | HTTP plus WebSockets for bidirectional events | Polling provides a measurable baseline. Server-sent events plus HTTP suit mostly one-way traffic |
| MVP | SQLite keeps relational transactions and SQL visible without a database service | PostgreSQL adds operational work but enables deeper concurrency, pooling and replication experiments when write contention or multiple hosts warrant it |
| MVP | Git, an isolated Python environment, recorded dependency versions, pytest and framework test clients for reproducibility | Standard-library unittest is viable. Prefer pytest fixtures for independent clients and disposable stores |
| Later | Docker and Compose for repeatable multi-service labs, Nginx for TLS termination and proxy routing | Native processes keep local memory use low. Compare Caddy if certificate operations dominate |
| Later | Redis for expiring presence, measured cache needs or cross-instance Pub/Sub signals | Keep in-process state until a second instance exposes a gap. Recover missed signals from durable storage |
| Later | Compare a database job table, Celery with RabbitMQ for work distribution and Kafka for retained event streams | Choose based on backlog, replay, ordering and consumer needs. Each extra service adds memory, monitoring and failure modes |
| Later | Prometheus and Grafana for historical metrics and dashboards | Start with structured logs and lightweight counters. Add tracing when service boundaries obscure latency |
| Conditional | Cloud infrastructure, infrastructure as code and Kubernetes for repeatable fleet management | Prefer local labs and a single host until recovery, scheduling or deployment needs justify ongoing cost |


## 13. Architecture evolution strategy

Levels describe capabilities and evidence. They can overlap or repeat. A progression criterion permits an experiment, never obliges a deployment. Keep the last working baseline for comparison.

| Level | Product and architecture | Problem solved and concept learned | New problem to investigate | Evidence for progressing |
| --- | --- | --- | --- | --- |
| 1. Local communication | Two browser clients exchange text through one HTTP process with temporary state | Trace requests, responses and polling through a shared server | Poll intervals trade delay for traffic | Draw both clients' requests and measure idle requests and delivery delay at two intervals |
| 2. Live chat | One process holds WebSockets and a connection registry | Push updates immediately and explain event loop scheduling | Stale sockets, slow readers and restart loss | Demonstrate two-way exchange, disconnect one peer and explain what vanished |
| 3. Persistent identity | Accounts, private threads and history in a relational store | Bind identity to sessions and commit messages transactionally | Commit can succeed while its acknowledgement disappears | Recover accepted history after restart, deny a third user and reproduce an ambiguous send |
| 4. Reliable delivery | Durable conversation log, retry identifiers, device cursors and catch-up | Recover missed messages and suppress duplicate effects | Live traffic can race replay, devices disagree about receipt state | Force a dropped acknowledgement and reconnect during new sends, then reconcile both histories |
| 5. Rich conversations | Groups, receipts, attachments and discovery behind explicit membership rules | Understand fan-out, background work and privacy boundaries | Removal, deletion and notification races | Demonstrate removal during delivery and define what each participant can still access |
| 6. Measured performance | Benchmark the single service and tune the limiting resource | Connect latency to query plans, contention and queue depth | Tuning can shift the bottleneck or compromise correctness | Repeat a workload before and after one change and explain whether another instance is justified |
| 7. Multiple servers | Route connections through a proxy to two instances sharing durable history | Observe why a local registry misses a remote recipient and test cross-node event routing | Stale ownership, missed events and node loss | Place peers on separate instances, kill one and verify recovery from history |
| 8. Asynchronous processing | Isolate slow work such as notifications with durable job handoff and workers | Separate interactive latency from side effects and understand redelivery | Backlogs, poison jobs and duplicate work | Stop and resume workers, measure drain time and show safe replay |
| 9. Resilience | Redundant service instances, replicated storage and tested restores | Reduce single points of failure and quantify failover | Partitions, stale reads and conflicting writers | Run controlled outages and compare actual data loss and recovery time with declared limits |
| 10. Production operation | Versioned deployments, monitoring, access controls and capacity budgets for a declared audience | Operate a supported service under realistic load | Cost, upgrades, abuse and incident response continue | Rehearse deployment, rollback and restore, defend guarantees and document residual risks |

## 14. Learning progression

Begin each topic with a prediction about a real message. Trace it, change one condition and explain the difference. Revisit the same message as architecture evolves.

- **Transport and runtime (1–2).** Follow a browser request through TCP/IP and HTTP, then compare polling, long polling and WebSockets. Separate transport ordering from application acknowledgement. Observe latency, heartbeats and half-open connections. Compare blocking and asynchronous handlers, tasks, threads and processes. Explain when concurrency helps and when CPU work needs parallelism.
- **Application boundaries (2–3).** Trace routing, validation, authentication, authorization, session expiry and errors. Compare REST resource operations with versioned socket events. Explain dependency management, separation of concerns and how a framework schedules a handler.
- **Data and correctness (3–4).** Model users, membership and messages with keys and constraints. Test ACID properties, isolation and concurrent writes. Compare offset and cursor pagination under insertions. Inspect SQL plans before indexing. Explain why a connection pool needs bounds.
- **Delivery semantics (4–5).** Contrast at-most-once attempts with at-least-once retries. Lose a reply after commit. Explain how an idempotency key can protect one database effect while an external notification may still repeat. Define the scope and lifetime of deduplication before discussing exactly-once semantics. Compare store-and-forward replay with per-device offline queues and fan-out on write with fan-out on read.
- **Scale and data ownership (6–8).** Compare vertical and horizontal growth, stateful sockets and stateless requests, sticky sessions and shared routing. Test cache invalidation, publish-subscribe, work queues and replayable streams. Contrast SQL and NoSQL using actual access patterns. Explore replication, partitioning, sharding and consistent hashing with skewed conversations before moving data.
- **Operations and failure (7–10).** Study distributed coordination, replication lag and failover. During a partition, identify which operations require strong consistency and which tolerate eventual convergence. Apply CAP to a concrete choice such as accepting a send when membership cannot be checked. Exercise backpressure, rate limits, graceful degradation and disaster recovery. Compare the operational costs of a modular monolith and microservices.
- **Throughout.** Pair high-level design (HLD) with low-level design (LLD), capacity arithmetic with measurements and security assumptions with negative tests. Learn Linux processes, ports, permissions and configuration before containers. Connect continuous integration to repeatable tests, then study deployment strategies, cloud costs, infrastructure as code and orchestration through reproducibility problems.

## 15. Development and mentoring philosophy

**Learning is a deliverable.** Future assistants act as mentor, senior engineer, system design instructor and reviewer. Apply this cycle to every major feature, milestone and architectural change. Scale the length of the explanation to the learner's experience while preserving each step.

1. **Frame the problem.** Describe the observed behavior, cause, user impact and consequences of leaving it alone. Identify the requirement and what evidence would change the diagnosis.
2. **Build the mental model.** Check prerequisites, explain internals and relate them to a familiar system without assuming knowledge of a commercial implementation. Ask the learner to predict an outcome.
3. **Explore before deciding.** Compare credible alternatives including keeping the current design. Assess correctness, latency, scale, maintenance, operational effort and cost. Explain the proposed choice, assumptions, downsides and reconsideration trigger before making a significant decision.
4. **Explain before coding.** Walk through data flow, interfaces, failure paths and relevant language or framework behavior. Offer a meaningful portion for independent work. Give hints progressively, work in small runnable increments and review reasoning, readability, tests and edge cases. Avoid unexplained code dumps.
5. **Verify and experiment after implementation.** Demonstrate expected behavior, concurrency and a controlled failure. Record the baseline, prediction, observations, overhead and limitations. Distinguish measured results from hypotheses.
6. **Validate knowledge.** Ask for a diagram or explanation in the learner's words, an independent exercise, a debugging challenge and an interview-style trade-off question. Record gaps and revisit missing prerequisites before dependent advanced work. Mark unanswered questions pending. Passing tests alone cannot establish understanding.

For example, ask why a sender might see a timeout while the recipient sees a message. Have the learner draw the commit and reply boundary, interrupt the reply, diagnose a duplicate and defend a retry design when two devices send identical text. A strong explanation distinguishes two intentional sends from one retried operation.

## 16. Scalability and capacity planning

Count concurrent users separately from connected devices, active senders and messages per second. These are learning scenarios, never capacity claims. Local feasibility depends on hardware, workload and whether the load generator competes with the server.

| Concurrent users | Default setting | Question worth answering |
| ---: | --- | --- |
| 2 | Local, separate browser profiles | Can both people trace the same message and agree on state? |
| 10 | Local, mostly simulated | Do overlapping conversations remain isolated during disconnects? |
| 100 | Local automated load | How do active sends differ from idle sockets in resource use? |
| 1,000 | Conditional local stretch test | Does the generator, OS, event loop or storage saturate first? |
| 10,000 | Plan for separate generators and additional hosts | How do connection churn, fan-out and queue limits affect tail latency? |
| 100,000 | Design exercise unless a funded multi-host lab exists | How much spare capacity is required when one node fails? |
| 1,000,000 | Theoretical system design | How would regions, hot groups, storage growth, bandwidth and failure domains affect cost and guarantees? |

**Worked estimate.** Suppose 1,000 users average 1.2 connected devices each. If 20% send once every ten seconds, expect 1,200 sockets and 20 incoming messages per second. With three destination sockets per message and 1 KiB per event, payload egress is 60 KiB/s. A continuous day at 20 writes/s and 1 KiB per stored record adds about 1.65 GiB before indexes, backups or replicas. A burst ten times as large needs 600 KiB/s of payload egress at the same fan-out. Account separately for protocol overhead, acknowledgements, heartbeats, media, retries and reconnect replay.

Estimate connection memory from the change in resident memory divided by added connections under stable load. Add baseline memory and bounded buffers. Estimate CPU demand from measured CPU time per operation times operations per second. Compare disk writes, network throughput and queue growth with measured sustainable rates. Size storage from retention, replication and backup policy. Model peak groups separately from averages.

Increase one variable at a time. Record p50, p95 and p99 latency, throughput, errors, CPU, memory, open sockets, event loop lag, database waits and queue depth. Check generator headroom. Locate the first saturated resource, test the smallest change and repeat the same workload. Consider a bigger host or query change before introducing coordination. A new user count alone never triggers a rewrite.

## 17. Security and privacy principles

- Keep early experiments on loopback with synthetic data. Before network exposure require HTTPS and secure WebSockets, protected secrets, explicit trusted origins, abuse limits and a reviewed deployment configuration.
- Use maintained password hashing libraries with Argon2id as the first candidate. Protect browser sessions with appropriate cookie flags, expiry, rotation, logout invalidation and cross-site request protections. Recheck session validity on long-lived connections. Compare tokens against revocable sessions when additional clients need them.
- Derive sender identity from the session. Authenticate the connection, validate origin and authorize every operation against current membership. Reject malformed or oversized events, use parameterized queries and render user text safely. Bound per-user and per-connection resource use.
- Minimize profile visibility, presence disclosure, receipt data and retention. Document deletion, archival, backup expiry and who can access stored content. Protect disks and backups, keep keys separate and rehearse rotation and recovery. Exclude message bodies, credentials and session secrets from telemetry.
- State clearly when operators can read messages. Before end-to-end encryption, define threats, device verification, key changes, lost-device recovery, group membership changes and metadata exposure. Use established protocols and maintained libraries with expert review. Revisit server search, notification previews, moderation and history recovery before promising encrypted equivalents. Never design custom cryptography.

Use the [OWASP password storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) and [WebSocket security guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html) as review references.

## 18. Testing and experimentation strategy

| Evidence | What it should reveal |
| --- | --- |
| Unit tests | Authorization rules, validation, state transitions and duplicate handling |
| Integration and WebSocket tests | Real transactions, session expiry, malformed events, ordering, disconnects and replay |
| End-to-end browser checks | Two users exchanging text, keyboard navigation, readable failures and history after restart |
| Load, stress and sustained runs | Capacity at an agreed latency budget, overload behavior, leaks and recovery after load subsides |
| Controlled failure drills | Effects of process termination, slow peers, unavailable storage, delayed events, worker loss and network partitions |
| Operational rehearsals | Clean deployment, migration, rollback, backup restoration and alert usefulness |

Use isolated instances, disposable data and explicit stop conditions. For each significant experiment record revision, environment, dataset, workload, hypothesis, baseline, changed variable, repetitions, result and interpretation. Include unsuccessful trials. Correlate structured logs by opaque event identifiers, add metrics for user-visible symptoms and introduce distributed traces when requests cross processes. Each alert should identify an actionable symptom and link to a diagnostic procedure.

## 19. Documentation strategy

Use Markdown with relative links and Mermaid for sequence, component, data flow and architecture evolution diagrams. Keep each fact in one authoritative location. The following paths describe future ownership and do not require empty files.

| Location | Authoritative content |
| --- | --- |
| `docs/aide/vision.md` | Durable purpose, scope, principles and completion tests |
| `docs/aide/roadmap.md`, `progress.md`, `queue/`, `items/` under `docs/aide/` | Stages, actual status, prioritized work and individual work agreements respectively |
| `specs/<feature>/` | Spec Kit feature requirements, plans, research, models, contracts and tasks when used. Link from AIDE items |
| `docs/product/` | Current user and self-hosting guides, privacy expectations and limitations |
| `docs/architecture/` | Current HLD, cross-feature LLD, diagrams, evolution and decision records in `adr/`. Link to canonical schemas, migrations, API contracts and WebSocket event definitions |
| `docs/learning/` | Concept notes, glossary, dated journal, learner explanations, unresolved questions and interview practice |
| `docs/experiments/` and `docs/operations/` | Reproducible benchmark reports and failure analyses, recovery procedures and engineering retrospectives |

Link the work item, decision, experiment and learner explanation in both directions where useful. Record context, options, consequences and revisit triggers in architecture decision records (ADRs). Supersede obsolete decisions while preserving their reasoning. Update affected contracts and diagrams alongside behavior. Keep status in AIDE progress and sensitive logs outside version control.

## 20. Constraints and assumptions

One developer works incrementally on a 64-bit Windows PC with an Intel Core i5-1035G1 and 8 GB RAM. Start with native Python and browser profiles. Leave headroom for the OS and editor, use simulated clients for load and monitor paging before interpreting latency. Docker and WSL availability need no assumption for the MVP. Prefer free, open-source tooling. Estimate and agree costs before any paid experiment. No fixed deadlines or implied public release.

## 21. Risks and mitigation strategies

| Warning sign | Response |
| --- | --- |
| Infrastructure grows faster than usable chat | Return to the smallest end-to-end conversation and isolate experiments |
| The learner can run generated code but cannot explain it | Pause dependent work, trace one path and have the learner reconstruct a key decision or implementation with hints |
| Duplicate messages or missing history appear after timeouts | Compare persisted IDs with acknowledgements and replay cursors under controlled interruption |
| Private data escapes via search, logs or notifications | Test revoked membership across every surface, minimize metadata and audit diagnostics |
| Load results fluctuate as the laptop starts paging | Reduce background services, separate generator limits and label inconclusive results |
| External identity or encryption changes product assumptions | Preserve local login, document provider dependencies and reassess recovery and search before commitment |
| A single operator cannot reproduce recovery | Simplify dependencies, preserve versioned configuration and rehearse restoration on a clean instance |

## 22. Explicit exclusions and non-goals

- Managed chat backends would hide the lifecycle this project exists to teach. Commodity infrastructure and maintained libraries remain appropriate.
- Commercial feature parity, voice and video, native mobile clients, monetization and public social feeds would dilute the messaging focus.
- Custom cryptographic protocols, universal exactly-once claims and untested availability promises would create unjustified confidence.
- Running every candidate technology, operating a million-user service and adopting microservices by default would make cost and complexity goals in themselves.
- This vision sets direction. Scheduling, feature specifications, implementation tasks and live status belong to later workflows.

## 23. Measurable success criteria

| Dimension | Evidence required |
| --- | --- |
| Product | Pass every MVP demonstration in section 9. Deliver all 100 messages in the connected baseline, report p95 against section 8 and reconcile persisted IDs after restart. Pass keyboard and unauthorized-access checks. At level 4, replay after interrupted delivery with zero missing committed IDs and zero duplicate visible effects in the declared test set |
| Engineering | Reproduce startup and automated tests from a clean checkout. Cover every critical guarantee with a positive and applicable failure test. Link each significant decision to alternatives and each major implementation to an experiment. For a supported deployment, demonstrate upgrade, rollback and restore within declared recovery limits |
| Learning | Independently draw and narrate a message lifecycle, design a schema and protocol, estimate capacity, diagnose a concurrency or networking failure and defend two competing architectures. Explain consistency, retries, security and failure domains under interview questioning. Transfer the reasoning to a different system such as a collaborative editor |

Assess each learning outcome as **pending**, **with hints** or **independent**, with a dated example. For independent credit, change one assumption and ask the learner to revise the design without a supplied solution. Record where reasoning failed and retest after practice.

## 24. Definition of project completion

The MVP closes when the local product demonstration, applicable engineering checks and independent explanation of the send, commit and recovery paths all pass. Record outstanding learning gaps even if code is ready.

The long-term project can close when a declared self-hosted release supports the agreed feature set, meets its published performance, security and recovery objectives, and can be deployed and restored from its documentation. Require a measured bottleneck investigation, a working multi-instance routing and failure experiment, and an independent design review covering all learning outcomes in section 23. A lab can demonstrate distributed behavior while the supported deployment remains simple.

Publish a final retrospective linking evidence, known limits, accepted risks and deliberately deferred capabilities. Label theoretical capacity separately. Optional providers and unneeded infrastructure do not block completion. Reopen scope when a new product need or learning question warrants it.

## 25. Principles for future roadmap and work item creation

- Use the AIDE roadmap to sequence user outcomes and learning prerequisites. Keep experiments distinguishable from supported features. Favor small increments that can be demonstrated and reversed.
- Give every significant item both a user or system outcome and a learning outcome. State prior knowledge, the open question, scope exclusions, design alternatives, evidence required and the decision that evidence will inform.
- Follow section 15 before decisions and after implementation. **Explain internals first, then let the learner implement key parts with hints and review.** Agree on the learner-owned portion before supplying a solution. Review their reasoning and code before offering a worked alternative.
- Include a normal case, a failure or concurrency case, a measurable observation and an independent explanation. Link existing Spec Kit artifacts. Keep unfinished validation visible in progress tracking.
- Advance on demonstrated understanding and product evidence. A result showing that the simpler design remains adequate is a successful experiment.
