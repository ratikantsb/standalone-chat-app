# Item 015 — Validate incoming live messages

✅ Complete · [Queue 002](../queue/queue-002.md#item-015-validate-incoming-live-messages)

## Description

Replace the temporary data close with a receive loop. Validate each message before accepting it. Keep polling separate and defer all chat delivery to item 016.

## Dependencies

[Event contract](../../architecture/websocket-events.md), [registry](014-track-active-connections.md) and [HTTP rules](../../architecture/send-and-poll.md).

## Acceptance criteria

- [x] Accept only strict v1 sends. Share decoded text validation with HTTP and count accepted events without retaining payloads.
- [x] Return sender-only errors for invalid JSON, envelopes, versions, types and text. Keep the connection usable. Reject binary, invalid UTF-8 and oversize messages with appropriate close codes.
- [x] Verify exact limits, fragmentation, no rejected broadcasts, no logged payloads and cleanup. Preserve prior checks.

## Implementation steps

1. Recall the two-peer registry. Predict what happens to 500 emoji, 501 ASCII characters and 8193 padded bytes split across frames.
2. Compare application-only validation with transport enforcement. Configure the backend and implement the parser and receive loop.
3. Check counts with two clients and compare actual wire results with the contract.

## Testing strategy

Exercise schema and recovery with TestClient. Use real loopback sockets for transport checks. Inspect diagnostics for a synthetic marker and check that the other client stays silent.

## Testing prerequisites

### Required services

One Uvicorn 0.58.0 worker using websockets 16.0. No database, broker, Docker or external services.

### Environment configuration

Windows PowerShell, Python 3.12, free loopback port 8000. No environment variables, secrets or new configuration. Create a missing environment with `python -m venv .venv`. Set `$python = '.\.venv\Scripts\python.exe'` and run `& $python -m pip install -r requirements.txt`.

### Manual validation checklist

- [x] Run `& $python -m pip check` and `& $python -m compileall -q main.py room.py tests`.
- [x] With the app stopped run `& $python -m pytest -q`.
- [x] Start the application with `& $python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --ws-max-size 8192 --ws-per-message-deflate false --log-level warning`.
- [x] From another shell run `.\.venv\Scripts\python.exe docs/experiments/015-validation.py`. Check responses, peer silence and server logs. Verify counts in pytest.
- [x] Check `curl.exe -i http://127.0.0.1:8000/` and repeat for /missing. Stop with Ctrl+C.

### Expected outcomes

200 HTML and 404 for /missing. Accept 500 code points within 8192 bytes. Reject 501 points with invalid_text. Close on binary (1003), bad UTF-8 (1007) and 8193 bytes (1009).

## Project-specific adaptations

Count admissions in process without a diagnostic API. No UI or durable data.

## Decisions & Trade-offs

- Learner has traced two connected peers. Exercise offered before coding: identify which layer handles each boundary and whether B sees anything.
- Item 014 closed all data with 1008. Keep a receive loop instead so the sender can correct application errors. Count valid sends locally with no acknowledgement or stored text until item 016.
- Configure SansIO to bound reassembly with compression disabled. Repeat the byte check at the application boundary for TestClient and alternate launch commands. That fallback runs too late to limit transport buffering.

## Validation Results

- [x] Service and application started
- [x] Database tables and seed data — N/A
- [x] API and validation evidence
- [x] Screenshots — N/A

31 December 2026, Windows Python 3.12.10, base d70609b plus item 015. Dependency and compile checks passed. The first run passed 72 tests and failed one because the nested array fixture was valid JSON. Changed it to an unterminated array. Final run passed 73 tests in 2.70 s with the existing Starlette httpx warning.

- Each of 17 rejection cases left the count unchanged, then accepted three sends on the same socket including 500 ASCII characters and 500 emoji padded to 8192 bytes. The final invalid envelope added zero. Oversized text and binary added zero.
- Two live probe runs using one worker each. GET / returned 200 and /missing 404. Single and fragmented 8192-byte sends kept A usable. Malformed JSON, v2 and 501 characters produced the expected sender errors. Fresh senders closed with 1003 for binary, 1007 for malformed UTF-8 and 1009 for both single and fragmented 8193-byte messages. B received nothing during the probe including a final 250 ms observation. Workers stopped.
- The first run exposed an offending byte and offset in a Uvicorn traceback. A narrow lifespan logging filter keeps the diagnostic and removes exception details. The rerun showed no payload marker or byte details. Recheck the diagnostic when upgrading Uvicorn.
- Learning review, 31 December 2026. Independent on application versus transport limits. Reviewed Unicode code points, JSON overhead, fragmentation and close behavior with hints. Independent retest pending on why a short text can still exceed the byte cap.

## Completion reminder

Update only item 015 in [progress](../progress.md#stage-2--live-exchange) from 📋 to 🚧 to ✅ and link evidence.
