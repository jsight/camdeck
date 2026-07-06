"""PTZ move/preset endpoints (spec §6.4)."""
import threading
import time

from fastapi import APIRouter, HTTPException, Request

from app.config import CameraConfig
from app.models import Preset, PtzGotoPresetRequest, PtzMoveRequest, PtzPresetRequest
from downloader import tapo_client

router = APIRouter(prefix="/api/cameras", tags=["ptz"])

DEFAULT_STEP_DEGREES = 5
MIN_MOVE_INTERVAL_SECONDS = 0.25  # within the spec's 200-300ms debounce window

_last_move_at: dict[str, float] = {}
_debounce_lock = threading.Lock()

_DIRECTION_VECTORS = {
    "up": (0, 1),
    "down": (0, -1),
    "left": (-1, 0),
    "right": (1, 0),
}


def _get_ptz_camera(request: Request, camera_id: str) -> CameraConfig:
    settings = request.app.state.settings
    cam = settings.camera_by_id(camera_id)
    if cam is None:
        raise HTTPException(status_code=404, detail=f"Unknown camera '{camera_id}'")
    if not cam.ptz_capable:
        raise HTTPException(
            status_code=400, detail=f"Camera '{camera_id}' is not PTZ-capable"
        )
    return cam


def _connect(cam: CameraConfig):
    return tapo_client.connect(cam.ip_address, cam.rtsp_user, cam.rtsp_pass, cam.cloud_password)


def _is_debounced(camera_id: str) -> bool:
    """True if this move arrives too soon after the last accepted one."""
    now = time.monotonic()
    with _debounce_lock:
        last = _last_move_at.get(camera_id, 0.0)
        if now - last < MIN_MOVE_INTERVAL_SECONDS:
            return True
        _last_move_at[camera_id] = now
        return False


@router.post("/{camera_id}/ptz/move")
def move(camera_id: str, body: PtzMoveRequest, request: Request) -> dict:
    cam = _get_ptz_camera(request, camera_id)

    if _is_debounced(camera_id):
        # Drop excess moves rather than erroring — a user holding a
        # directional button should get a steady rate, not error spam, and
        # this holds even if the frontend's own throttling misbehaves.
        return {"ok": True}

    dx, dy = _DIRECTION_VECTORS[body.direction]
    step = body.step or DEFAULT_STEP_DEGREES
    camera = _connect(cam)
    tapo_client.move(camera, dx * step, dy * step)
    return {"ok": True}


@router.get("/{camera_id}/ptz/presets", response_model=list[Preset])
def list_presets(camera_id: str, request: Request) -> list[Preset]:
    cam = _get_ptz_camera(request, camera_id)
    camera = _connect(cam)
    presets = tapo_client.list_presets(camera)
    return [Preset(id=preset_id, name=name) for preset_id, name in presets.items()]


@router.post("/{camera_id}/ptz/presets", response_model=Preset)
def save_preset(camera_id: str, body: PtzPresetRequest, request: Request) -> Preset:
    cam = _get_ptz_camera(request, camera_id)
    camera = _connect(cam)
    tapo_client.save_preset(camera, body.name)

    # pytapo's savePreset doesn't return the new preset's id, so look it up
    # by name from the refreshed preset list.
    presets = tapo_client.list_presets(camera)
    matching_ids = [pid for pid, name in presets.items() if name == body.name]
    new_id = matching_ids[-1] if matching_ids else ""
    return Preset(id=new_id, name=body.name)


@router.post("/{camera_id}/ptz/preset")
def goto_preset(camera_id: str, body: PtzGotoPresetRequest, request: Request) -> dict:
    cam = _get_ptz_camera(request, camera_id)
    camera = _connect(cam)
    tapo_client.goto_preset(camera, body.preset_id)
    return {"ok": True}
