"""SQLite schema and connection helper shared by the backend API and downloader."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS cameras (
  id TEXT PRIMARY KEY,           -- e.g. "front_door"
  name TEXT NOT NULL,            -- display name
  ip_address TEXT NOT NULL,
  last_synced_at DATETIME
);

CREATE TABLE IF NOT EXISTS clips (
  id TEXT PRIMARY KEY,           -- uuid
  camera_id TEXT NOT NULL REFERENCES cameras(id),
  event_timestamp DATETIME NOT NULL,
  duration_seconds INTEGER,
  file_path TEXT NOT NULL,
  thumbnail_path TEXT,
  event_type TEXT,               -- 'motion' | 'person' | 'unknown'
  downloaded_at DATETIME NOT NULL,
  file_size_bytes INTEGER
);

CREATE INDEX IF NOT EXISTS idx_clips_camera_time ON clips(camera_id, event_timestamp DESC);
"""


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    # Acceptable tradeoff at this scale: clip files, not the DB, are the
    # source of truth — a lost transaction after an unclean shutdown just
    # requires a re-sync pass, not data loss (spec §10.1).
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.executescript(SCHEMA)
    return conn
