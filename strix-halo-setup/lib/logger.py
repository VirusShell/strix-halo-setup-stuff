"""Session logger — one log file per run under ``<tool_root>/logs/``.

Captures timestamped ui messages and subprocess output so silent failures
leave a diagnostic trail. Initialised once at startup; writes are no-ops
when logging is disabled.
"""

from __future__ import annotations

import io
import os
from datetime import datetime
from pathlib import Path


_handle: io.TextIOWrapper | None = None
_enabled: bool = False
_verbose: bool = False
_log_path: Path | None = None


def init(
    tool_root: Path,
    *,
    enabled: bool = True,
    verbose: bool = False,
    keep_last: int = 10,
) -> Path | None:
    """Open a new log file. Returns its path, or None when disabled."""
    global _handle, _enabled, _verbose, _log_path
    _enabled = enabled
    _verbose = verbose
    if not enabled:
        return None
    logs_dir = Path(tool_root) / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    _rotate(logs_dir, keep_last)
    _log_path = logs_dir / f"setup-{datetime.now().strftime('%Y%m%dT%H%M%S')}.log"
    _handle = open(_log_path, "a", encoding="utf-8", buffering=1)  # noqa: SIM115
    _handle.write(
        f"=== Strix Halo Setup Tool — {datetime.now().isoformat()} "
        f"(pid {os.getpid()}) ===\n"
    )
    return _log_path


def write(level: str, msg: str) -> None:
    """Append a timestamped line to the log."""
    if _handle is None:
        return
    ts = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    _handle.write(f"[{ts}] [{level}] {msg}\n")


def cmd_start(argv: list[str]) -> None:
    """Log a subprocess invocation."""
    if _handle is None:
        return
    ts = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    _handle.write(f"\n[{ts}] $ {' '.join(argv)}\n")


def cmd_output(line: str) -> None:
    """Log one line of subprocess stdout/stderr."""
    if _handle is None:
        return
    _handle.write(line if line.endswith("\n") else line + "\n")


def cmd_exit(returncode: int) -> None:
    """Log the exit code of a subprocess."""
    if _handle is None:
        return
    _handle.write(f"[exit {returncode}]\n")


def handle() -> io.TextIOWrapper | None:
    """Return the open file handle, or None."""
    return _handle


def is_enabled() -> bool:
    return _enabled


def is_verbose() -> bool:
    return _verbose


def log_path() -> Path | None:
    return _log_path


def close() -> None:
    """Flush and close the log file."""
    global _handle
    if _handle is not None:
        _handle.write(f"\n=== session end — {datetime.now().isoformat()} ===\n")
        _handle.close()
        _handle = None


def _rotate(logs_dir: Path, keep: int) -> None:
    """Remove oldest log files so only ``keep - 1`` remain (room for the new one)."""
    existing = sorted(logs_dir.glob("setup-*.log"))
    while len(existing) >= keep:
        try:
            existing[0].unlink()
        except OSError:
            pass
        existing = existing[1:]
