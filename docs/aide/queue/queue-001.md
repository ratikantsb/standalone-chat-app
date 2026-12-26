# Queue 001 - Polling between two browsers

One developer week for [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers). Work in order on native Windows with one loopback process and synthetic text. Leave push, accounts and persistent history for later stages.

Apply the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy) to each item. Before coding, check prior knowledge, predict the result, compare alternatives against the baseline and agree on the learner's exercise. Review the attempt and record the observation, independent explanation and resulting decision in the linked work item.

### Item 001: Trace a local HTTP exchange
Serve a temporary text file on loopback with Python and inspect a successful request and a missing file in browser developer tools. Sketch both browsers' TCP/IP and HTTP paths to the proposed room. Predict which browser must initiate each request and what happens when the server stops.

### Item 002: Establish the Windows application baseline
Pin FastAPI, Uvicorn, pytest and test client dependencies in an isolated environment. Serve a minimal page on loopback and test the page and a missing route. Reproduce setup from a clean environment and document setup, launch, test naming and pytest commands in AGENTS.md. Explain which process owns the room.

### Item 003: Define the send and poll contract
Write example HTTP exchanges for sending text and reading messages after a sequence number. Specify text and room limits, initial and empty reads, invalid input and expired cursors. Walk two independent readers through a tiny example that overflows the room and justify the cursor rules against fetching the whole room.

### Item 004: Bound the temporary room
Implement the in-memory room with increasing sequence numbers and oldest-first eviction. Use pytest to check empty state, simultaneous appends and one append beyond capacity. Verify retained count and unique ordering, then explain how eviction affects a slow reader.

### Item 005: Accept validated HTTP sends
Connect the send route to the room and return the assigned sequence number. Test valid text, the exact size limit, oversized text and malformed input. Confirm rejected sends leave the room unchanged and explain what a successful response proves about delivery.

### Item 006: Read new messages by cursor
Implement the poll route. Use two test clients to check independent cursors, ordered results, an empty follow-up read and invalid or expired cursors. Verify one reader cannot consume another's messages and explain where each reader's position lives.

### Item 007: Send text from the browser
Add a plain JavaScript form with visible success and error feedback. Inspect the request and response for a valid send, then try oversized input and a stopped server. Verify failed sends preserve the draft and explain how HTTP rejection differs from a connection failure.

### Item 008: Display polled messages safely
Add adjustable polling with one request in flight per page. Advance the cursor after rendering text and surface failures. In two profiles, exchange messages both ways, including HTML-like text. Verify literal display, no duplicates on empty polls and no overlapping requests under throttling.

### Item 009: Verify restart behavior and diagnostics
Run the two-profile demo, stop and restart Uvicorn, then reload both pages. Verify zero old messages and a successful fresh exchange. Inspect success and failure logs for opaque request IDs and absence of synthetic message or secret markers. Document the replay steps and explain why a restart loses history.

### Item 010: Measure polling traffic and delivery delay
Repeat equal-duration idle and messaging trials at two polling intervals with both profiles visible. Hold the send schedule constant, count idle polls and measure send-to-render delay on a common clock. Record the setup, revision, results, failed trials and limits. Update both request diagrams, explain an unexpected delay and predict how long polling and push would change the results. Link dated tests, artifacts and learning ratings in [progress](../progress.md#stage-1--polling-between-two-browsers).
