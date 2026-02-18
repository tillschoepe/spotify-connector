FROM rust:1-slim-bookworm AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config libssl-dev libasound2-dev libpulse-dev \
    && rm -rf /var/lib/apt/lists/*

RUN cargo install librespot --git https://github.com/librespot-org/librespot --features pulseaudio-backend

FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 libasound2 libpulse0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /usr/local/cargo/bin/librespot /usr/local/bin/librespot
COPY on_event.sh /on_event.sh
COPY monitor.py /monitor.py
RUN chmod +x /on_event.sh

CMD ["python3", "/monitor.py"]
