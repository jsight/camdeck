"""GET /api/cameras and GET /api/status (spec §6.3)."""
import shutil
import socket
import sqlite3

from fastapi import APIRouter, Depends, Request

from app.models import Camera, CameraStatus, Status
from app.routes.deps import get_db
from app.storage import active_storage_root

router = APIRouter(prefix="/api", tags=["cameras"])

RTSP_PORT = 554
ONLINE_CHECK_TIMEOUT_SECONDS = 1.0


def _is_camera_online(ip_address: str) -> bool:
    """Cheap reachability check: can we open a TCP connection to the RTSP port."""
    try:
        with socket.create_connection(
            (ip_address, RTSP_PORT), timeout=ONLINE_CHECK_TIMEOUT_SECONDS
        ):
            return True
    except OSError:
        return False


def _latest_clip_thumbnail_url(conn: sqlite3.Connection, camera_id: str) -> str:
    row = conn.execute(
        "SELECT id FROM clips WHERE camera_id = ? ORDER BY event_timestamp DESC LIMIT 1",
        (camera_id,),
    ).fetchone()
    return f"/api/clips/{row['id']}/thumbnail" if row else ""


def _last_synced_at(conn: sqlite3.Connection, camera_id: str) -> str | None:
    row = conn.execute(
        "SELECT last_synced_at FROM cameras WHERE id = ?", (camera_id,)
    ).fetchone()
    return row["last_synced_at"] if row else None


@router.get("/cameras", response_model=list[Camera])
def list_cameras(
    request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> list[Camera]:
    settings = request.app.state.settings
    return [
        Camera(
            id=cam.id,
            name=cam.name,
            thumbnail_url=_latest_clip_thumbnail_url(conn, cam.id),
            is_online=_is_camera_online(cam.ip_address),
            ptz_capable=cam.ptz_capable,
        )
        for cam in settings.cameras
    ]


@router.get("/status", response_model=Status)
def get_status(
    request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> Status:
    settings = request.app.state.settings

    disk_usage = shutil.disk_usage(settings.storage_path)
    storage_root = active_storage_root(settings.storage_path, settings.nfs_storage_path)

    camera_statuses = [
        CameraStatus(
            id=cam.id,
            is_online=_is_camera_online(cam.ip_address),
            last_synced_at=_last_synced_at(conn, cam.id),
        )
        for cam in settings.cameras
    ]

    return Status(
        disk_used_gb=disk_usage.used / (1024**3),
        disk_free_gb=disk_usage.free / (1024**3),
        storage_backend=storage_root.backend,
        camera_statuses=camera_statuses,
    )
