"""Clip listing, metadata, download, thumbnail, and deletion (spec §6.3)."""
import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse

from app.models import Clip, ClipList
from app.routes.deps import get_db

router = APIRouter(prefix="/api/clips", tags=["clips"])

DEFAULT_PAGE_SIZE = 50


def _clip_row_to_model(row: sqlite3.Row) -> Clip:
    return Clip(
        id=row["id"],
        camera_id=row["camera_id"],
        timestamp=row["event_timestamp"],
        duration=row["duration_seconds"],
        thumbnail_url=f"/api/clips/{row['id']}/thumbnail",
        download_url=f"/api/clips/{row['id']}/download",
    )


def _get_clip_row(conn: sqlite3.Connection, clip_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM clips WHERE id = ?", (clip_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Unknown clip '{clip_id}'")
    return row


@router.get("", response_model=ClipList)
def list_clips(
    conn: sqlite3.Connection = Depends(get_db),
    camera_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    event_type: Optional[str] = None,
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
) -> ClipList:
    if page < 1:
        raise HTTPException(status_code=400, detail="page must be >= 1")
    if page_size < 1:
        raise HTTPException(status_code=400, detail="page_size must be >= 1")

    where: list[str] = []
    params: list = []
    if camera_id:
        where.append("camera_id = ?")
        params.append(camera_id)
    if date_from:
        where.append("event_timestamp >= ?")
        params.append(date_from)
    if date_to:
        where.append("event_timestamp <= ?")
        params.append(date_to)
    if event_type:
        where.append("event_type = ?")
        params.append(event_type)

    where_clause = f"WHERE {' AND '.join(where)}" if where else ""

    total = conn.execute(
        f"SELECT COUNT(*) AS n FROM clips {where_clause}", params
    ).fetchone()["n"]

    offset = (page - 1) * page_size
    rows = conn.execute(
        f"SELECT * FROM clips {where_clause} ORDER BY event_timestamp DESC LIMIT ? OFFSET ?",
        [*params, page_size, offset],
    ).fetchall()

    return ClipList(clips=[_clip_row_to_model(r) for r in rows], total=total, page=page)


@router.get("/{clip_id}", response_model=Clip)
def get_clip(clip_id: str, conn: sqlite3.Connection = Depends(get_db)) -> Clip:
    return _clip_row_to_model(_get_clip_row(conn, clip_id))


@router.get("/{clip_id}/download")
def download_clip(clip_id: str, conn: sqlite3.Connection = Depends(get_db)) -> FileResponse:
    row = _get_clip_row(conn, clip_id)
    path = Path(row["file_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Clip file missing on disk")
    return FileResponse(path, media_type="video/mp4", filename=path.name)


@router.get("/{clip_id}/thumbnail")
def get_thumbnail(clip_id: str, conn: sqlite3.Connection = Depends(get_db)) -> FileResponse:
    row = _get_clip_row(conn, clip_id)
    if not row["thumbnail_path"]:
        raise HTTPException(status_code=404, detail="No thumbnail for this clip")
    path = Path(row["thumbnail_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Thumbnail file missing on disk")
    return FileResponse(path, media_type="image/jpeg")


@router.delete("/{clip_id}", status_code=204)
def delete_clip(clip_id: str, conn: sqlite3.Connection = Depends(get_db)) -> Response:
    row = _get_clip_row(conn, clip_id)
    for path_key in ("file_path", "thumbnail_path"):
        path_str = row[path_key]
        if path_str:
            Path(path_str).unlink(missing_ok=True)
    conn.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
    conn.commit()
    return Response(status_code=204)
