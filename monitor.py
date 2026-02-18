import os
import sys
import subprocess
import threading
import logging
import signal

FIFO_PATH = "/tmp/spotify-events"
SHUTDOWN_AFTER_SECONDS = int(os.environ.get("SHUTDOWN_AFTER_SECONDS", "300"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("spotify-connect")

shutdown_timer: threading.Timer | None = None


def on_shutdown_timeout():
    logger.warning("SHUTDOWN REQUESTED")


def cancel_timer():
    global shutdown_timer
    if shutdown_timer:
        shutdown_timer.cancel()
        shutdown_timer = None
        logger.info("Shutdown timer cancelled")


def start_timer():
    global shutdown_timer
    cancel_timer()
    shutdown_timer = threading.Timer(SHUTDOWN_AFTER_SECONDS, on_shutdown_timeout)
    shutdown_timer.daemon = True
    shutdown_timer.start()
    logger.info("Shutdown timer started (%ds)", SHUTDOWN_AFTER_SECONDS)


def handle_event(event: str):
    if event in ("playing", "started", "change"):
        logger.info("Playback started")
        cancel_timer()
    elif event == "paused":
        logger.info("Playback paused")
        start_timer()
    elif event == "stopped":
        logger.info("Playback stopped")
        start_timer()
    elif event == "session_disconnected":
        logger.info("Session disconnected")
        start_timer()


def build_command() -> list[str]:
    speaker_name = os.environ.get("SPEAKER_NAME")
    if not speaker_name:
        logger.error("SPEAKER_NAME environment variable is required")
        sys.exit(1)

    cmd = [
        "librespot",
        "--name", speaker_name,
        "--backend", os.environ.get("AUDIO_BACKEND", "alsa"),
        "--bitrate", os.environ.get("BITRATE", "320"),
        "--initial-volume", os.environ.get("INITIAL_VOLUME", "80"),
        "--device-type", os.environ.get("DEVICE_TYPE", "speaker"),
        "--enable-volume-normalisation",
        "--onevent", "/on_event.sh",
    ]
    extra = os.environ.get("LIBRESPOT_ARGS", "")
    if extra:
        cmd.extend(extra.split())
    return cmd


def main():
    if os.path.exists(FIFO_PATH):
        os.remove(FIFO_PATH)
    os.mkfifo(FIFO_PATH)

    cmd = build_command()
    logger.info("Starting librespot: %s", " ".join(cmd))
    process = subprocess.Popen(cmd)

    def on_signal(sig, _):
        logger.info("Shutting down...")
        cancel_timer()
        process.terminate()
        process.wait()
        sys.exit(0)

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)

    try:
        while process.poll() is None:
            with open(FIFO_PATH, "r") as fifo:
                for line in fifo:
                    event = line.strip()
                    if event:
                        handle_event(event)
    except Exception:
        logger.exception("Monitor error")
    finally:
        cancel_timer()
        process.terminate()
        process.wait()
        sys.exit(process.returncode or 1)


if __name__ == "__main__":
    main()
