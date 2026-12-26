# Standalone Chat App Constitution

## Core Principles

### I. Learner ownership

Every significant work item MUST pair an observable product or system outcome with a skill
the learner can demonstrate independently. Before supplying a solution, mentors MUST explain
the relevant internals, invite a prediction and agree with the learner on a meaningful part
for them to implement. Mentors MUST offer progressive hints and review the learner's reasoning
and code before showing a worked alternative. A passing test establishes software behavior.
Independent diagnosis and redesign establish understanding.

### II. Local operation

One developer MUST be able to run the core service and its tests from a clean checkout using
documented prerequisites and dependency versions. The MVP MUST run on loopback with one
application process and one local relational database, without requiring containers or cloud
services. Keep transport, business rules and storage separate so the learner can trace and
replace each part. The project MUST retain control of local identity, routing, storage and
retention. Managed chat backends hide those decisions and MUST NOT replace the core service.

### III. Message guarantees

Each message state MUST correspond to an observable event. For persistent chat, the server
MUST assign a stable message ID and a deterministic order within each conversation. It MUST
commit the write before confirming success or attempting live delivery. Both participants
MUST recover the same order across bounded pages and process restarts. Timestamps alone
cannot resolve concurrent sends.

Clients MUST distinguish pending, confirmed, failed and uncertain sends. A lost reply can
follow a successful commit. The client MUST let the sender check history and MUST NOT infer
recipient delivery or reading from a server confirmation. Any stronger guarantee MUST have
a defined scope and a failure test before users can rely on it.

### IV. Privacy at every boundary

Private chat MUST derive identity from a valid session and check current membership for
every operation across HTTP and WebSockets. Validate socket origins, recheck long-lived
sessions and revoke live access on logout or expiry. Reject malformed or oversized input,
bound outbound buffers and render text safely. Diagnostics MUST exclude message content,
credentials and session secrets.

The MVP MUST disclose that the server processes plaintext. Use maintained authentication
and cryptographic libraries. Custom cryptography is prohibited. Early experiments MUST use
synthetic data on loopback. Network exposure requires reviewed configuration, HTTPS, secure
WebSockets, explicit trusted origins, protected secrets and abuse limits.

### V. Evidence before expansion

Each significant design decision MUST compare the current approach with credible alternatives
and record the trade-offs, assumptions and evidence that would change the choice. Consider
correctness, learning value, latency, resource use, maintenance, operating effort and cost.
Preserve a runnable baseline when experimenting. Agree on costs before paid experiments.

Capacity claims MUST identify the workload, environment, sustained throughput, latency,
errors and first limiting resource. Separate estimates from measurements and check whether
the load generator or host paging distorted results. A projected user count alone cannot
justify a rewrite. A result that supports keeping the simpler design is useful evidence.

## Engineering and Learning Workflow

Apply the following cycle to each major feature, milestone and architectural change, as
described in the [project vision](../../docs/aide/vision.md#15-development-and-mentoring-philosophy).

1. **Frame the problem.** State the observed behavior, suspected cause, user impact, scope
   exclusions and evidence that could disprove the diagnosis.
2. **Trace one message.** Check prerequisites against familiar concepts. Ask the learner
   to predict what changes when one condition varies.
3. **Decide.** Compare options before coding. Record significant decisions and revisit
   triggers in an architecture decision record. Link it to the work item and feature plan.
4. **Build in runnable steps.** Explain the data flow, interfaces and failure paths. Follow
   Principle I for the learner's portion. Update affected contracts and diagrams with the code.
5. **Experiment.** Demonstrate normal behavior, concurrency and a controlled failure using
   isolated data and explicit stop conditions. Record revision, environment, workload,
   baseline, prediction, changed variable, repetitions, observations, overhead and limits.
   Include unsuccessful trials.
6. **Check understanding.** Request a diagram or explanation, an independent exercise, a
   debugging challenge and a trade-off defense. Record a dated example for each outcome as
   **pending**, **with hints** or **independent**. Unanswered questions remain pending.
   Independent credit requires adapting to a changed assumption without a supplied solution.
   Revisit missing prerequisites and retest before advancing dependent work.

## Release Evidence

Each critical guarantee MUST have a positive test and an applicable failure test. Reviewers
MUST distinguish learning experiments at levels 1 and 2 from the level 3 MVP. Closing the
MVP requires all of the following evidence from the [vision](../../docs/aide/vision.md).

- From an empty installation, two separate browser profiles register, sign in, find each
  other by exact handle and exchange live text both ways in one thread without refresh.
  After restart and sign-in, both recover the same ordered message IDs.
- A third account cannot read or write the thread. Logout ends live access. A failed write
  receives no success acknowledgement. A dropped reply produces uncertainty that the sender
  can investigate by reloading history.
- Both users can sign in, compose, send and review history by keyboard. Verify visible focus,
  labelled controls, status cues independent of color and screen reader announcements.
- Deliver all 100 sequential small text messages between connected local clients. Report
  missing messages separately, compare send-to-render p95 with the provisional target below
  500 ms and reconcile persisted IDs after restart. Document evidence for any target change.
- Reproduce startup and automated tests from a clean checkout. The learner independently
  explains the send, commit and recovery paths. Record outstanding gaps in AIDE progress.

Before supporting other users, define availability and recovery objectives and rehearse
upgrade, rollback and restore against them. Later capabilities remain conditional on evidence.
Long-term completion MUST meet the product, operational and independent design review criteria
in sections 23 and 24 of the vision.

## Governance

This constitution governs project decisions. Plans MUST identify applicable principles and
how they will be tested. Change reviews MUST link the relevant work item, verification results
and learning evidence, and flag unmet requirements before declaring completion. Keep status
in AIDE progress and link to the authoritative decision, experiment and learning records.

To amend a rule, propose the wording, rationale, affected work and migration steps. The
project maintainer MUST review and approve the amendment before it takes effect. Resolve
conflicts by revising the work or adopting an amendment. Record the version and amendment
date, preserve the ratification date and identify affected plans for review.

Use a MAJOR increment for incompatible changes or removal of principles, MINOR for new
principles or material additions, and PATCH for clarifications that leave obligations intact.

**Version**: 1.0.0 | **Ratified**: 2026-12-27 | **Last Amended**: 2026-12-27
