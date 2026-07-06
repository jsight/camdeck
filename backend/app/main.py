"""FastAPI app entrypoint.

No auth is implemented here — Cloudflare Access sits in front of everything
and authenticates every request before it reaches this app (spec §6.3).
Do not build a login page.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import load_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.settings = load_settings()
    yield


app = FastAPI(title="Tapo Camera Dashboard", lifespan=lifespan)

# Route modules register themselves via app.include_router(...) as they're
# implemented (cameras/status, live, clips, ptz) — see app/routes/.
