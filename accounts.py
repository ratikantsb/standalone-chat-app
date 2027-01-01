"""Local account application. The shared-room lab runs separately as main:app."""

import asyncio
import json
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from anyio import CapacityLimiter, to_thread
from argon2 import PasswordHasher
from argon2.exceptions import HashingError
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse

from account_store import create_account, initialize, normalize_handle

DATABASE = Path(__file__).with_name("accounts.sqlite3")
ORIGIN = "http://127.0.0.1:8000"
MAX_BODY = 4096
hasher = PasswordHasher()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(initialize, DATABASE)
    app.state.registration_limit = CapacityLimiter(2)
    yield


app = FastAPI(openapi_url=None, lifespan=lifespan)


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field")
    return fields


async def registration_input(request: Request) -> tuple[str, str]:
    if request.headers.getlist("origin") != [ORIGIN]:
        raise HTTPException(403, "invalid_origin")
    types = request.headers.getlist("content-type")
    if len(types) != 1 or types[0].partition(";")[0].strip().lower() != "application/json":
        raise HTTPException(415, "unsupported_media_type")

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BODY:
            raise HTTPException(413, "body_too_large")
        body.extend(chunk)
    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=unique_fields)
        if not isinstance(data, dict) or data.keys() != {"handle", "password"}:
            raise ValueError
        handle = normalize_handle(data["handle"])
        password = data["password"]
        if not isinstance(password, str) or not 15 <= len(password) <= 128 or password.isspace():
            raise ValueError
        password.encode("utf-8")
    except (ValueError, RecursionError):
        raise HTTPException(422, "invalid_input") from None
    return handle, password


def register(handle: str, password: str) -> str | None:
    return create_account(DATABASE, handle, hasher.hash(password))


@app.post("/accounts", status_code=201)
async def register_account(request: Request):
    handle, password = await registration_input(request)
    try:
        account_id = await to_thread.run_sync(
            register, handle, password, limiter=request.app.state.registration_limit
        )
    except (sqlite3.Error, HashingError):
        raise HTTPException(503, "registration_unavailable") from None
    if account_id is None:
        raise HTTPException(409, "handle_taken")
    return {"account_id": account_id}


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Local accounts · Standalone Chat</title>
    <style>
        body { margin: 0; background: #f2f7f6; color: #173735; font: 1rem/1.5 system-ui, sans-serif; }
        main { max-width: 32rem; margin: 12vh auto; padding: 0 1.5rem; }
        small { font-weight: 700; letter-spacing: .14em; color: #12685d; }
        h1 { margin: .3rem 0 1.5rem; letter-spacing: -.04em; font-size: clamp(2rem, 7vw, 3rem); }
        section { background: white; padding: 1.5rem; border: 1px solid #d6e2df; border-radius: 1rem; }
        h2 { font-size: 1.25rem; margin: 0; }
        p { color: #425e5c; margin: .5rem 0 0; }
    </style>
</head>
<body>
    <main>
        <small>STANDALONE CHAT</small>
        <h1>Local accounts</h1>
        <section>
            <h2>Account setup is in development</h2>
            <p>Registration is available through the local API. Browser sign-in is still in development.</p>
        </section>
    </main>
</body>
</html>"""
