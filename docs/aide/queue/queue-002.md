# Queue 002 - Live exchange

One developer week for [Stage 2](../roadmap.md#stage-2--live-exchange). Work in order on native Windows with one loopback worker and synthetic text. Keep polling available separately. Defer accounts, persistence, retries and catch-up.

Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy) and [working agreement](../roadmap.md#working-agreement) for each item. Record prior knowledge, the open question, alternatives, prediction and learner-owned exercise before coding. Review the attempt and link dated observations, an independent explanation and the resulting decision in the work item.

### Item 011: Verify the polling baseline for live exchange
Reconcile the [Stage 1 checklist](../progress.md#stage-1--polling-between-two-browsers) with evidence from items 001-010. Run pytest and replay a two-profile exchange and rejected send. Record the revision and reproduction commands. Retest remaining gaps before advancing and explain which polling costs push could remove.

### Item 012: Define versioned WebSocket events
Sketch the upgrade, send, broadcast and close paths. Specify versioned JSON examples, sender echo, text and frame limits, ordering and error behavior. Trace a valid send and an unknown version through two peers, count expected events and explain what a successful write proves.

### Item 013: Check origins during the WebSocket upgrade
Pin a compatible WebSocket backend and add a loopback endpoint with an explicit origin allowlist. Test an allowed browser origin, a missing origin and a wrong port. Record handshake outcomes in a live Windows run and explain why checking origin cannot establish identity.

### Item 014: Track active connections in one process
Register accepted sockets under opaque IDs and remove them on normal close or handler failure. Connect two test clients, close one and force an error on the other. Assert registry counts return from two to one to zero and explain why a second worker would see different state.

### Item 015: Validate incoming live messages
Parse the versioned events and reuse applicable HTTP text rules. Test the exact limit, oversized frames, malformed JSON, binary input and unsupported versions. Count accepted events and verify rejected input produces no broadcast or logged payload. Explain where each limit applies.

### Item 016: Broadcast through bounded per-connection queues
Give each connection a bounded outbound queue and one writer task. Test simultaneous sends to two peers and compare their event order. Force a full queue and verify the stalled peer disconnects without blocking the others. Explain the chosen capacity and overflow policy.

### Item 017: Detect and clean up stale sockets
Configure heartbeats and bounded waits for stalled writes. Compare a responsive idle client with a local test peer that stops answering pings without closing TCP. Measure cleanup time and verify registry entries, queues and writer tasks are released. Explain how this half-open case differs from a clean close.

### Item 018: Exchange live text in two browser profiles
Add a separate live mode with connection status, safe text rendering and visible send failures. Exchange HTML-like text both ways without refresh. Count one display per peer and zero poll requests. Stop the server, verify the disconnected state and explain what disappears on restart.

### Item 019: Measure slow-reader isolation
Run a healthy pair with a third reader, then deliberately stall its writer under the same bounded workload. Record queue depths, registry size and healthy delivery counts before, during and after eviction. Verify the pair keeps chatting and diagnostics omit synthetic text and secret markers. Explain how the measurements reveal isolation.

### Item 020: Compare scheduling and delivery delay
Repeat the [polling workload](../../experiments/010-polling.md) in live mode and compare idle traffic and render delay. In a separate local probe compare equal blocking and asynchronous waits while a second task runs. Explain when tasks, threads or processes help with I/O and CPU work. Update diagrams and replay instructions, then link results, failed trials, limits and learning ratings in [Stage 2 progress](../progress.md#stage-2--live-exchange).
