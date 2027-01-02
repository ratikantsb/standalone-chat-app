"""Local account application. The shared-room lab runs separately as main:app."""

import asyncio
import json
import re
import secrets
import sqlite3
from contextlib import asynccontextmanager
from functools import partial
from pathlib import Path
from time import monotonic

from anyio import CapacityLimiter, to_thread
from argon2 import PasswordHasher
from argon2.exceptions import HashingError, InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.responses import HTMLResponse

from account_store import (
    ThreadNotFound, create_account, credentials, find_peer, initialize, normalize_handle,
    MAX_POSITION, insert_message, open_thread, read_history, run_thread_operation,
)

DATABASE = Path(__file__).with_name("accounts.sqlite3")
ORIGIN = "http://127.0.0.1:8000"
MAX_BODY = 4096
COOKIE = "chat_session"
SESSION_SECONDS = 1800
MAX_SESSIONS = 256
MAX_ACCOUNT_SOCKETS = 2
SESSION_CHECK_SECONDS = 0.25
hasher = PasswordHasher()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(initialize, DATABASE)
    app.state.password_limit = CapacityLimiter(2)
    app.state.dummy_hash = await asyncio.to_thread(hasher.hash, secrets.token_urlsafe(32))
    app.state.sessions = {}
    app.state.sockets = {}
    try:
        yield
    finally:
        app.state.sockets.clear()
        app.state.sessions.clear()


app = FastAPI(openapi_url=None, lifespan=lifespan)


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field")
    return fields


def require_origin(request: Request) -> None:
    if request.headers.getlist("origin") != [ORIGIN]:
        raise HTTPException(403, "invalid_origin")


async def json_fields(request: Request, fields: set[str]) -> dict:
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
        if not isinstance(data, dict) or data.keys() != fields:
            raise ValueError
        return data
    except (ValueError, RecursionError):
        raise HTTPException(422, "invalid_input") from None


async def credential_input(request: Request) -> tuple[str, str]:
    require_origin(request)
    data = await json_fields(request, {"handle", "password"})
    try:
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
    handle, password = await credential_input(request)
    try:
        account_id = await to_thread.run_sync(
            register, handle, password, limiter=request.app.state.password_limit
        )
    except (sqlite3.Error, HashingError):
        raise HTTPException(503, "registration_unavailable") from None
    if account_id is None:
        raise HTTPException(409, "handle_taken")
    return {"account_id": account_id}


def authenticate(handle: str, password: str, dummy_hash: str) -> str | None:
    row = credentials(DATABASE, handle)
    # Unknown handles still take the Argon2 verification path.
    try:
        hasher.verify(row[1] if row else dummy_hash, password)
    except VerifyMismatchError:
        return None
    return row[0] if row else None


@app.post("/session")
async def sign_in(request: Request, response: Response):
    handle, password = await credential_input(request)
    state = request.app.state
    try:
        account_id = await to_thread.run_sync(
            authenticate, handle, password, state.dummy_hash, limiter=state.password_limit
        )
    except (sqlite3.Error, VerificationError, InvalidHashError):
        raise HTTPException(503, "signin_unavailable") from None
    if account_id is None:
        raise HTTPException(401, "invalid_credentials")

    # One event loop owns the registry. No suspension during replacement.
    now = monotonic()
    sessions = state.sessions
    for key, (_, deadline) in list(sessions.items()):
        if deadline <= now:
            del sessions[key]
    previous = request.cookies.get(COOKIE)
    if len(sessions) >= MAX_SESSIONS and previous not in sessions:
        raise HTTPException(503, "signin_unavailable")
    token = secrets.token_urlsafe(32)
    sessions.pop(previous, None)
    sessions[token] = (account_id, now + SESSION_SECONDS)
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, path="/",
                        httponly=True, samesite="strict", secure=False)
    response.headers["Cache-Control"] = "no-store"
    return {"account_id": account_id}


def session_account(sessions: dict, token: str | None) -> str | None:
    session = sessions.get(token)
    if session is None or session[1] <= monotonic():
        sessions.pop(token, None)
        return None
    return session[0]


def require_account(request: Request) -> str:
    account_id = session_account(request.app.state.sessions, request.cookies.get(COOKIE))
    if account_id is None:
        raise HTTPException(401, "invalid_session", headers={"Cache-Control": "no-store"})
    return account_id


async def private_operation(request: Request, response: Response, thread_id: str, operation):
    """Authorize a private GET or mutation and keep SQLite work off the event loop."""
    headers = {"Cache-Control": "no-store"}
    write = request.method != "GET"
    try:
        if write:
            require_origin(request)
        caller_id = require_account(request)
        if not re.fullmatch(r"[0-9a-f]{32}", thread_id):
            raise HTTPException(422, "invalid_input")
        result = await asyncio.to_thread(
            run_thread_operation, DATABASE, caller_id, thread_id, write, operation
        )
    except HTTPException as error:
        error.headers = headers
        raise
    except ThreadNotFound:
        raise HTTPException(404, "thread_not_found", headers=headers) from None
    except sqlite3.Error:
        raise HTTPException(503, "storage_unavailable", headers=headers) from None
    require_account(request)
    response.headers.update(headers)
    return result


@app.delete("/session", status_code=204)
async def sign_out(request: Request):
    require_origin(request)
    require_account(request)
    del request.app.state.sessions[request.cookies[COOKIE]]
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict")
    return response


@app.websocket("/ws")
async def account_socket(socket: WebSocket):
    if socket.headers.getlist("origin") != [ORIGIN]:
        await socket.close(code=1008)
        return

    state = socket.app.state
    token = socket.cookies.get(COOKIE)
    account_id = session_account(state.sessions, token)
    if account_id is None:
        await socket.close(code=1008)
        return

    # Reserve on the single event loop before accept can yield to another upgrade.
    by_session = state.sockets.setdefault(account_id, {})
    if sum(map(len, by_session.values())) >= MAX_ACCOUNT_SOCKETS:
        await socket.close(code=1008)
        return
    peers = by_session.setdefault(token, {})
    key = id(socket)
    peers[key] = socket
    try:
        await socket.accept()
        while session_account(state.sessions, token) == account_id:
            try:
                async with asyncio.timeout(SESSION_CHECK_SECONDS):
                    event = await socket.receive()
            except TimeoutError:
                continue
            if event["type"] == "websocket.disconnect":
                return
            # No application messages are defined for the account build yet.
            break
        await socket.close(code=1008)
    finally:
        del peers[key]
        if not peers:
            del by_session[token]
        if not by_session:
            del state.sockets[account_id]


@app.get("/session")
async def current_session(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return {"account_id": require_account(request)}


@app.get("/accounts/lookup")
async def lookup_peer(request: Request, response: Response):
    caller_id = require_account(request)
    headers = {"Cache-Control": "no-store"}
    params = request.query_params
    if set(params) != {"handle"} or len(params.getlist("handle")) != 1:
        raise HTTPException(422, "invalid_input", headers=headers)
    try:
        handle = normalize_handle(params["handle"])
    except ValueError:
        raise HTTPException(422, "invalid_input", headers=headers) from None
    try:
        peer = await asyncio.to_thread(find_peer, DATABASE, handle, caller_id)
    except sqlite3.Error:
        raise HTTPException(503, "lookup_unavailable", headers=headers) from None
    # A concurrent sign-in or expiry can invalidate the cookie during SQLite I/O.
    require_account(request)
    if peer is None:
        raise HTTPException(404, "peer_not_found", headers=headers)
    response.headers.update(headers)
    return {"account_id": peer[0], "handle": peer[1]}


@app.post("/threads")
async def open_private_thread(request: Request, response: Response):
    headers = {"Cache-Control": "no-store"}
    try:
        require_origin(request)
        caller_id = require_account(request)
        if request.query_params:
            raise HTTPException(422, "invalid_input")
        peer_id = (await json_fields(request, {"peer_id"}))["peer_id"]
        if (not isinstance(peer_id, str) or not re.fullmatch(r"[0-9a-f]{32}", peer_id)
                or peer_id == caller_id):
            raise HTTPException(422, "invalid_input")
        # The cookie can expire or be revoked while the body is streaming.
        require_account(request)
        thread_id = await asyncio.to_thread(open_thread, DATABASE, caller_id, peer_id)
        require_account(request)
        if thread_id is None:
            raise HTTPException(404, "peer_not_found")
    except HTTPException as error:
        error.headers = headers
        raise
    except sqlite3.Error:
        raise HTTPException(503, "storage_unavailable", headers=headers) from None
    response.headers.update(headers)
    return {"thread_id": thread_id, "peer_id": peer_id}


@app.get("/threads/{thread_id}/messages")
async def history(thread_id: str, request: Request, response: Response):
    try:
        require_account(request)
        params = {}
        bounds = {"before": MAX_POSITION, "limit": 50}
        for key, value in request.query_params.multi_items():
            if (key not in bounds or key in params
                    or not re.fullmatch(r"[1-9][0-9]{0,15}", value)
                    or int(value) > bounds[key]):
                raise HTTPException(422, "invalid_input")
            params[key] = int(value)
    except HTTPException as error:
        error.headers = {"Cache-Control": "no-store"}
        raise

    # An omitted cursor includes even the largest legal stored position.
    operation = partial(read_history, before=params.get("before", MAX_POSITION + 1),
                        limit=params.get("limit", 20))
    return await private_operation(request, response, thread_id, operation)


@app.post("/threads/{thread_id}/messages", status_code=201)
async def send_message(thread_id: str, request: Request, response: Response):
    try:
        require_origin(request)
        require_account(request)
        if request.query_params:
            raise HTTPException(422, "invalid_input")
        text = (await json_fields(request, {"text"}))["text"]
        if (not isinstance(text, str) or not 1 <= len(text) <= 500
                or text.isspace() or "\0" in text or re.search(r"[\ud800-\udfff]", text)):
            raise HTTPException(422, "invalid_input")
    except HTTPException as error:
        error.headers = {"Cache-Control": "no-store"}
        raise

    # Recheck the session after streaming the body, before reserving a writer.
    return await private_operation(request, response, thread_id, partial(insert_message, text=text))


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return Path(__file__).with_name("accounts.html").read_text(encoding="utf-8")
