FROM alexxit/go2rtc:latest

RUN apk add --no-cache python3 py3-yaml

COPY generate_go2rtc_config.py /generate_go2rtc_config.py
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
