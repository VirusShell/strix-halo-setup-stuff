"""Detection primitives.

These functions read the live system — they do not mutate anything. All of
them degrade gracefully on non-Linux (returning ``None`` or empty) so the tool
can at least load on a development host without crashing.
"""

from __future__ import annotations

import os
import platform
import re
from pathlib import Path

from . import utils


# -- Kernel / firmware --------------------------------------------------------

# Minimum kernel version for gfx1151 stability per the spec.
MIN_KERNEL = (6, 18, 4)
# Known-bad linux-firmware package version (breaks ROCm on Strix Halo).
BAD_FIRMWARE = "20251125"


def kernel_version() -> str | None:
    """Running kernel version string, e.g. ``6.18.5-generic``. ``None`` off-Linux."""
    if not utils.is_linux():
        return None
    try:
        return platform.release()
    except Exception:  # pragma: no cover
        return None


def parse_kernel_tuple(version: str | None) -> tuple[int, int, int] | None:
    """Extract ``(major, minor, patch)`` from a kernel version string.

    Returns ``None`` when the string doesn't start with at least three numbers.
    """
    if not version:
        return None
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def kernel_meets_minimum() -> bool | None:
    """True when kernel >= ``MIN_KERNEL``. ``None`` if we can't tell."""
    parsed = parse_kernel_tuple(kernel_version())
    if parsed is None:
        return None
    return parsed >= MIN_KERNEL


def linux_firmware_version() -> str | None:
    """Return the installed linux-firmware package version (via dpkg), or None."""
    if not utils.is_linux() or not utils.which("dpkg-query"):
        return None
    try:
        result = utils.run(
            ["dpkg-query", "-W", "-f=${Version}", "linux-firmware"], check=False
        )
        if result.returncode != 0:
            return None
        return (result.stdout or "").strip() or None
    except Exception:  # pragma: no cover
        return None


def firmware_is_bad() -> bool:
    """True when the installed linux-firmware matches the known-bad version."""
    v = linux_firmware_version()
    return bool(v) and BAD_FIRMWARE in v


# -- OS release ---------------------------------------------------------------


def os_release() -> dict[str, str]:
    """Parse ``/etc/os-release`` into a dict. Returns ``{}`` if not present."""
    path = Path("/etc/os-release")
    if not path.exists():
        return {}
    data: dict[str, str] = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" not in line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            data[key.strip()] = value.strip().strip('"')
    except OSError:
        return {}
    return data


def ubuntu_version() -> str | None:
    """Ubuntu VERSION_ID (e.g. ``"24.04"``). Non-Ubuntu returns None."""
    rel = os_release()
    if rel.get("ID", "").lower() != "ubuntu":
        return None
    return rel.get("VERSION_ID") or None


def ubuntu_codename() -> str | None:
    """Ubuntu release codename (e.g. ``"noble"`` for 24.04, ``"oracular"`` for 25.10).

    Read from ``/etc/os-release``'s ``VERSION_CODENAME`` field. Returns None
    if we're not on Ubuntu or the field is absent.
    """
    rel = os_release()
    if rel.get("ID", "").lower() != "ubuntu":
        return None
    return rel.get("VERSION_CODENAME") or None


def dpkg_architecture() -> str | None:
    """Return the output of ``dpkg --print-architecture`` (e.g. ``"amd64"``).

    Used when templates need the architecture for apt sources lines. Returns
    None on non-Debian systems or when dpkg is missing.
    """
    if not utils.is_linux() or not utils.which("dpkg"):
        return None
    try:
        result = utils.run(["dpkg", "--print-architecture"], check=False)
    except Exception:  # pragma: no cover
        return None
    if result.returncode != 0:
        return None
    return (result.stdout or "").strip() or None


# -- Ubuntu upgrade recommendation -------------------------------------------
#
# Ubuntu 26.04 LTS (available 2026-04-23) ships kernel 7.0 with in-tree
# AMDXDNA NPU support and linux-firmware ≥ 20260221. For users stuck on
# 24.04 / 25.10 wanting full NPU + kernel-7.0 support, the recommended
# path is `sudo do-release-upgrade` — *not* the mainline kernel PPA. The
# PPA gets you kernel 7.0 without the matching AMDXDNA bits and firmware.

ULTS_VERSION_MAJOR = 26  # Ubuntu LTS major that fully supports this platform


def ubuntu_upgrade_recommendation() -> str | None:
    """Return a one-line recommendation when the current Ubuntu is behind.

    On Ubuntu 26.04+, returns None (already on a fully-supported release).
    On Ubuntu < 26.04, returns a short string advising `do-release-upgrade`
    when 26.04 is available (2026-04-23).
    """
    ver = ubuntu_version()
    if ver is None:
        return None
    try:
        major = int(ver.split(".")[0])
    except ValueError:
        return None
    if major >= ULTS_VERSION_MAJOR:
        return None
    return (
        "Ubuntu 26.04 LTS (available 2026-04-23) ships kernel 7.0 with "
        "in-tree AMDXDNA NPU support and updated linux-firmware. "
        "'sudo do-release-upgrade' is the preferred path to get there — "
        "avoid the mainline kernel PPA, which skips the matching firmware "
        "and driver pieces."
    )


def ubuntu_is_fully_supported() -> bool | None:
    """True when running on Ubuntu 26.04+ (kernel 7.0+, in-tree AMDXDNA).

    Returns None off-Ubuntu so the caller can choose not to show a verdict.
    """
    ver = ubuntu_version()
    if ver is None:
        return None
    try:
        major = int(ver.split(".")[0])
    except ValueError:
        return None
    return major >= ULTS_VERSION_MAJOR


# -- Memory (proxy for BIOS UMA) ----------------------------------------------


def total_memory_gb() -> float | None:
    """Approximate total system memory in GiB, read from /proc/meminfo."""
    path = Path("/proc/meminfo")
    if not path.exists():
        return None
    try:
        for line in path.read_text().splitlines():
            if line.startswith("MemTotal:"):
                parts = line.split()
                # Format: "MemTotal:       65536000 kB"
                kb = int(parts[1])
                return round(kb / (1024 * 1024), 1)
    except (OSError, IndexError, ValueError):
        return None
    return None


# -- Ports --------------------------------------------------------------------


def port_in_use(port: int) -> bool:
    """True when a TCP listener is bound to ``port``. Uses ``ss``.

    Off-Linux or without ``ss`` installed: returns False (the caller gets a
    best-effort answer; actual bind will fail loudly at service start).
    """
    if not utils.is_linux() or not utils.which("ss"):
        return False
    try:
        result = utils.run(
            ["ss", "-H", "-tln", f"sport = :{port}"], check=False
        )
    except Exception:  # pragma: no cover
        return False
    return bool((result.stdout or "").strip())


def what_uses_port(port: int) -> str | None:
    """Return a human-readable hint about which process holds ``port``.

    ``ss -tlnp`` requires root to show process names for other users' sockets.
    If the info isn't available we return None rather than guess.
    """
    if not utils.is_linux() or not utils.which("ss"):
        return None
    result = utils.run(["ss", "-tlnp", f"sport = :{port}"], check=False)
    line = (result.stdout or "").strip()
    if not line:
        return None
    # Return only the last "users:" segment to the caller for display.
    for row in line.splitlines():
        match = re.search(r'users:\(\("([^"]+)"', row)
        if match:
            return match.group(1)
    return None


# -- User groups --------------------------------------------------------------


def user_groups(user: str | None = None) -> list[str]:
    """Return the Unix groups for ``user`` (defaults to current). Empty off-Linux."""
    if not utils.is_linux() or not utils.which("id"):
        return []
    user = user or utils.current_user()
    result = utils.run(["id", "-nG", user], check=False)
    if result.returncode != 0:
        return []
    return (result.stdout or "").strip().split()


def user_in_group(group: str, user: str | None = None) -> bool:
    return group in user_groups(user)


# -- Service runtime detection ------------------------------------------------


def docker_available() -> bool:
    return utils.is_linux() and utils.which("docker") is not None


def docker_container_running(name_or_substring: str) -> bool:
    """True when a docker container whose name contains the substring is running."""
    if not docker_available():
        return False
    result = utils.run(
        ["docker", "ps", "--format", "{{.Names}}"], check=False
    )
    if result.returncode != 0:
        return False
    for line in (result.stdout or "").splitlines():
        if name_or_substring in line:
            return True
    return False


def distrobox_container_exists(name: str) -> bool:
    if not utils.which("distrobox"):
        return False
    result = utils.run(["distrobox", "list"], check=False)
    if result.returncode != 0:
        return False
    return any(name in line for line in (result.stdout or "").splitlines())


def systemd_unit_active(unit: str) -> bool:
    """``systemctl is-active --quiet <unit>`` returns 0 when active."""
    if not utils.which("systemctl"):
        return False
    result = utils.run(
        ["systemctl", "is-active", "--quiet", unit], check=False
    )
    return result.returncode == 0


def sshd_running() -> bool:
    return systemd_unit_active("ssh") or systemd_unit_active("sshd")


# -- Summary and issues -------------------------------------------------------


def system_summary() -> list[str]:
    """Return a list of one-line strings describing the current system."""
    lines: list[str] = []
    rel = os_release()
    if rel:
        name = rel.get("PRETTY_NAME") or rel.get("NAME") or "Linux"
        lines.append(f"OS: {name}")
    kernel = kernel_version()
    if kernel:
        lines.append(f"Kernel: {kernel}")
    mem = total_memory_gb()
    if mem:
        lines.append(f"Total RAM (visible to OS): {mem} GiB")
    fw = linux_firmware_version()
    if fw:
        lines.append(f"linux-firmware: {fw}")
    return lines


def known_issues() -> list[str]:
    """Check for spec-listed known-bad conditions. Returns human-readable strings."""
    issues: list[str] = []
    ok = kernel_meets_minimum()
    if ok is False:
        min_str = ".".join(str(n) for n in MIN_KERNEL)
        issues.append(
            f"Kernel {kernel_version()} is below the recommended minimum ({min_str}) "
            "for gfx1151 stability."
        )
    if firmware_is_bad():
        issues.append(
            f"linux-firmware {linux_firmware_version()} is known to break ROCm. "
            f"Avoid the {BAD_FIRMWARE} version."
        )
    return issues


def brief_environment_line(cfg: dict) -> str:
    """One-line environment summary shown above the main menu."""
    bits: list[str] = []
    rel = os_release()
    if rel.get("PRETTY_NAME"):
        bits.append(rel["PRETTY_NAME"])
    kernel = kernel_version()
    if kernel:
        bits.append(f"Kernel {kernel}")
    mode = cfg.get("host", {}).get("mode", "")
    if mode:
        bits.append(mode.capitalize())
    return " · ".join(bits) if bits else ""
