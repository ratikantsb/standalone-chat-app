import json
import re

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from room import Room

app = FastAPI()
app.state.room = Room()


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
    if not isinstance(message, str) or not message or message.isspace():
        return JSONResponse({"error": "invalid_message"}, 422, headers)
    try:
        message.encode("utf-8")
    except UnicodeEncodeError:
        return JSONResponse({"error": "invalid_message"}, 422, headers)
    if len(message) > 500:
        return JSONResponse({"error": "message_too_long"}, 422, headers)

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
        main { max-width: 600px; margin: 10vh auto; padding: 0 20px; }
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
        #status.error, #count.error { color: #ab321d; }
    </style>
</head>
<body>
    <main>
        <small>LOCAL ROOM</small>
        <h1>Standalone Chat</h1>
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
</body>
</html>"""
