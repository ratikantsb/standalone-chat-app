import asyncio
import json
import logging
import re
from contextlib import asynccontextmanager
from uuid import uuid4

from anyio import CancelScope
from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse

from room import Room

diagnostics = logging.getLogger("uvicorn.chat")
OPERATIONS = {"/": "home", "/message/send/": "send", "/message/fetch-new/": "poll"}


def redact_ws_decode_error(record: logging.LogRecord) -> bool:
    # Uvicorn's SansIO traceback includes the rejected byte and its offset.
    if (record.msg == "Invalid UTF-8 sequence received from client."
            and record.exc_info and isinstance(record.exc_info[1], UnicodeDecodeError)):
        record.exc_info = None
        record.exc_text = None
    return True


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Uvicorn's default access entries include untrusted paths and queries.
    access = logging.getLogger("uvicorn.access")
    was_disabled = access.disabled
    access.disabled = True
    errors = logging.getLogger("uvicorn.error")
    errors.addFilter(redact_ws_decode_error)
    try:
        yield
    finally:
        errors.removeFilter(redact_ws_decode_error)
        access.disabled = was_disabled


app = FastAPI(lifespan=lifespan)
app.state.room = Room()
app.state.connections = {}
app.state.accepted_sends = 0
MAX_LIVE_BYTES = 8192
ALLOWED_ORIGINS = frozenset({"http://127.0.0.1:8000"})


OUTBOUND_CAPACITY = 16
WRITE_TIMEOUT = 2.0


class Peer:
    def __init__(self, socket: WebSocket):
        self.socket = socket
        self.id = uuid4().hex
        self.queue = asyncio.Queue(maxsize=OUTBOUND_CAPACITY)
        self.overflow = False
        self.writer = asyncio.create_task(self.write_events())

    async def write_events(self) -> int:
        while True:
            event = await self.queue.get()
            try:
                async with asyncio.timeout(WRITE_TIMEOUT):
                    await self.socket.send_json(event)
            except TimeoutError:
                return 1013
            finally:
                self.queue.task_done()

    def enqueue(self, event):
        try:
            self.queue.put_nowait(event)
        except asyncio.QueueFull:
            self.overflow = True
            self.socket.app.state.connections.pop(self.id, None)
            self.writer.cancel()


def broadcast(state, text):
    # No await between assigning the sequence and enqueueing every copy.
    state.accepted_sends += 1
    chat = {"v": 1, "type": "chat", "seq": state.accepted_sends, "text": text}
    for peer in tuple(state.connections.values()):
        peer.enqueue(chat)


async def read_events(peer: Peer) -> int | None:
    socket = peer.socket
    while not peer.writer.done() and not peer.overflow:
        event = await socket.receive()
        if event["type"] == "websocket.disconnect" or peer.overflow or peer.writer.done():
            return None
        binary = event.get("bytes")
        if binary is not None:
            return 1009 if len(binary) > MAX_LIVE_BYTES else 1003
        raw = event["text"]
        if len(raw.encode("utf-8")) > MAX_LIVE_BYTES:
            return 1009
        text, error = parse_live(raw)
        if error:
            peer.enqueue({"v": 1, "type": "error", "code": error})
        else:
            broadcast(socket.app.state, text)
        # Give writers a turn even when receive has buffered input.
        await asyncio.sleep(0)


async def close_socket(socket: WebSocket, code: int):
    try:
        async with asyncio.timeout(WRITE_TIMEOUT):
            await socket.close(code=code)
    except TimeoutError:
        diagnostics.warning("WebSocket close write timed out")


@app.websocket("/ws")
async def live_socket(socket: WebSocket):
    origins = socket.headers.getlist("origin")
    if len(origins) != 1 or origins[0] not in ALLOWED_ORIGINS:
        await close_socket(socket, 1008)
        return

    await socket.accept()
    connections = socket.app.state.connections
    peer = Peer(socket)
    connections[peer.id] = peer
    reader = asyncio.create_task(read_events(peer))
    tasks = (reader, peer.writer)
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        connections.pop(peer.id, None)
        for task in tasks:
            task.cancel()
        # Let both tasks unwind even when the surrounding ASGI scope is cancelled.
        with CancelScope(shield=True):
            await asyncio.gather(*tasks, return_exceptions=True)
        while not peer.queue.empty():
            peer.queue.get_nowait()
            peer.queue.task_done()

    writer_code = None if peer.writer.cancelled() else peer.writer.result()
    code = None if reader.cancelled() else reader.result()
    if peer.overflow or writer_code or code:
        await close_socket(socket, 1013 if peer.overflow else writer_code or code)


@app.middleware("http")
async def record_request(request: Request, call_next):
    request_id = uuid4().hex
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    diagnostics.info(json.dumps({
        "request_id": request_id,
        "operation": OPERATIONS.get(request.scope["path"], "other"),
        "status": response.status_code,
    }))
    return response


@app.get("/message/fetch-new/")
async def fetch_new(request: Request) -> JSONResponse:
    headers = {"Cache-Control": "no-store"}
    query = request.query_params
    cursor = query.get("after")
    if request.url.query and (
        len(query.multi_items()) != 1
        or cursor is None
        or not re.fullmatch(r"0|[1-9][0-9]*", cursor)
    ):
        return JSONResponse({"error": "invalid_cursor"}, 400, headers)

    records = request.app.state.room.snapshot()
    latest = records[-1].message_id if records else 0
    if cursor is not None:
        # Check digit count before converting an arbitrarily long decimal.
        if len(cursor) > len(str(latest)) or int(cursor) > latest:
            return JSONResponse({"error": "future_cursor"}, 409, headers)
        after = int(cursor)
        if records and after < records[0].message_id - 1:
            return JSONResponse({"error": "expired_cursor"}, 410, headers)
    else:
        after = 0

    messages = [
        {"message_id": record.message_id, "message": record.message}
        for record in records if record.message_id > after
    ]
    return JSONResponse({"messages": messages, "next_after": latest}, headers=headers)


def reject_nonfinite_number(value: str) -> None:
    raise ValueError("Invalid JSON number")


def text_error(message: object) -> str | None:
    if not isinstance(message, str) or not message or message.isspace():
        return "invalid_message"
    try:
        message.encode("utf-8")
    except UnicodeEncodeError:
        return "invalid_message"
    return "message_too_long" if len(message) > 500 else None


def parse_live(raw: str) -> tuple[str | None, str | None]:
    duplicate = False

    def collect_fields(pairs):
        nonlocal duplicate
        fields = dict(pairs)
        if len(fields) != len(pairs):
            duplicate = True
        return fields

    try:
        data = json.loads(raw, parse_constant=reject_nonfinite_number,
                          object_pairs_hook=collect_fields)
    except (ValueError, RecursionError):
        return None, "invalid_json"
    if duplicate or not isinstance(data, dict) or type(data.get("v")) is not int:
        return None, "invalid_envelope"
    if data["v"] != 1:
        return None, "unsupported_version"
    if not isinstance(data.get("type"), str):
        return None, "invalid_envelope"
    if data["type"] != "send":
        return None, "unsupported_type"
    if data.keys() != {"v", "type", "text"}:
        return None, "invalid_envelope"
    if text_error(data["text"]):
        return None, "invalid_text"
    return data["text"], None


def single_field(pairs: list) -> dict:
    # A normal dict would silently collapse repeated message keys.
    return dict(pairs) if len(pairs) == 1 else {}


@app.post("/message/send/", status_code=201)
async def send_message(request: Request) -> JSONResponse:
    headers = {"Cache-Control": "no-store"}
    media_type = request.headers.get("content-type", "").partition(";")[0]
    if media_type.strip().lower() != "application/json":
        return JSONResponse({"error": "unsupported_media_type"}, 415, headers)

    try:
        body = (await request.body()).decode("utf-8")
        payload = json.loads(
            body, parse_constant=reject_nonfinite_number, object_pairs_hook=single_field
        )
    except (ValueError, RecursionError):
        return JSONResponse({"error": "invalid_json"}, 400, headers)

    if not isinstance(payload, dict) or payload.keys() != {"message"}:
        return JSONResponse({"error": "invalid_message"}, 422, headers)
    message = payload["message"]
    error = text_error(message)
    if error:
        return JSONResponse({"error": error}, 422, headers)

    message_id = request.app.state.room.append(message)
    return JSONResponse({"message_id": message_id}, 201, headers)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Standalone Chat</title>
    <style>
        * { box-sizing: border-box; }
        body { margin: 0; background: #f2f5f5; color: #132f36; font: 16px/1.5 "Segoe UI", sans-serif; }
        main { max-width: 640px; margin: 5vh auto; padding: 0 20px; }
        h1 { margin: 6px 0 24px; font-size: clamp(28px, 6vw, 38px); letter-spacing: -1px; }
        small { color: #12685d; font-weight: 700; letter-spacing: 2px; }
        form { background: white; border: 1px solid #d6e2df; border-radius: 16px; padding: clamp(16px, 4vw, 28px); }
        .row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
        label, button { font-weight: 600; }
        textarea, button { font: inherit; border-radius: 8px; }
        textarea { display: block; width: 100%; padding: 14px; margin: 12px 0 18px; resize: vertical; border: 1px solid #8fa8a6; }
        :focus-visible { outline: 3px solid #258b82; outline-offset: 3px; }
        button { cursor: pointer; border: 0; background: #09675e; color: white; padding: 10px 24px; font-weight: 600; }
        button:hover { background: #084f49; }
        button:disabled { opacity: .65; cursor: wait; }
        #count, #status { font-size: 14px; color: #506768; }
        #status { color: #09675e; }
        #status.error, #count.error, #warning, #poll-status.error { color: #ab321d; }
        section { margin-bottom: 18px; }
        section .row { flex-wrap: wrap; font-size: 14px; }
        select { font: inherit; padding: 6px; border: 1px solid #8fa8a6; border-radius: 6px; }
        #poll-status { color: #12685d; }
        #warning:empty { display: none; }
        ol { list-style: none; padding: 0; max-height: 34vh; overflow: auto; margin: 12px 0; }
        ol:empty { margin: 0; }
        li { padding: 12px 16px; background: white; border-radius: 10px; display: flex; gap: 14px; }
        li + li { margin-top: 6px; }
        li::before { content: "#" attr(data-id); color: #12685d; font-size: 14px; }
        li span { white-space: pre-wrap; overflow-wrap: anywhere; min-width: 0; }
    </style>
</head>
<body>
    <main>
        <small>LOCAL ROOM</small>
        <h1>Standalone Chat</h1>
        <p><a id="switch-mode" href="/?mode=live">Switch to live chat</a></p>
        <section aria-label="Room messages">
            <div class="row">
                <span id="poll-status" role="status">Loading messages…</span>
                <div id="poll-controls">
                    <label for="interval">Check every</label>
                    <select id="interval">
                        <option value="1000">1 second</option>
                        <option value="2000" selected>2 seconds</option>
                        <option value="5000">5 seconds</option>
                    </select>
                </div>
            </div>
            <p id="warning" role="alert"></p>
            <button id="recover" type="button" hidden>Reload messages</button>
            <ol id="messages" aria-label="Messages" aria-live="polite"></ol>
        </section>
        <form>
            <div class="row">
                <label for="message">Message</label>
                <span id="count">0 / 500</span>
            </div>
            <textarea id="message" aria-describedby="count" rows="5" placeholder="Write a message"></textarea>
            <div class="row">
                <span id="status" role="status"></span>
                <button type="submit">Send</button>
            </div>
        </form>
    </main>
    <script>
        const form = document.querySelector("form");
        const draft = document.querySelector("#message");
        const button = form.querySelector("button");
        const count = document.querySelector("#count");
        const feedback = document.querySelector("#status");
        const live = new URLSearchParams(location.search).get("mode") === "live";
        let socket;

        function updateCount() {
            const length = Array.from(draft.value).length;
            count.textContent = length + " / 500";
            count.classList.toggle("error", length > 500);
        }

        function show(text, error = false) {
            feedback.textContent = text;
            feedback.classList.toggle("error", error);
        }

        draft.addEventListener("input", updateCount);
        form.addEventListener("submit", async event => {
            event.preventDefault();
            if (button.disabled) return;
            if (live) {
                if (socket.readyState !== WebSocket.OPEN) {
                    show("Not sent. Live chat is offline.", true);
                    return;
                }
                if (!draft.value.trim() || Array.from(draft.value).length > 500) {
                    show("Not sent. Enter 1–500 characters including non-space text.", true);
                    return;
                }
                try {
                    socket.send(JSON.stringify({v: 1, type: "send", text: draft.value}));
                    draft.value = "";
                    updateCount();
                    show("");
                    draft.focus();
                } catch {
                    show("Send failed. Check your connection.", true);
                }
                return;
            }
            button.disabled = true;
            draft.readOnly = true;
            show("Sending…");
            try {
                const response = await fetch("/message/send/", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({message: draft.value})
                });
                const data = await response.json().catch(() => null);
                if (response.status === 201 && Number.isSafeInteger(data?.message_id) && data.message_id > 0) {
                    show("Accepted as message #" + data.message_id + ".");
                    draft.value = "";
                    updateCount();
                } else if (response.status === 422) {
                    show(data?.error === "message_too_long"
                        ? "Use 500 characters or fewer."
                        : "Enter a message with more than whitespace.", true);
                } else if (response.status === 400 || response.status === 415) {
                    show("The server rejected this request.", true);
                } else {
                    show("Send unconfirmed. Check before retrying.", true);
                }
            } catch {
                show("Connection failed. Send unconfirmed.", true);
            } finally {
                draft.readOnly = false;
                button.disabled = false;
                draft.focus();
            }
        });
    </script>
    <script>
        const list = document.querySelector("#messages");
        const interval = document.querySelector("#interval");
        const pollStatus = document.querySelector("#poll-status");
        const warning = document.querySelector("#warning");
        const recover = document.querySelector("#recover");
        let cursor = 0;
        let snapshot = true;
        let pending = false;
        let timer;

        function messageRow(id, message) {
            const row = document.createElement("li");
            row.dataset.id = id;
            const text = document.createElement("span");
            text.textContent = message;
            row.append(text);
            return row;
        }

        function connectLive() {
            const link = document.querySelector("#switch-mode");
            link.href = "/";
            link.textContent = "Switch to polling";
            document.querySelector("#poll-controls").hidden = true;
            pollStatus.textContent = "Live · Connecting…";
            button.disabled = true;
            socket = new WebSocket("ws://" + location.host + "/ws");
            socket.onopen = () => {
                pollStatus.textContent = "Live · Connected";
                button.disabled = false;
            };
            socket.onmessage = event => {
                const data = JSON.parse(event.data);
                if (data.type === "error") {
                    show("Send rejected: " + data.code, true);
                } else if (data.type === "chat") {
                    list.append(messageRow(data.seq, data.text));
                    list.scrollTop = list.scrollHeight;
                }
            };
            socket.onclose = () => {
                button.disabled = true;
                pollStatus.textContent = "Live · Disconnected";
                pollStatus.classList.add("error");
                warning.textContent = "Recent sends may be unconfirmed. Reload to reconnect. Live messages are not saved.";
            };
        }

        function render({messages, next_after}) {
            if (!Array.isArray(messages) || !Number.isSafeInteger(next_after)) {
                throw new Error("Invalid poll response");
            }
            const batch = document.createDocumentFragment();
            let latest = snapshot ? 0 : cursor;
            let previous = 0;
            for (const {message_id: id, message} of messages) {
                if (!Number.isSafeInteger(id) || id <= previous || typeof message !== "string") {
                    throw new Error("Invalid message");
                }
                previous = id;
                if (id <= latest) continue;
                // Only a fresh snapshot can start beyond the next expected ID.
                if ((!snapshot || latest > 0) && id !== latest + 1) {
                    throw new Error("Missing message");
                }
                batch.append(messageRow(id, message));
                latest = id;
            }
            if (latest !== next_after) throw new Error("Inconsistent cursor");
            const follow = snapshot || list.scrollHeight - list.scrollTop - list.clientHeight < 4;
            if (snapshot) list.replaceChildren(batch);
            else if (batch.childElementCount) list.append(batch);
            cursor = latest;
            snapshot = false;
            if (follow) list.scrollTop = list.scrollHeight;
        }

        function schedule() {
            clearTimeout(timer);
            if (!pending && recover.hidden) {
                timer = setTimeout(poll, Number(interval.value));
            }
        }

        async function poll() {
            if (pending || !recover.hidden) return;
            pending = true;
            try {
                const query = snapshot ? "" : "?after=" + cursor;
                const response = await fetch("/message/fetch-new/" + query);
                if (response.status === 400) {
                    recover.hidden = false;
                    pollStatus.textContent = "Invalid position. Reload messages to resume.";
                    pollStatus.classList.add("error");
                    return;
                }
                if (response.status === 409 || response.status === 410) {
                    warning.textContent = response.status === 410
                        ? "Some messages are no longer available."
                        : "The room may have restarted.";
                    snapshot = true;
                    pollStatus.textContent = "Reloading messages…";
                    return;
                }
                if (response.status !== 200) throw new Error("Poll failed");
                render(await response.json());
                const status = cursor ? "Up to date · #" + cursor : "No messages yet";
                if (pollStatus.textContent !== status) pollStatus.textContent = status;
                pollStatus.classList.remove("error");
            } catch {
                pollStatus.textContent = "Could not load messages. Retrying…";
                pollStatus.classList.add("error");
            } finally {
                pending = false;
                schedule();
            }
        }

        if (live) {
            connectLive();
        } else {
            interval.addEventListener("change", schedule);
            recover.addEventListener("click", () => {
                recover.hidden = true;
                snapshot = true;
                poll();
            });
            poll();
        }
    </script>
</body>
</html>"""
