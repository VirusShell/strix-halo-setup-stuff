"""Shared utilities: subprocess wrappers, backups, time helpers.

Python 3.12+, stdlib only.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


# -- Time ---------------------------------------------------------------------


def iso_date() -> str:
    """ISO 8601 date-only string for today (local time). Example: ``2026-04-20``."""
    return datetime.now().strftime("%Y-%m-%d")


def iso_timestamp_compact() -> str:
    """Compact ISO 8601 timestamp suitable for filenames: ``20260420T143000``."""
    return datetime.now().strftime("%Y%m%dT%H%M%S")


def iso_datetime_utc() -> str:
    """Full UTC ISO 8601 timestamp. Example: ``2026-04-20T14:30:00Z``."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# -- Filesystem ---------------------------------------------------------------


def backup_file(path: Path, tool_root: Path) -> Path | None:
    """Copy ``path`` into ``<tool_root>/backups/<relative-path>.bak.TIMESTAMP``.

    Backups live inside the tool directory so they share the tool's lifecycle
    (delete the tool directory, backups go with it) and so we never need
    write access to system directories just to save a copy.

    Examples:
      /etc/default/grub         → <tool_root>/backups/etc/default/grub.bak.…
      ~/ai-stack/core/x/foo.yml → <tool_root>/backups/home/vir/ai-stack/…

    Returns the backup path, or ``None`` if the source doesn't exist.
    """
    path = Path(path)
    if not path.exists():
        return None

    # Strip the path anchor ("/" on POSIX, "C:\\" on Windows) to get a
    # relative key we can safely join under backups/.
    parts = path.parts
    if path.anchor and parts:
        parts = parts[1:]
    rel = Path(*parts) if parts else Path(path.name)

    backup_dir = Path(tool_root) / "backups" / rel.parent
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup = backup_dir / f"{rel.name}.bak.{iso_timestamp_compact()}"
    shutil.copy2(path, backup)
    return backup


def expand_path(path: str | Path) -> Path:
    """Expand ``~`` and environment variables, return a resolved ``Path``."""
    return Path(os.path.expandvars(os.path.expanduser(str(path))))


# -- Subprocess ---------------------------------------------------------------


class CommandError(RuntimeError):
    """A subprocess call returned non-zero."""

    def __init__(self, cmd: list[str], returncode: int, stdout: str, stderr: str):
        self.cmd = cmd
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        super().__init__(
            f"Command failed (exit {returncode}): {' '.join(cmd)}\n"
            f"stderr: {stderr.strip()}"
        )


def run(
    cmd: list[str],
    *,
    capture: bool = True,
    check: bool = True,
    input_text: str | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a command. Captures output as text by default. Raises ``CommandError``
    when ``check`` is true and exit status is non-zero."""
    result = subprocess.run(
        cmd,
        capture_output=capture,
        text=True,
        input=input_text,
        env=env,
        check=False,
    )
    if check and result.returncode != 0:
        raise CommandError(
            cmd, result.returncode, result.stdout or "", result.stderr or ""
        )
    return result


def run_sudo(
    cmd: list[str],
    *,
    capture: bool = True,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Prepend ``sudo`` and run. ``sudo`` is expected to be interactive if a
    password is needed — we do not pipe a password.
    """
    return run(["sudo", *cmd], capture=capture, check=check)


def run_interactive(cmd: list[str]) -> int:
    """Run a command with inherited stdio (user sees output live). Returns exit code."""
    return subprocess.call(cmd)


def which(binary: str) -> str | None:
    """Locate a binary on PATH. Returns its absolute path or ``None``."""
    return shutil.which(binary)


# -- Environment hints --------------------------------------------------------


def is_root() -> bool:
    """True when running as uid 0. The tool does not require root — it uses
    ``sudo`` for specific operations — but this is useful for detection."""
    return hasattr(os, "geteuid") and os.geteuid() == 0


def is_linux() -> bool:
    """True on Linux. The tool is not expected to run on other platforms."""
    return sys.platform.startswith("linux")


def current_user() -> str:
    """Login user name (respects SUDO_USER when the tool was invoked via sudo)."""
    return os.environ.get("SUDO_USER") or os.environ.get("USER") or "unknown"
