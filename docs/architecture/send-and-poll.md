# Stage 1 send and poll contract

**Contract from [item 003](../aide/items/003-define-send-and-poll-contract.md).** The base URL is `http://127.0.0.1:8000`. The temporary room, [send route](../aide/items/005-accept-validated-http-sends.md) and [poll route](../aide/items/006-read-new-messages-by-cursor.md) are implemented.

Use synthetic text on loopback. Keep one Uvicorn worker. Restarting it clears the room. Reload both browser pages after a known restart, as required by [item 009](../aide/queue/queue-001.md#item-009-verify-restart-behavior-and-diagnostics).

## Request paths

Both pages can initiate either path. Each uses HTTP over TCP/IP on loopback port 8000. A browser can reuse a connection across requests. The [timing experiment](../experiments/010-polling.md) measures across both paths.

### Send from A

```mermaid
sequenceDiagram
    participant A as Browser A
    participant S as Uvicorn and FastAPI
    participant R as In-memory room
    Note over A: Start timing on form submission
    A->>S: POST /message/send/ with JSON
    alt Valid message
        S->>R: Allocate ID and append under lock
        R-->>S: Assigned ID
        S-->>A: 201 with message_id
        Note over A: Clear draft, keep poll cursor
    else Invalid text
        S-->>A: 422 with error
        Note over A: Preserve draft
    end
```

### Read from B

```mermaid
sequenceDiagram
    participant B as Browser B
    participant S as Uvicorn and FastAPI
    participant R as In-memory room
    B->>S: GET /message/fetch-new/ without query
    S->>R: Capture snapshot
    R-->>S: Retained records
    S-->>B: 200 with messages and next_after
    loop After previous read completes
        Note over B: Wait selected interval
        B->>S: GET /message/fetch-new/?after=N
        S->>R: Capture snapshot
        R-->>S: Records and latest ID
        alt Valid cursor
            S-->>B: 200 with newer records or empty array
            Note over B: Insert text, then save next_after
            Note over B: Observer timestamps first matching insertion
        else Future or expired cursor
            S-->>B: 409 or 410
            Note over B: Warn and resume with a fresh snapshot
        end
    end
```

## Wire conventions

Every example uses HTTP/1.1 with `Host: 127.0.0.1:8000` and `Accept: application/json`. POST requests and all responses use `Content-Type: application/json` with UTF-8 bodies. GET requests have no body. Send `Cache-Control: no-store` on responses so polling observes current state. Each example below gives the request line, status and complete JSON bodies using these shared headers.

## Send

`POST /message/send/ HTTP/1.1` accepts exactly one string field, `message`. Everyone uses one room. There is no recipient lookup.

```json
{"message":"Hi"}
```

`201 Created`

```json
{"message_id":1}
```

The integer `message_id` doubles as a room-wide sequence number. In one worker lifetime, accepted appends get 1, 2, 3 and so on in append order, even for identical text. Assign the number and append together. Keep the newest 100 entries, evicting the oldest first. A 201 confirms acceptance into volatile memory. It proves nothing about another browser receiving or reading the message. A lost response leaves acceptance uncertain. Retrying can create a duplicate.

Allow 1–500 Unicode code points after JSON decoding. Reject invalid Unicode and all-whitespace strings using Python's `str.isspace()`. Preserve surrounding whitespace and count it toward the limit. Do not normalize. For example, `"😀" * 500` in Python counts as 500 and succeeds. Adding one `"x"` gives 501 and fails. In JavaScript use `Array.from(text).length`. These starter limits bound the retained text at 50,000 code points and a read at 100 records. They do not bound incoming HTTP bytes or guarantee a retention duration.

### Rejected sends

Every rejection leaves the room and next sequence unchanged. Return a single string field `error` without echoing input. Apply these checks in order to the same POST path.

Wrong media type, such as `Content-Type: text/plain` with body `Hi` → `415 Unsupported Media Type`.

```json
{"error":"unsupported_media_type"}
```

Malformed body such as the incomplete text `{"message":` → `400 Bad Request`.

```json
{"error":"invalid_json"}
```

Missing field, wrong type, unexpected fields, invalid Unicode or blank text (examples `{}`, `{"message":7}`, `{"message":"Hi","to":1}`, `{"message":" "}`) → `422 Unprocessable Content`.

```json
{"error":"invalid_message"}
```

Otherwise valid text over 500 code points, such as the 501-point example above → `422 Unprocessable Content`.

```json
{"error":"message_too_long"}
```

## Poll

`GET /message/fetch-new/ HTTP/1.1` with no query requests a snapshot of all retained messages. On a fresh empty room → `200 OK`.

```json
{"messages":[],"next_after":0}
```

The response holds an ascending array of objects with integer `message_id` and string `message`. Integer `next_after` is the latest sequence in that snapshot, or zero before the first send. Read both fields from the same snapshot. Reads never consume messages or update server-side reader positions.

After sending Hi, `GET /message/fetch-new/?after=0 HTTP/1.1` → `200 OK`. An explicit `after` asks for every retained ID strictly greater than that position, with gap detection.

```json
{"messages":[{"message_id":1,"message":"Hi"}],"next_after":1}
```

`GET /message/fetch-new/?after=1 HTTP/1.1` with no further sends → `200 OK`.

```json
{"messages":[],"next_after":1}
```

### Cursor checks

Apply these checks in order. Only an omitted query starts a fresh snapshot.

1. Allow one `after` matching ASCII `0|[1-9][0-9]*` in full. Reject unknown keys, repeated values, empty values, negatives and fractions. Example `GET /message/fetch-new/?after=-1 HTTP/1.1` → `400 Bad Request`.

```json
{"error":"invalid_cursor"}
```

2. A position above the latest sequence is ahead of this room. With only M1 accepted, `GET /message/fetch-new/?after=2 HTTP/1.1` → `409 Conflict`.

```json
{"error":"future_cursor"}
```

3. In a nonempty room, a gap exists when `after < oldest_retained_id - 1`. With M3–M5 retained, `GET /message/fetch-new/?after=1 HTTP/1.1` → `410 Gone`. The next required message M2 has disappeared.

```json
{"error":"expired_cursor"}
```

At the boundary, `GET /message/fetch-new/?after=2 HTTP/1.1` → `200 OK`. A fresh `GET /message/fetch-new/ HTTP/1.1` returns the same snapshot even after eviction. Explicit zero would now give 410.

```json
{"messages":[{"message_id":3,"message":"M3"},{"message_id":4,"message":"M4"},{"message_id":5,"message":"M5"}],"next_after":5}
```

### Browser behavior

Start with a snapshot, then poll every two seconds initially, with at most one request in flight per page. Each page maintains its own position. Render text literally, skip already displayed IDs on replay and save `next_after` only after rendering succeeds. A POST acknowledgement must never advance the poll position because earlier unseen messages may exist.

Keep the position on network, parsing, server or rendering failure. Show the error and retry the same read. Stop automatic retries on 400 until the invalid query is corrected. On 410 show “Some messages are no longer available.” On 409 warn that the room may have restarted. For either, keep the warning visible and request a new snapshot without `after`. Replace the list and position together on success. Retry a failed recovery as a snapshot.

IDs restart at 1. A new room can reach the old cursor before a browser polls, hiding the restart. A numeric cursor alone cannot detect this case. Reload both pages after a known restart.

## Review scenario

For this exercise only, retain three messages. A and B start with an empty room. B reads M1 and pauses. Reject an oversized send, accept M2, then have A read and repeat its request. Send M3, M4 and M5 before either browser reads again.

Numbers below stand for message IDs. A dash means the page has no saved position. The room starts empty with next ID 1. Every GET leaves storage unchanged.

| Step | Action | Retained | Next ID | Status and returned IDs | Saved A / B | Whole-room GET count of records |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | A initial GET | empty | 1 | 200 [] | 0 / – | 0 |
| 1 | B initial GET | empty | 1 | 200 [] | 0 / 0 | 0 |
| 2 | POST M1 | 1 | 2 | 201 [1] | 0 / 0 | – |
| 2 | B after 0 | 1 | 2 | 200 [1] | 0 / 1 | 1 |
| 3 | POST 501 code points | 1 | 2 | 422 | 0 / 1 | – |
| 3 | POST M2 | 1–2 | 3 | 201 [2] | 0 / 1 | – |
| 4 | A after 0 | 1–2 | 3 | 200 [1,2] | 2 / 1 | 2 |
| 4 | A replays after 0 | 1–2 | 3 | 200 [1,2] | 2 / 1 | 2 |
| 5 | POST M3 | 1–3 | 4 | 201 [3] | 2 / 1 | – |
| 5 | POST M4 | 2–4 | 5 | 201 [4] | 2 / 1 | – |
| 5 | POST M5 | 3–5 | 6 | 201 [5] | 2 / 1 | – |
| 6 | A after 2 | 3–5 | 6 | 200 [3,4,5] | 5 / 1 | 3 |
| 6 | B after 1 | 3–5 | 6 | 410 gap | 5 / 1 | 3 |
| 7 | B recovery snapshot | 3–5 | 6 | 200 [3,4,5] | 5 / 5 | 3 |
| 7 | B after 5 | 3–5 | 6 | 200 [] | 5 / 5 | 3 |
| 8 | C initial GET | 3–5 | 6 | 200 [3,4,5] | 5 / 5 | 3 |

C saves 5. Each strategy uses ten GETs and six POSTs on this fixed schedule. Cursor reads return 14 message records versus 20 for whole-room reads. This counts the replay twice on the wire, even though A displays no duplicates. The comparison includes a whole-room GET at the recovery slot for equal timing. Omitting that extra GET would give nine full reads and 17 records. A cursor saves repeated payloads on idle polls, while a full snapshot simplifies client state. Neither restores evicted M2.
