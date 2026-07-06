"""Downloader sync: polls each camera for new recording events and pulls new
clips to local disk (spec §6.2). Runs as a short-lived process triggered by
a systemd timer / cron — not a persistent daemon.
"""
import asyncio
import logging
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

from pytapo.media_stream.downloader import Downloader

from app.config import CameraConfig, Settings, load_settings
from app.db import get_connection
from app.storage import active_storage_root, enforce_retention
from downloader.tapo_client import connect

logger = logging.getLogger(__name__)

THUMBNAIL_OFFSET_SECONDS = 1
FIRST_RUN_LOOKBACK_SECONDS = 24 * 60 * 60


def _iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None).isoformat()


def _clip_already_downloaded(conn, camera_id: str, event_timestamp: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM clips WHERE camera_id = ? AND event_timestamp = ?",
        (camera_id, event_timestamp),
    ).fetchone()
    return row is not None


def _download_clip(
    camera, start_time: int, end_time: int, time_correction: int, staging_dir: str
) -> Path:
    """Download one recording segment into staging_dir via pytapo+ffmpeg, returning its path.

    pytapo's Downloader concatenates outputDirectory + fileName as plain
    strings (not os.path.join), so outputDirectory must end with "/". It
    also silently skips if the destination file already exists — so the
    destination must not be pre-created (unlike storage.stage_and_move,
    which isn't used here for that reason).
    """
    file_name = f"{uuid.uuid4()}.mp4"
    output_dir = str(staging_dir).rstrip("/") + "/"
    staging_path = Path(output_dir) / file_name

    async def _run():
        downloader = Downloader(
            camera,
            start_time,
            end_time,
            time_correction,
            outputDirectory=output_dir,
            fileName=file_name,
        )
        return await downloader.downloadFile()

    asyncio.run(_run())

    if not staging_path.exists():
        raise RuntimeError(f"Download did not produce expected file {staging_path}")
    return staging_path


def _generate_thumbnail(video_path: Path, thumbnail_path: Path) -> None:
    thumbnail_path.parent.mkdir(parents=True, exist_ok=True)
    for offset in (THUMBNAIL_OFFSET_SECONDS, 0):
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                str(offset),
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(thumbnail_path),
            ],
            capture_output=True,
        )
        if result.returncode == 0:
            return
    # A short clip (under THUMBNAIL_OFFSET_SECONDS) can fail to seek even at
    # offset 0 in rare cases — surface the last failure rather than silently
    # leaving no thumbnail.
    result.check_returncode()


def _get_or_create_camera_row(conn, cam: CameraConfig) -> str | None:
    row = conn.execute(
        "SELECT last_synced_at FROM cameras WHERE id = ?", (cam.id,)
    ).fetchone()
    if row is not None:
        return row["last_synced_at"]

    conn.execute(
        "INSERT INTO cameras (id, name, ip_address) VALUES (?, ?, ?)",
        (cam.id, cam.name, cam.ip_address),
    )
    conn.commit()
    return None


def _process_event(
    conn, cam: CameraConfig, camera, event: dict, time_correction: int, staging_dir: str, storage_root
) -> None:
    event_ts = _iso(event["start_time"])
    if _clip_already_downloaded(conn, cam.id, event_ts):
        return

    clip_id = str(uuid.uuid4())
    date_str = event_ts[:10]
    final_dir = storage_root.path / cam.id / date_str
    final_path = final_dir / f"{clip_id}.mp4"
    thumbnail_path = final_dir / f"{clip_id}.jpg"

    staged_path = _download_clip(
        camera, event["start_time"], event["end_time"], time_correction, staging_dir
    )
    final_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(staged_path), str(final_path))

    _generate_thumbnail(final_path, thumbnail_path)

    conn.execute(
        "INSERT INTO clips (id, camera_id, event_timestamp, duration_seconds, "
        "file_path, thumbnail_path, event_type, downloaded_at, file_size_bytes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            clip_id,
            cam.id,
            event_ts,
            event["end_time"] - event["start_time"],
            str(final_path),
            str(thumbnail_path),
            event.get("type", "unknown"),
            datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
            final_path.stat().st_size,
        ),
    )
    conn.commit()
    logger.info("Downloaded clip %s for camera %s", clip_id, cam.id)


def _sync_camera(settings: Settings, conn, cam: CameraConfig, staging_dir: str) -> None:
    camera = connect(cam.ip_address, cam.rtsp_user, cam.rtsp_pass, cam.cloud_password)
    time_correction = camera.getTimeCorrection()

    last_synced_at = _get_or_create_camera_row(conn, cam)
    now = int(datetime.now(timezone.utc).timestamp())
    start_time = (
        int(datetime.fromisoformat(last_synced_at).replace(tzinfo=timezone.utc).timestamp())
        if last_synced_at
        else now - FIRST_RUN_LOOKBACK_SECONDS
    )

    events = camera.getEvents(start_time, now)
    storage_root = active_storage_root(settings.storage_path, settings.nfs_storage_path)

    for event in events:
        try:
            _process_event(conn, cam, camera, event, time_correction, staging_dir, storage_root)
        except Exception:
            logger.exception(
                "Failed to process event %s for camera %s; skipping to next event",
                event.get("start_time"),
                cam.id,
            )

    conn.execute(
        "UPDATE cameras SET last_synced_at = ? WHERE id = ?", (_iso(now), cam.id)
    )
    conn.commit()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = load_settings()
    conn = get_connection(settings.db_path)

    # Enforce retention before pulling new clips, per spec §10.1.
    enforce_retention(conn, settings.max_storage_gb, settings.retention_days)

    staging_dir = "/tmp"
    for cam in settings.cameras:
        try:
            _sync_camera(settings, conn, cam, staging_dir)
        except Exception:
            logger.exception(
                "Sync failed for camera %s; continuing to next camera", cam.id
            )

    conn.close()


if __name__ == "__main__":
    main()
