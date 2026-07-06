"""Shared FastAPI dependencies for route modules."""
import sqlite3
from collections.abc import Iterator

from fastapi import Request

from app.db import get_connection


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    """Open a fresh connection per request.

    FastAPI runs sync route handlers in a threadpool, and sqlite3
    connections aren't safe to share across threads — so routes get their
    own short-lived connection rather than one long-lived shared connection
    on app.state.
    """
    conn = get_connection(request.app.state.settings.db_path)
    try:
        yield conn
    finally:
        conn.close()
