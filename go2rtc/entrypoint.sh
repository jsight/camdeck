#!/bin/sh
set -e

python3 /generate_go2rtc_config.py /config/cameras.yaml /config/go2rtc.yaml

exec go2rtc
