"""FastAPI app entrypoint.

No auth is implemented here — Cloudflare Access sits in front of everything
and authenticates every request before it reaches this app (spec §6.3).
Do not build a login page.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import load_settings
from app.routes import cameras as cameras_routes
from app.routes import clips as clips_routes
from app.routes import ptz as ptz_routes


@asynccontextmanager
async def lifespan(app: FastAPI):
    # A single shared sqlite3 connection can't be reused here: FastAPI runs
    # sync route handlers in a threadpool, and sqlite3 connections aren't
    # safe to use across threads. Routes open their own per-request
    # connection instead (see app/routes/deps.py).
    app.state.settings = load_settings()
    yield


app = FastAPI(title="Tapo Camera Dashboard", lifespan=lifespan)

app.include_router(cameras_routes.router)
app.include_router(ptz_routes.router)
app.include_router(clips_routes.router)
# Remaining route module (live) registers itself the same way once
# implemented — see app/routes/.
