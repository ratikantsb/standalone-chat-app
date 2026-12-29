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
    <title>Standalone Chat</title>
</head>
<body>
    <h1>Standalone Chat</h1>
</body>
</html>"""
