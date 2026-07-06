"""Storage backend resolution: microSD primary, NFS opportunistic overflow.

Design per spec §10.1: microSD is the default write target. NFS, when
present, is used opportunistically — never required. A wedged NFS mount
must never be allowed to hang the whole downloader process.
"""
import datetime
import logging
import os
import shutil
import sqlite3
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

logger = logging.getLogger(__name__)

NFS_WRITE_TEST_TIMEOUT_SECONDS = 2.0


@dataclass
class StorageRoot:
    path: Path
    backend: str  # "microsd" | "nfs"


def _nfs_is_writable(nfs_path: Path, timeout: float = NFS_WRITE_TEST_TIMEOUT_SECONDS) -> bool:
    """Test whether nfs_path is actually writable right now, not just present.

    A stale/dead mount often still shows the directory but hangs on write —
    test with a small write+read, not just os.path.exists. Filesystem calls
    can't be reliably interrupted mid-syscall in Python, so the probe runs
    in a daemon thread and a timeout is treated as "not writable" rather
    than blocking the caller on a wedged mount.
    """
    if not nfs_path.is_dir():
        return False

    probe = nfs_path / f".write_test_{os.getpid()}"
    result = {"ok": False}

    def _try_write() -> None:
        try:
            probe.write_text("ok")
            result["ok"] = probe.read_text() == "ok"
        except OSError:
            result["ok"] = False
        finally:
            probe.unlink(missing_ok=True)

    thread = threading.Thread(target=_try_write, daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        logger.warning(
            "NFS write test to %s timed out after %ss; treating as unavailable",
            nfs_path,
            timeout,
        )
        return False
    return result["ok"]


def active_storage_root(microsd_path: str, nfs_path: str | None) -> StorageRoot:
    """Resolve which storage backend to use for the *next* operation.

    Called at the start of each operation, not cached — NFS availability can
    change between calls and must never be assumed stable within a run.
    """
    if nfs_path:
        try:
            if _nfs_is_writable(Path(nfs_path)):
                return StorageRoot(path=Path(nfs_path), backend="nfs")
        except Exception:
            logger.exception(
                "Unexpected error probing NFS path %s; falling back to microSD", nfs_path
            )

    return StorageRoot(path=Path(microsd_path), backend="microsd")


def stage_and_move(staging_dir: str, final_path: Path, write_fn: Callable[[Path], None]) -> None:
    """Write via a tmp staging path (ideally RAM-backed) then move into place.

    Reduces microSD write cycles from failed/partial downloads (spec §10.1).
    write_fn(tmp_path) must write the complete file to tmp_path. On any
    failure the partial staged file is discarded rather than left behind.
    """
    final_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=staging_dir)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        write_fn(tmp_path)
        shutil.move(str(tmp_path), str(final_path))
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _clips_storage_bytes(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COALESCE(SUM(file_size_bytes), 0) AS total FROM clips").fetchone()
    return row["total"] or 0


def _delete_clip(conn: sqlite3.Connection, row: sqlite3.Row, deleted: list[str]) -> None:
    for path_key in ("file_path", "thumbnail_path"):
        path = row[path_key]
        if path:
            Path(path).unlink(missing_ok=True)
    conn.execute("DELETE FROM clips WHERE id = ?", (row["id"],))
    conn.commit()
    deleted.append(row["id"])
    logger.info("Auto-deleted clip %s (retention/storage cap)", row["id"])


def enforce_retention(
    conn: sqlite3.Connection, max_storage_gb: float, retention_days: int
) -> list[str]:
    """Delete clips past RETENTION_DAYS, then oldest-first until under MAX_STORAGE_GB.

    Run before each sync run (spec §10.1). Returns the list of deleted clip
    ids; every deletion is logged.
    """
    deleted: list[str] = []

    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    cutoff = (now_utc - datetime.timedelta(days=retention_days)).isoformat()
    rows = conn.execute(
        "SELECT id, file_path, thumbnail_path FROM clips "
        "WHERE event_timestamp < ? ORDER BY event_timestamp ASC",
        (cutoff,),
    ).fetchall()
    for row in rows:
        _delete_clip(conn, row, deleted)

    max_bytes = max_storage_gb * (1024**3)
    while _clips_storage_bytes(conn) > max_bytes:
        row = conn.execute(
            "SELECT id, file_path, thumbnail_path FROM clips ORDER BY event_timestamp ASC LIMIT 1"
        ).fetchone()
        if row is None:
            break
        _delete_clip(conn, row, deleted)

    return deleted
