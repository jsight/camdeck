"""Loads .env-style environment variables and cameras.yaml into one Settings object."""
import os
from typing import Optional

import yaml
from pydantic import BaseModel


class CameraConfig(BaseModel):
    id: str
    name: str
    model: str = "unknown"
    ip_address: str
    rtsp_user: str
    rtsp_pass: str
    cloud_password: str = ""
    stream_path: str = "/stream1"
    ptz_capable: bool = False


class Settings(BaseModel):
    storage_path: str
    nfs_storage_path: Optional[str] = None
    max_storage_gb: float
    retention_days: int
    sync_interval_minutes: int
    db_path: str
    cameras: list[CameraConfig]

    def camera_by_id(self, camera_id: str) -> Optional[CameraConfig]:
        return next((c for c in self.cameras if c.id == camera_id), None)


def load_settings(
    cameras_path: Optional[str] = None, env: Optional[dict] = None
) -> Settings:
    env = env if env is not None else os.environ
    cameras_path = cameras_path or env.get("CAMERAS_CONFIG_PATH", "cameras.yaml")

    with open(cameras_path) as f:
        cameras_data = yaml.safe_load(f)
    cameras = [CameraConfig(**c) for c in cameras_data["cameras"]]

    return Settings(
        storage_path=env.get("STORAGE_PATH", "/storage/clips"),
        nfs_storage_path=env.get("NFS_STORAGE_PATH") or None,
        max_storage_gb=float(env.get("MAX_STORAGE_GB", 25)),
        retention_days=int(env.get("RETENTION_DAYS", 14)),
        sync_interval_minutes=int(env.get("SYNC_INTERVAL_MINUTES", 5)),
        db_path=env.get("DB_PATH", "/storage/db.sqlite"),
        cameras=cameras,
    )
