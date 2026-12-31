"""Local account application. The shared-room lab runs separately as main:app."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from account_store import initialize

DATABASE = Path(__file__).with_name("accounts.sqlite3")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(initialize, DATABASE)
    yield


app = FastAPI(openapi_url=None, lifespan=lifespan)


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
            <p>Registration and sign-in aren’t available yet. This build has no shared chat room.</p>
        </section>
    </main>
</body>
</html>"""
