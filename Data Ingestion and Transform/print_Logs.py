# print_Logs.py — Writes errors to a log file during the pipeline run.
# Multiple threads write concurrently, so there's a lock to keep entries from colliding.

from __future__ import annotations
from datetime import datetime, UTC
from pathlib import Path
import threading, traceback
from config import PROCESSED_DATA_FOLDER

# Module-level variables shared across all calls
_LOG_PATH: Path | None = None   # Will be set when configure_error_logging() is called
_LOCK = threading.Lock()        # Prevents multiple threads from writing at once


def configure_error_logging(base_dir: Path, filename: str = "pipeline_errors.log") -> None:
    """Set up the log file path. Call this once at the start of the pipeline."""
    global _LOG_PATH
    log_dir = base_dir / PROCESSED_DATA_FOLDER
    log_dir.mkdir(parents=True, exist_ok=True)
    _LOG_PATH = log_dir / filename


def _write(level: str, message: str) -> None:
    """Write one line to the log file with a timestamp and thread name."""
    if _LOG_PATH is None:
        return
    ts = datetime.now(UTC).isoformat(timespec="seconds")
    with _LOCK:
        with open(_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"{ts} | {level} | {threading.current_thread().name} | {message}\n")


def log_error(message: str) -> None:
    """Write an error message to the log."""
    _write("ERROR", message)


def log_exception(message: str) -> None:
    """Log an error message along with the full traceback for debugging."""
    _write("ERROR", f"{message} | {traceback.format_exc().strip()}")
