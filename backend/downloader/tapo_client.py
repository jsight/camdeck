"""Thin wrapper around pytapo.

Connects to a camera's local API using its camera-account credentials (LAN
IP + RTSP user/pass from cameras.yaml) — the cloud account password is only
passed through when a caller needs cloud-authenticated recording access.
Shared by the downloader sync (recording history/clips) and the backend's
PTZ endpoints (motor/preset control).

Preset method names are pinned against pytapo==3.4.18 — these have shifted
across releases, so re-check against pytapo.Tapo's source if upgrading.
"""
from pytapo import Tapo


def connect(ip_address: str, rtsp_user: str, rtsp_pass: str, cloud_password: str = "") -> Tapo:
    """Connect to a camera's local API using its camera-account credentials."""
    return Tapo(ip_address, rtsp_user, rtsp_pass, cloudPassword=cloud_password)


def is_ptz_supported(camera: Tapo) -> bool:
    return camera.isSupportingPresets()


def move(camera: Tapo, x: int, y: int) -> None:
    """Move the motor by (x, y) degrees. Direction->coordinate mapping is the caller's job."""
    camera.moveMotor(x, y)


def list_presets(camera: Tapo) -> dict[str, str]:
    """Return {preset_id: preset_name} for all saved presets."""
    return camera.getPresets()


def save_preset(camera: Tapo, name: str) -> None:
    """Save the camera's current position as a new named preset."""
    camera.savePreset(name)


def goto_preset(camera: Tapo, preset_id: str) -> None:
    """Move the camera to a previously saved preset position."""
    camera.setPreset(preset_id)
