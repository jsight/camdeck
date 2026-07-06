#!/usr/bin/env python3
"""Generate go2rtc.yaml from cameras.yaml so the two camera lists never drift.

Run at container startup (see entrypoint.sh) rather than hand-maintained,
since keeping two separate camera lists in sync across 4-6 varied camera
models invites drift.
"""
import sys

import yaml


def build_go2rtc_config(cameras_config: dict) -> dict:
    streams = {}
    for cam in cameras_config["cameras"]:
        url = (
            f"rtsp://{cam['rtsp_user']}:{cam['rtsp_pass']}"
            f"@{cam['ip_address']}:554{cam['stream_path']}"
        )
        streams[cam["id"]] = [url]

    return {
        "streams": streams,
        "api": {"listen": "127.0.0.1:1984"},
        "rtsp": {"listen": "127.0.0.1:8554"},
        # LAN-only fallback, not exposed through the Cloudflare Tunnel.
        "webrtc": {"listen": ":8555"},
        # HLS is served automatically per-stream at /api/stream.m3u8?src={name} —
        # no extra config needed here.
        "hls": {},
    }


def main(cameras_path: str, output_path: str) -> None:
    with open(cameras_path) as f:
        cameras_config = yaml.safe_load(f)

    go2rtc_config = build_go2rtc_config(cameras_config)

    with open(output_path, "w") as f:
        yaml.safe_dump(go2rtc_config, f, default_flow_style=False, sort_keys=False)


if __name__ == "__main__":
    cameras_path = sys.argv[1] if len(sys.argv) > 1 else "/config/cameras.yaml"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "/config/go2rtc.yaml"
    main(cameras_path, output_path)
