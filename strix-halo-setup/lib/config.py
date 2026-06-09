"""Load and save ``config.toml`` / ``state.toml``.

Python 3.11+ has ``tomllib`` for reading TOML, but stdlib has no TOML *writer*.
We emit TOML by hand — the surface we write is small and flat enough that a
focused writer is safer than a generic one.

Both files live inside the tool directory so that the tool is self-contained:
delete the directory, delete the state.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from . import utils


__all__ = [
    "TOOL_VERSION",
    "default_config",
    "default_state",
    "load_or_init",
    "load_config",
    "save_config",
    "load_state",
    "save_state",
    "mark_installed",
    "unmark_installed",
    "mark_host_done",
    "set_reboot_pending",
    "set_port_override",
    "save_service_config",
    "load_service_config",
    "reset_state",
]


TOOL_VERSION = "0.16.0"

CONFIG_FILENAME = "config.toml"
STATE_FILENAME = "state.toml"


# -- Defaults -----------------------------------------------------------------


def default_config() -> dict:
    return {
        "tool": {"version": TOOL_VERSION},
        "host": {
            "group": "ai-stack",
        },
        "paths": {
            "compose_dir": "~/ai-stack/core",
            "models_dir": "",
        },
        "ports": {},
        "service_config": {},
        "logging": {
            "enabled": True,
            "verbose": False,
            "keep_last": 10,
        },
    }


def default_state() -> dict:
    return {
        "installed": {},
        "host": {},
        "reboot_pending": False,
    }


# -- Read ---------------------------------------------------------------------


def load_config(tool_root: Path) -> dict:
    """Read ``config.toml``, merging in any missing defaults.

    Handles migration from the pre-v0.10.0 ``host.infra_root`` layout to the
    ``[paths]`` table.
    """
    path = Path(tool_root) / CONFIG_FILENAME
    data = _read_toml(path) if path.exists() else {}
    cfg = _deep_merge(default_config(), data)
    cfg["tool"]["version"] = TOOL_VERSION
    cfg["_migrated"] = _migrate_infra_root(cfg)
    return cfg


def _migrate_infra_root(cfg: dict) -> bool:
    """One-time migration: ``host.infra_root`` → ``paths.compose_dir``.

    Returns ``True`` when migration was performed (caller should save).
    """
    old_root = cfg.get("host", {}).pop("infra_root", None)
    if old_root is None:
        return False
    paths = cfg.setdefault("paths", {})
    default_compose = default_config()["paths"]["compose_dir"]
    if paths.get("compose_dir", default_compose) == default_compose:
        paths["compose_dir"] = f"{old_root}/core"
    return True


def load_state(tool_root: Path) -> dict:
    """Read ``state.toml``, merging in any missing defaults."""
    path = Path(tool_root) / STATE_FILENAME
    data = _read_toml(path) if path.exists() else {}
    return _deep_merge(default_state(), data)


def load_or_init(tool_root: Path) -> tuple[dict, dict, bool]:
    """Return ``(config, state, first_run)``.

    ``first_run`` is ``True`` when ``state.toml`` did not exist and this call
    has just created defaults in memory (the caller is expected to collect
    onboarding answers before writing it out).

    If ``config.toml`` is missing but ``state.toml`` exists (not a first
    run), defaults are written to disk immediately so the file is always
    present after this call.
    """
    tool_root = Path(tool_root)
    first_run = not (tool_root / STATE_FILENAME).exists()
    config_missing = not (tool_root / CONFIG_FILENAME).exists()
    cfg = load_config(tool_root)
    state = load_state(tool_root)
    migrated = cfg.pop("_migrated", False)
    if (config_missing and not first_run) or migrated:
        save_config(tool_root, cfg)
    return cfg, state, first_run


def _read_toml(path: Path) -> dict:
    with open(path, "rb") as fh:
        return tomllib.load(fh)


# -- Write --------------------------------------------------------------------


def save_config(tool_root: Path, cfg: dict) -> None:
    _write_toml(Path(tool_root) / CONFIG_FILENAME, cfg, header=_config_header())


def save_state(tool_root: Path, state: dict) -> None:
    _write_toml(Path(tool_root) / STATE_FILENAME, state, header=_state_header())


def _config_header() -> str:
    return (
        "# Strix Halo Setup Tool — user configuration\n"
        "# Edit freely. Unknown keys are ignored; missing keys fall back to defaults.\n"
    )


def _state_header() -> str:
    return (
        "# Strix Halo Setup Tool — activity state\n"
        "# Tracks what the tool has done. Safe to delete (the tool will re-detect\n"
        "# what's installed on next run).\n"
    )


# -- State mutations (each saves to disk immediately) -------------------------


def mark_installed(tool_root: Path, state: dict, service_name: str) -> dict:
    state.setdefault("installed", {})[service_name] = utils.iso_date()
    save_state(tool_root, state)
    return state


def unmark_installed(tool_root: Path, state: dict, service_name: str) -> dict:
    """Remove a service from the installed registry."""
    state.get("installed", {}).pop(service_name, None)
    save_state(tool_root, state)
    return state


def mark_host_done(tool_root: Path, state: dict, step: str) -> dict:
    state.setdefault("host", {})[step] = utils.iso_date()
    save_state(tool_root, state)
    return state


def set_reboot_pending(tool_root: Path, state: dict, pending: bool) -> dict:
    state["reboot_pending"] = bool(pending)
    save_state(tool_root, state)
    return state


def set_port_override(tool_root: Path, cfg: dict, service_name: str, port: int) -> dict:
    cfg.setdefault("ports", {})[service_name] = port
    save_config(tool_root, cfg)
    return cfg


def save_service_config(
    tool_root: Path, cfg: dict, service_name: str, values: dict,
) -> dict:
    """Save config option values under ``[service_config.<service_name>]``."""
    cfg.setdefault("service_config", {})[service_name] = dict(values)
    save_config(tool_root, cfg)
    return cfg


def load_service_config(cfg: dict, service_name: str) -> dict:
    """Load saved config values for a service. Returns ``{}`` if none saved."""
    return dict(cfg.get("service_config", {}).get(service_name, {}))


def reset_state(tool_root: Path) -> bool:
    """Delete ``state.toml`` if present. Returns ``True`` when removed."""
    path = Path(tool_root) / STATE_FILENAME
    if path.exists():
        path.unlink()
        return True
    return False


# -- TOML writer --------------------------------------------------------------
#
# stdlib does not ship a TOML writer. We emit a restricted subset sufficient
# for our needs: top-level tables with flat scalar keys. No arrays of tables,
# no nested tables beyond one level, no multiline strings. Attempting to write
# anything else raises ``ValueError`` so we don't silently produce malformed
# output.


def _write_toml(path: Path, data: dict, *, header: str = "") -> None:
    """Emit ``data`` as TOML and write to ``path`` atomically-ish.

    Supports one level of sub-tables (e.g. ``[service_config.open-webui]``).
    Raises ``ValueError`` if nesting exceeds two levels.
    """
    out_lines: list[str] = []
    if header:
        out_lines.append(header.rstrip() + "\n")

    top_scalars = {k: v for k, v in data.items() if not isinstance(v, dict)}
    if top_scalars:
        for k, v in top_scalars.items():
            out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
        out_lines.append("")

    for table_name, table in data.items():
        if not isinstance(table, dict):
            continue

        has_subtables = any(isinstance(v, dict) for v in table.values())

        if not has_subtables:
            out_lines.append(f"[{_toml_key(table_name)}]")
            for k, v in table.items():
                out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
            out_lines.append("")
            continue

        scalars = {k: v for k, v in table.items() if not isinstance(v, dict)}
        if scalars:
            out_lines.append(f"[{_toml_key(table_name)}]")
            for k, v in scalars.items():
                out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
            out_lines.append("")

        for sub_name, sub in table.items():
            if not isinstance(sub, dict):
                continue
            out_lines.append(
                f"[{_toml_key(table_name)}.{_toml_key(sub_name)}]"
            )
            for k, v in sub.items():
                if isinstance(v, dict):
                    raise ValueError(
                        f"Nested table [{table_name}.{sub_name}.{k}] too deep."
                    )
                out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
            out_lines.append("")

    path.write_text("\n".join(out_lines), encoding="utf-8")


def _toml_key(key: str) -> str:
    """Bare key if it's a simple identifier; quoted otherwise."""
    if key.replace("_", "").replace("-", "").isalnum():
        return key
    return _toml_string(key)


def _toml_scalar(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, str):
        return _toml_string(value)
    raise ValueError(f"Unsupported TOML value type: {type(value).__name__}")


def _toml_string(s: str) -> str:
    """Emit a basic TOML string — escape backslash, quote, control chars."""
    escaped = (
        s.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


# -- Merge helper -------------------------------------------------------------


def _deep_merge(base: dict, override: dict) -> dict:
    """Return a new dict with ``override`` layered on top of ``base``.

    Supports two levels of nesting: flat tables (``[ports]``) and
    table-of-tables (``[service_config.open-webui]``).
    """
    result = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.items()}
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            for sk, sv in v.items():
                if isinstance(sv, dict) and isinstance(result[k].get(sk), dict):
                    result[k][sk] = {**result[k][sk], **sv}
                else:
                    result[k][sk] = sv
        else:
            result[k] = v
    return result
