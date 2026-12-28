# Item 003: Define the send and poll contract

## Description

Write the Stage 1 HTTP contract in `docs/architecture/send-and-poll.md` and link it here. Give the server and browser implementers enough examples to agree on exactly what each reader sees when the temporary room fills up. Use synthetic text and one loopback process.

[Queue 001](../queue/queue-001.md#item-003-define-the-send-and-poll-contract) assigns room storage to item 004, HTTP handlers to 005–006 and browser behavior to 007–008. This item delivers a proposed contract and a worked trace. Leave the running application unchanged.

[Proposed HTTP contract and trace](../../architecture/send-and-poll.md)

## Acceptance criteria

- [x] Document the method, path, headers, query parameters, JSON field names and types, status and response body for each operation. Include complete examples of a successful send, a first read, a read after a sequence number and an empty follow-up.
- [x] Choose and justify a positive text limit and room capacity. Define the text counting unit, whitespace handling and how Unicode affects the limit. Include exact-limit and one-over-limit examples with reproducible counts.
- [x] Define the first sequence number, increasing allocation, oldest-first eviction and the meaning of a successful send. Explain whether that response proves another browser has displayed the text.
- [x] Give a status and example error body for malformed JSON, missing or wrongly typed text, blank and oversized text, and invalid, future or expired cursors. State which errors share a response. Rejected sends preserve the room and the next sequence number.
- [x] Define the difference between an omitted cursor and an explicit position. Cover an empty room, an initial read after eviction, an up-to-date reader, the last safe position before retained history and a reader who missed an evicted message. Specify how the browser signals a gap and resumes.
- [x] Show two independent readers, including a repeated request. Define when each browser advances its own cursor and how it handles a failed read. Describe restart behavior and any limits on detecting sequence reuse.
- [x] Compare the returned message counts for cursor reads and full-room reads on the same trace. Record the learner's explanation, review and resulting decisions.

## Dependencies

[Item 001](001-trace-local-http-exchange.md) covers HTTP failures. [Item 002](002-establish-windows-application-baseline.md) establishes a single FastAPI worker. Follow the [Stage 1 roadmap](../roadmap.md#stage-1--polling-between-two-browsers) and [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy).

## Implementation steps

1. Ask the learner to explain a sequence number and predict how one reader's poll affects another. Compare fetching the whole room with asking for changes. Agree on the learner's exercise before showing a worked answer.
2. Have the learner sketch a send and a poll using familiar HTTP conventions. Review the attempt together. Select concrete limits, field names, status codes and recovery rules. Record the alternatives and reasons below.
3. Write the contract with a short request and response pair for each distinct outcome. Put each JSON body in its own fenced `json` block so examples can be parsed locally. Label the routes as proposed.
4. Complete the trace below. Resolve contradictions between the examples, error rules and cursor updates. Link the reviewed contract and evidence from this item.
5. Ask the learner to diagnose a skipped message and repeat the boundary reasoning with a different capacity. Record independent answers, hints and remaining gaps.

## Testing strategy

### Two-reader exercise

Use a demonstration capacity of three, independent of the chosen application limit. Label accepted messages M1 through M5 in sequence order. Start both readers at the beginning of an empty room.

| Step | Action | What to record |
| --- | --- | --- |
| 1 | A and B read the empty room | Initial response and positions |
| 2 | Send M1, then let B read | B's saved position |
| 3 | Reject an oversized send, then accept M2 | Room and next sequence before and after rejection |
| 4 | A reads through M2 and repeats the same request | Replay result and B's unchanged position |
| 5 | Send M3, M4 and M5 while both readers pause | Retained sequence numbers after each send |
| 6 | A and B each poll from their saved positions | Which reader can catch up fully, which has a gap and why |
| 7 | Recover the delayed reader, then poll again without sending | Visible gap handling, final positions and empty result |
| 8 | Open a fresh browser with no cursor | Initial result compared with an expired cursor |

For every read, record the requested cursor, HTTP status, returned sequence numbers and both saved positions. Compare full-room and cursor payloads using the same send and poll schedule. Keep request counts separate from message counts.

## Testing prerequisites

### Required services

None. No database, Docker image, external API, Uvicorn process or listening port is needed. Use the existing Windows PowerShell and Python 3.12 installation for local document checks.

### Environment configuration

Run from the repository root. No environment variables, secrets, configuration files or new dependencies are required. Create the contract during execution before running these checks.

```powershell
Get-Content -Encoding UTF8 docs/architecture/send-and-poll.md
@'
import json
import re
from pathlib import Path

contract = Path("docs/architecture/send-and-poll.md").read_text(encoding="utf-8")
blocks = re.findall(r"^`{3}json\n(.*?)^`{3}$", contract, re.MULTILINE | re.DOTALL)
assert blocks and len(blocks) == contract.count("`" * 3 + "json")
for body in blocks:
    json.loads(body)
print(f"Parsed {len(blocks)} JSON examples")
'@ | python -
```

### Manual validation checklist

- [x] Build succeeds (N/A for this documentation change).
- [x] Tests pass. Run the JSON check above and review each parsed example against the declared schema and status.
- [x] Services started (N/A, offline review).
- [x] Application runs (N/A, no application changes or live endpoints required).
- [x] Feature verified. Replay all eight steps and compare the two retrieval strategies.
- [x] Data verified. Check the retained list, next sequence, response order and both cursors after each action. Recount the boundary text using the specified unit.
- [x] Health checks pass (N/A, no new health URL). Verify the contract link resolves and the document clearly identifies proposed behavior.

### Expected outcomes

All JSON blocks parse. Exactly five sends succeed. The rejected send consumes no sequence number. The final retained messages are M3, M4 and M5. A can still read every message after M2. B has missed M2 and must be able to detect that loss. Reading never removes a message. Once caught up, a successful poll returns zero messages and leaves the reader's position unchanged.

## Project-specific adaptations

Use offline examples and a state trace in place of live API checks. JSON parsing checks syntax only. Items 004–006 will turn the reviewed cases into executable tests. Preserve the distinction between temporary state and durable history.

## Validation Results

- [x] Service started: N/A
- [x] Application started successfully: N/A
- [x] Database tables verified: N/A
- [x] Seed data verified: N/A
- [x] API endpoints verified: proposed exchanges reviewed offline [contract](../../architecture/send-and-poll.md), 29 December 2026
- [x] Screenshots captured: N/A
- [x] Evidence recorded: 29 December 2026. All 13 JSON bodies parsed. Python replay verified every row of the [trace](../../architecture/send-and-poll.md#review-scenario), including the rejected send, saved positions, retention and responses. Ten GETs returned 14 records versus 20 on the same schedule. Verified the 500 and 501 code point examples and document paths. No failed checks.
- [x] Learning reviewed on 29 December 2026. The learner independently identified the benefit of incremental reads and the correct eviction boundary. With capacity four and M3–M6 retained, A can read everything after M2. B cannot recover M2 from the room.
- **Independent** — Save the cursor only after the fetched batch renders successfully.
- **With hints** — The learner predicted that advancing early loses all messages. In fact, a poll after 6 skips any unrendered entries through M6 and still returns M7 when it arrives. Retry from the previous saved position while the entries remain available. Recheck this failure case during item 008.

## Decisions & Trade-offs

27 December 2026 · Keep the exercise offline using synthetic messages and one process. Use a three-message room for the trace so each eviction can be checked by hand. Keep the actual Stage 1 capacity separate from this demonstration.

29 December 2026. The learner independently proposed POST and GET, a two-second interval, unique message IDs, independent reads and fetching changes to avoid rereading old messages. Keep the proposed paths and message field. Add an exclusive after parameter so the server knows each reader's position. Use ordered IDs because uniqueness alone cannot identify the next message. A 201 and message_id acknowledge a single append. Defer recipient IDs and delivery states until identity and receipt semantics exist.

Use 500 code points and 100 entries as adjustable teaching defaults. Code points are straightforward to count across Python and JavaScript, though a visible character may span several. Choose explicit gap reporting over silently returning a partial history. Compare the bandwidth trade-off by counting records, without claiming a measured byte saving.

## Completion reminder

Update [progress.md](../progress.md#stage-1--polling-between-two-browsers) for item 003 only (📋 → 🚧 → ✅). Link dated evidence when complete. Leave the Stage 1 API implementation checkbox open until the corresponding implementation work is verified.
