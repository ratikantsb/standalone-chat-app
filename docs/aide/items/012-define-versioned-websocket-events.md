# Item 012 — Define versioned WebSocket events

✅ Complete · [Queue 002](../queue/queue-002.md#item-012-define-versioned-websocket-events) · [Stage 2](../roadmap.md#stage-2--live-exchange)

## Description

Write the proposed live exchange contract in [websocket-events.md](../../architecture/websocket-events.md). Two browser implementers should be able to predict exactly what A and B receive when A sends text or uses an unsupported version. Keep the HTTP baseline runnable. Leave the endpoint, registry, validation code, writers and UI to items 013–018.

## Dependencies

Start from [Item 011](011-verify-polling-baseline-for-live-exchange.md#validation-results) and the [HTTP text rules](../../architecture/send-and-poll.md). Assume two connected profiles, synthetic text and one loopback worker. Exclude accounts, durable storage, retries and replay.

## Acceptance criteria

- [x] Diagram the HTTP upgrade, rejected handshake, live send, broadcast and close. Identify the initiator, connection state and recipients at each step.
- [x] Define the endpoint, version field, event types, directions, required fields, types and unknown-field policy. Include parseable JSON for a send, broadcast, unsupported version and any application error response.
- [x] Specify sender echo and how the UI avoids displaying the same send twice. Define the ordering seen by both peers when sends overlap and what happens if one peer closes.
- [x] Compare the HTTP limit of 500 Unicode code points with an explicit byte limit. Distinguish a frame from a reassembled message. State where each limit is enforced and cover fragmentation, multibyte text and JSON overhead.
- [x] For malformed JSON, unsupported versions or types, binary input, invalid text and oversize input, specify who receives an error, whether the connection closes and any close code. Rejected input produces zero chat broadcasts.
- [x] Trace valid and unsupported sends with separate counts for A and B. Explain what a completed socket write establishes and what evidence would be needed to claim receipt, rendering or persistence.

## Implementation steps

1. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Recall the HTTP 201 response and the two independent poll cursors. Ask the learner to predict the visible rows if A renders locally and also receives an echo.
2. Agree on a learner-owned trace before drafting examples. Compare sender echo with local rendering and compare reporting an unsupported version with closing the connection. Record the rationale and review the learner's attempt.
3. Draft the diagrams, event definitions, limits and error table. Label proposed behavior clearly. Keep each JSON example in its own fenced block. Put deliberately broken syntax in a text block.
4. Walk both traces against the tables. Change one assumption by disconnecting B after the server write but before rendering. Ask the learner to diagnose a missing row and explain which guarantees still hold.
5. Record the revision, observations, failed checks, corrections and dated learning ratings. Link the contract from this item and the results from progress.

## Testing strategy

Validate examples offline. Parsing checks syntax only. Compare every field and recipient with the contract by hand. Count chat events separately from error events and WebSocket control frames. Start each trace with two fresh connections so a prior close cannot affect the next result.

## Testing prerequisites

### Required services

None. No database, broker, Docker image, browser or running server is needed for the contract review.

### Environment configuration

Use Windows PowerShell at the repository root and Python 3.12. No ports, secrets, environment variables or new configuration files are required. For baseline checks use the existing virtual environment. If absent, run `python -m venv .venv` then `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

## Manual validation checklist

- [x] Build with `.\.venv\Scripts\python.exe -m compileall -q main.py room.py tests`.
- [x] With Uvicorn stopped run `.\.venv\Scripts\python.exe -m pytest -q`.
- [x] Services and application startup are N/A for the offline review. No WebSocket endpoint exists in this item.
- [x] Run the following PowerShell check from the repository root. Confirm the printed count matches all JSON examples.

```powershell
@'
import json, re
from pathlib import Path

doc = Path("docs/architecture/websocket-events.md").read_text(encoding="utf-8")
blocks = re.findall(r"^`{3}json[ \t]*\n(.*?)^`{3}[ \t]*$", doc, re.M | re.S)
assert len(blocks) >= 3
for block in blocks:
    assert isinstance(json.loads(block), dict)
print(len(blocks), "JSON objects parsed")
'@ | .\.venv\Scripts\python.exe -
```

- [x] Trace A sending to B, then repeat with only the version changed. Compare the predicted events, final connection states and visible rows against the diagrams.
- [x] Check 500 and 501 ASCII characters, a multibyte example and payloads exactly at and one byte beyond the proposed byte limit. Identify which rule applies first.
- [x] Verify links and diagram labels. Live health checks are N/A. If checking the unchanged HTTP app separately, run `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1` on free port 8000. Expect 200 HTML from `curl.exe -i http://127.0.0.1:8000/` in a second shell. Stop with Ctrl+C.

## Expected outcomes

All JSON objects parse, including the syntactically valid unsupported version. For one valid send B receives one chat event. A receives one if echo is enabled and zero otherwise. Each profile displays one row. An unsupported version adds zero rows to either profile. The trace accounts for the exact error or close action specified by the contract.

## Project-specific adaptations

Use offline traces and JSON checks in place of live WebSocket, database and UI validation. Keep simulated outcomes separate from measured results.

## Decisions & Trade-offs

- Use an 8192-byte transport budget across fragments before parsing. This fits 500 fully escaped supplementary characters with envelope space while bounding JSON padding. Verify backend enforcement in items 013 and 015.
- Keep the HTTP app unchanged. Item 011 measured 20 idle GETs in ten seconds at one-second polling across two readers. Push removes those polls at the cost of managing long-lived connections. Live latency remains unmeasured.

- Render broadcasts only to meet the learner's goal of N rows for N accepted sends. Local rendering feels faster but requires matching pending rows to echoes and reconciling server order. Echo adds a round trip and one outbound copy per send.
- Propose a sender-only v1 error for unsupported versions. A corrected send can reuse the connection. Closing would cut off repeated incompatible requests but force a new handshake. Revisit if peers repeatedly ignore errors.
- Use a worker-local sequence and per-peer writers so a slow peer cannot reorder healthy peers' streams. Multiple workers would need shared ordering.

## Validation Results

- [x] 31 December 2026, base 401596a, Python 3.12.10. Compilation passed. Sandboxed pytest stalled and was stopped. Outside the sandbox, pytest -q -o faulthandler_timeout=8 passed 44 tests in 1.22 s with one existing Starlette httpx deprecation warning.
- [x] Service and application startup — N/A for offline review
- [x] Database tables and seed data — N/A
- [x] Offline Python check parsed all four JSON objects. Compared fields with the schema and confirmed only v changes in the two inputs. Relative links and anchors passed. Reviewed diagram labels against the tables by hand.
- [x] Compact UTF-8 sends measured 531 and 532 bytes for 500 and 501 ASCII characters. Both fit the byte budget. Only the first passes the text rule. 500 emoji used 2031 bytes raw or 6031 escaped. Space-padding the valid example to 8192 and 8193 bytes preserved JSON equality. Predict acceptance at 8192 and Close 1009 before parsing at 8193. No live enforcement tested.
- [x] [Offline predictions](../../architecture/websocket-events.md#predicted-results) with fresh pairs. Valid gives A and B one chat and one row each, no errors. Unsupported gives only A one error and neither a chat or row. Both remain open in both cases with no Close frames. If B drops after write before display, A keeps its row and B has no row.
- [x] Screenshots — N/A, no UI changes
- 31 December 2026 learning review. With hints on duplicate rendering. The learner predicted N rows each. Reviewed how A appending locally and again on echo produces 2N for N sends by A. Independent retest pending.
- [ ] 31 December 2026. Version trade-off and disconnect diagnosis pending learner response. The proposed traces are design predictions, not learner ratings.

## Completion reminder

Update [progress](../progress.md#stage-2--live-exchange) for Item 012 from 📋 to 🚧 when execution starts and ✅ after verification. Link dated evidence and keep unresolved learning gaps visible.
