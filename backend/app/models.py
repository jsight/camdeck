"""Pydantic request/response models matching the endpoint contracts in spec §6.3/§6.4."""
from typing import Literal, Optional

from pydantic import BaseModel


class Camera(BaseModel):
    id: str
    name: str
    thumbnail_url: str
    is_online: bool
    ptz_capable: bool


class CameraStatus(BaseModel):
    id: str
    is_online: bool
    last_synced_at: Optional[str] = None


class Status(BaseModel):
    disk_used_gb: float
    disk_free_gb: float
    storage_backend: Literal["microsd", "nfs"]
    camera_statuses: list[CameraStatus]


class LiveStream(BaseModel):
    hls_url: str


class Clip(BaseModel):
    id: str
    camera_id: str
    timestamp: str
    duration: Optional[int] = None
    thumbnail_url: str
    download_url: str


class ClipList(BaseModel):
    clips: list[Clip]
    total: int
    page: int


class PtzMoveRequest(BaseModel):
    direction: Literal["up", "down", "left", "right"]
    step: Optional[int] = None


class PtzPresetRequest(BaseModel):
    name: str


class PtzGotoPresetRequest(BaseModel):
    preset_id: str


class Preset(BaseModel):
    id: str
    name: str
