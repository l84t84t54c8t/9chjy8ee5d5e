import logging
import shutil
import threading
import time
from pathlib import Path

from flask import Flask

app = Flask(__name__)

CLEANUP_INTERVAL_SECONDS = 4 * 60 * 60
CLEANUP_DIRECTORIES = (Path("downloads"), Path("cache"))


def _ensure_directories_exist() -> None:
    for directory in CLEANUP_DIRECTORIES:
        directory.mkdir(parents=True, exist_ok=True)


def _cleanup_directories() -> None:
    for directory in CLEANUP_DIRECTORIES:
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            continue

        for item in directory.iterdir():
            try:
                if item.is_dir():
                    shutil.rmtree(item)
                elif item.suffix == ".temp":
                    continue
                else:
                    item.unlink()
            except OSError as exc:
                app.logger.warning("Failed to remove %s: %s", item, exc)


def _start_cleanup_worker() -> None:
    def cleanup_loop() -> None:
        while True:
            _cleanup_directories()
            time.sleep(CLEANUP_INTERVAL_SECONDS)

    threading.Thread(target=cleanup_loop, daemon=True, name="cleanup-worker").start()


@app.route("/")
def hello():
    return "Radhe Radhe"


log = logging.getLogger("werkzeug")
log.setLevel(logging.ERROR)
app.logger.disabled = True

_ensure_directories_exist()
_start_cleanup_worker()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
