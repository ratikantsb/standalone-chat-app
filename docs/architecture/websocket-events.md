# WebSocket events for live exchange

[Item 012](../aide/items/012-define-versioned-websocket-events.md) defines the v1 protocol. The [HTTP baseline](send-and-poll.md) remains available separately. Use synthetic text, two browser profiles and one loopback worker. No accounts, history, durable storage, retries or replay.

## Opening and closing

[Item 013](../aide/items/013-check-websocket-origins.md#validation-results) implements the handshake. Each browser independently opens `ws://127.0.0.1:8000/ws`. For a valid HTTP/1.1 upgrade request require exactly one Origin matching `http://127.0.0.1:8000`. This checks the browser page origin and establishes no identity.

```mermaid
sequenceDiagram
    participant P as A or B
    participant S as Server
    P->>S: GET /?mode=live
    S-->>P: HTML with polling disabled in live mode
    P->>S: GET /ws with Upgrade (connecting)
    alt Repeated Origin headers
        S-->>P: HTTP 400 from backend (closed)
    else Missing or disallowed Origin
        S-->>P: HTTP 403 (closed, no WebSocket Close)
    else Allowed Origin
        S-->>P: HTTP 101 Switching Protocols (open)
        S->>S: Register socket under a fresh opaque ID
        Note over P,S: Validate sends and broadcast while open
        P->>S: Close 1000 (closing)
        S-->>P: Close 1000 (closed after transport shutdown)
    end
```

[Item 014](../aide/items/014-track-active-connections.md#validation-results) tracks each accepted socket under a worker-local UUID4. Rejections never enter the registry. On handler exit, including failure, the worker removes that entry in a finally block. A second worker would have a separate registry. [Live mode](../experiments/020-live.md) selects the socket before the polling scheduler starts.

Only the initiating profile participates. For a server-initiated close reverse the Close arrows. Stop accepting sends and remove the socket from future broadcasts on entering closing. Discard unsent queued events for that peer. Abrupt transport loss may skip both Close frames. The other peer stays open.

## Heartbeats and stalled writes

[Item 017](../aide/items/017-detect-and-clean-up-stale-sockets.md#validation-results) uses the launch options below. Uvicorn sends a Ping every 2 seconds and allows 2 seconds for the matching Pong. No chat traffic is required. A clean Close signals departure, while a half-open connection may leave the server waiting indefinitely for input. On a missing Pong the backend attempts Close 1011 and tears down the transport. Loss just after a Pong can take about 4 seconds to detect plus scheduling delay.

The application allows 2 seconds per data write. Timeout initiates 1013 even below queue capacity. On exit remove the peer, cancel and join outstanding tasks and discard queued events. Application Close writes have a separate 2-second deadline. The peer may never see a Close if the transport is blocked. These lab timings depend on a responsive event loop.

## Limits and validation order

[Item 015](../aide/items/015-validate-incoming-live-messages.md#validation-results) implements inbound validation and errors. [Item 016](../aide/items/016-broadcast-through-bounded-queues.md#validation-results) uses the accepted count as the broadcast sequence. Each peer has 16 waiting slots shared by chat and error events plus one write in flight. A full queue on enqueue removes that peer immediately, cancels its writer and initiates Close 1013.

Use this PowerShell command for live validation. Omitting the size and compression options leaves only the application check at 8192 bytes, after transport buffering.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --ws-max-size 8192 --ws-per-message-deflate false --ws-ping-interval 2 --ws-ping-timeout 2 --log-level warning
```

1. At the WebSocket backend disable compression and cap each frame payload and the cumulative reassembled data message at **8192 bytes**. Count UTF-8 payload bytes including JSON syntax, escapes and whitespace, excluding frame headers, mask keys and interleaved control frames. A message spans one data frame or an initial fragment plus continuations. Reject as soon as either cap is exceeded, before application parsing. Two fragments of 4096 and 4097 bytes fail together. A split UTF-8 character is legal across fragments.
2. For in-budget messages reject binary, then check UTF-8 across the whole text message at the backend. Parse one JSON value at the application. Validate the envelope, version, event type and fields in that order.
3. Apply the [HTTP text rules](send-and-poll.md) to decoded chat text. Require 1–500 Unicode code points, valid Unicode without lone surrogates, and at least one non-whitespace character per Python `str.isspace()`. Preserve surrounding spaces and count them. No normalization. In JavaScript count with `Array.from(text).length`.

The byte cap leaves room for 500 supplementary characters even as 6000 bytes of JSON surrogate escapes plus a compact envelope. Extra whitespace can still push valid short text over budget. HTTP's character check alone places no bound on input bytes. Serialize outgoing events compactly within the same budget.

## Event schema

Each text message carries one JSON object. All listed fields are required. Reject extra fields, duplicate keys and nonstandard JSON constants. Match names and string tokens case-sensitively. Integers exclude booleans, decimal points and exponents.

| Type | Direction | Complete fields |
| --- | --- | --- |
| `send` | Browser to server | `v` integer 1, `type` string `send`, `text` string |
| `chat` | Server to each active browser including sender | `v` integer 1, `type` string `chat`, `seq` positive integer, `text` unchanged string |
| `error` | Server to submitting browser only | `v` integer 1, `type` string `error`, `code` string from the rejection table |

Browsers discard invalid server events and show a protocol failure without appending a row or sending an error back.

## Ordering

Serialize acceptance in the single worker. Assign consecutive sequence numbers starting at 1 on startup and enqueue each chat to all currently open sockets before accepting the next. Preserve each sender's input order. Concurrent sends from different profiles can win in either order. If B wins sequence 7 and A gets 8, both healthy profiles see B then A. Use one FIFO queue and writer per socket. Errors consume no sequence numbers.

If a queue fills, close that peer with 1013 and continue serving the others. A disconnect after acceptance cannot retract another peer's copy. A new connection sees only subsequent broadcasts and may start above 1.

## Rejections

Use the first matching row. Every rejection produces zero chats and zero rows. B receives nothing and stays open when A submits rejected input. A Close is a control frame. An error is a v1 application message even for a version mismatch. Never include rejected payloads in errors or logs.

| A submits | Server sends only to A | A ends |
| --- | --- | --- |
| Frame or assembled payload over 8192 bytes | Close 1009 only | Closed |
| Binary message | Close 1003 only | Closed |
| Invalid UTF-8 text message | Close 1007 only | Closed |
| Malformed JSON or nonstandard constant | Error `invalid_json` | Open |
| Non-object, duplicate key, missing or non-integer v | Error `invalid_envelope` | Open |
| Integer v other than 1 | Error `unsupported_version` | Open |
| Missing or non-string type | Error `invalid_envelope` | Open |
| Type other than send, including chat or error | Error `unsupported_type` | Open |
| Extra field or missing text | Error `invalid_envelope` | Open |
| Non-string, empty, whitespace-only, lone surrogate or over 500 code points | Error `invalid_text` | Open |

## Two fresh traces

Start each case with A and B open, empty lists, healthy writers and no previous accepted sends. A submits once. Live mode never polls or appends on submit. Each browser appends one plain-text row per chat via `textContent` and displays errors separately. Identical intentional sends get distinct sequence numbers.

```mermaid
sequenceDiagram
    participant A as Browser A
    participant S as Server
    participant B as Browser B
    Note over A,B: Both open throughout either case
    A->>S: send
    alt v equals 1
        S->>S: Allocate sequence and enqueue both copies
        par Sender writer
            S-->>A: chat seq 1
            A->>A: Insert echo as text
        and Peer writer
            S-->>B: chat seq 1
            B->>B: Insert text and observe DOM timestamp
        end
    else v equals 2
        S-->>A: error unsupported_version
        Note over B: No event
    end
```

### Valid send from A

```json
{"v":1,"type":"send","text":"Hello"}
```

The server broadcasts this object once to each profile.

```json
{"v":1,"type":"chat","seq":1,"text":"Hello"}
```

### Unsupported send from A

```json
{"v":2,"type":"send","text":"Hello"}
```

Only A receives this response. Other application errors substitute the corresponding code.

```json
{"v":1,"type":"error","code":"unsupported_version"}
```

### Predicted results

Count inbound events after upgrade, excluding unrelated heartbeats.

| Case | Profile | Chats | Errors | Close frames | New rows | State |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Valid | A | 1 | 0 | 0 | 1 | Open |
| Valid | B | 1 | 0 | 0 | 1 | Open |
| Unsupported | A | 0 | 1 | 0 | 0 | Open |
| Unsupported | B | 0 | 0 | 0 | 0 | Open |

If B disconnects after the server write and before rendering, B adds zero rows and ends closed. A still gets one echo and remains open. A completed write establishes only local acceptance by the server's socket stack. B's receipt is unknown without a client message-handler trace or application acknowledgement for that sequence. Check the visible DOM for rendering. Persistence would require a durable commit and a read after restart. Live mode provides neither storage nor recovery of missed rows.
