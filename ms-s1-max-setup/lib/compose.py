"""Docker Compose installer helpers.

Each compose-based service gets its own directory under ``compose_dir`` —
no multi-service compose files. The template provides the YAML body; the
tool writes it, substitutes placeholders, then runs
``docker compose pull`` and ``docker compose up -d``.
"""

from __future__ import annotations

import os
import secrets
import tomllib
from pathlib import Path

from . import detect, ui, utils


def _docker_cmd() -> list[str]:
    """Return the docker command prefix — ``["sudo", "docker"]`` when the
    current process can't reach the daemon socket, ``["docker"]`` otherwise."""
    sock = Path("/var/run/docker.sock")
    if sock.exists() and os.access(sock, os.R_OK | os.W_OK):
        return ["docker"]
    return ["sudo", "docker"]


def ensure_docker(tool_root: Path, cfg: dict, state: dict) -> tuple[bool, dict]:
    """Ensure Docker Engine is available; offer to install if not.

    Returns ``(ok, state)``. State is updated when the prereq install
    succeeds so that docker is tracked in ``state.toml``.
    """
    if utils.which("docker") is not None:
        return True, state

    ui.warn("Docker Engine is not installed.")
    template_path = tool_root / "templates" / "native" / "docker.toml"
    if not template_path.exists():
        ui.error(
            f"Cannot auto-install — expected template not found: {template_path}\n"
            "Install manually:  sudo apt install -y docker-ce docker-ce-cli"
        )
        return False, state

    if not ui.prompt_yes_no(
        "Install Docker Engine now via apt (sudo required)?", default=True,
    ):
        ui.info("Skipped. Install Docker via the Services menu before retrying.")
        return False, state

    from . import config as config_mod
    from . import services as services_mod  # local — avoid cycle

    svc = services_mod._parse_template(template_path)
    if not services_mod._install_native(svc, None, cfg):
        ui.error("Docker Engine install failed.")
        return False, state

    if utils.which("docker") is None:
        ui.error("docker still not on PATH after install — check apt output above.")
        return False, state

    user = utils.current_user()
    groups_added = []
    for group in ["docker", "render", "video"]:
        if not detect.user_in_group(group, user):
            try:
                utils.run_sudo(["usermod", "-aG", group, user], capture=False)
                groups_added.append(group)
            except utils.CommandError:
                ui.warn(f"Could not add {user} to {group} group.")
    if groups_added:
        ui.warn(
            f"Added {user} to: {', '.join(groups_added)}. "
            "Log out and back in for group membership to take effect."
        )

    state = config_mod.mark_installed(tool_root, state, "docker")
    ui.info("Docker Engine installed and tracked.")
    return True, state


def install_compose_service(
    svc, tool_root: Path, cfg: dict, port: int | None, state: dict,
    *, config_rendered: dict[str, str] | None = None,
) -> tuple[bool, dict]:
    """Write the compose file and bring the stack up.

    Returns ``(success, state)`` — state may be updated if Docker was
    auto-installed as a prerequisite.
    """
    ok, state = ensure_docker(tool_root, cfg, state)
    if not ok:
        return False, state

    dc = svc.docker_compose
    body: str = dc.get("body") or ""
    if not body.strip():
        ui.error(f"Template for {svc.name} has no docker_compose.body.")
        return False, state
    filename: str = dc.get("filename", "docker-compose.yml")

    compose_dir = _resolve_compose_dir(cfg)
    target_dir = compose_dir / svc.name
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        ui.error(f"Cannot create {target_dir}: {exc}")
        return False, state

    home = str(Path.home())
    fmt_kwargs = {
        "port": port if port is not None else "",
        "compose_dir": str(compose_dir),
        "infra_root": str(compose_dir.parent),  # deprecated
        "home": home,
        "secret_hex": secrets.token_hex(32),
    }
    if config_rendered:
        for key, val in config_rendered.items():
            fmt_kwargs[f"config_{key}"] = val
    try:
        resolved = body.format(**fmt_kwargs)
    except KeyError as exc:
        ui.error(
            f"Template '{svc.name}' references undefined placeholder: {exc}"
        )
        return False, state
    compose_path = target_dir / filename

    for pre_dir in dc.get("pre_create_dirs", []):
        resolved_dir = Path(pre_dir.format(home=home))
        try:
            resolved_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            ui.error(f"Cannot create {resolved_dir}: {exc}")
            return False, state

    if compose_path.exists() and compose_path.read_text(encoding="utf-8").strip() == resolved.strip():
        ui.info(f"Compose file already exists at {compose_path} — reusing.")
    else:
        if compose_path.exists():
            backup = utils.backup_file(compose_path, tool_root)
            ui.info(f"Existing compose file backed up to {backup}")
        try:
            compose_path.write_text(resolved, encoding="utf-8")
        except OSError as exc:
            ui.error(f"Cannot write {compose_path}: {exc}")
            return False, state
        ui.info(f"Wrote {compose_path}")

    docker = _docker_cmd()

    ui.info("Pulling images…")
    try:
        utils.run_logged([*docker, "compose", "-f", str(compose_path), "pull"])
    except utils.CommandError as exc:
        ui.error(f"docker compose pull failed: {exc}")
        return False, state

    ui.info("Starting stack…")
    try:
        utils.run_logged([*docker, "compose", "-f", str(compose_path), "up", "-d"])
    except utils.CommandError as exc:
        ui.error(f"docker compose up failed: {exc}")
        return False, state

    ui.info(f"{svc.display_name} started.")
    return True, state


def _resolve_compose_dir(cfg: dict) -> Path:
    """Return the expanded compose directory from config."""
    return utils.expand_path(
        cfg.get("paths", {}).get("compose_dir", "~/ai-stack/core")
    )


def _compose_path(svc, cfg) -> Path:
    """Resolve the compose file path for *svc*."""
    compose_dir = _resolve_compose_dir(cfg)
    filename = svc.docker_compose.get("filename", "docker-compose.yml")
    return compose_dir / svc.name / filename


def _format_size(size_bytes: int) -> str:
    """Format bytes as a human-readable size string (e.g., ``1.2 GB``)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    size = float(size_bytes)
    for unit in ("KB", "MB", "GB", "TB"):
        size /= 1024
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}"
    return f"{size:.1f} TB"


def _list_project_volumes(docker: list[str], compose_path: Path) -> list[str]:
    """Return Docker volume names belonging to the compose project."""
    project = compose_path.parent.name
    try:
        result = utils.run(
            [*docker, "volume", "ls",
             "--filter", f"label=com.docker.compose.project={project}",
             "--format", "{{.Name}}"],
        )
    except utils.CommandError:
        return []
    return [v.strip() for v in result.stdout.strip().splitlines() if v.strip()]


def _get_volume_size(docker: list[str], volume: str) -> int | None:
    """Return the size of a Docker volume in bytes, or None on failure."""
    try:
        result = utils.run(
            [*docker, "run", "--rm", "-v", f"{volume}:/data:ro",
             "alpine", "du", "-sb", "/data"],
        )
    except utils.CommandError:
        return None
    parts = result.stdout.strip().split()
    try:
        return int(parts[0])
    except (IndexError, ValueError):
        return None


def _backup_volumes(
    docker: list[str],
    volumes: list[str],
    tool_root: Path,
    service_name: str,
) -> list[Path]:
    """Back up Docker volumes as compressed tarballs.

    Saves to ``<tool_root>/backups/volumes/<service_name>/``.
    Returns the list of created backup file paths (may be shorter than
    ``volumes`` if some backups fail).
    """
    backup_dir = tool_root / "backups" / "volumes" / service_name
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = utils.iso_timestamp_compact()
    created: list[Path] = []

    for vol in volumes:
        filename = f"{vol}.{stamp}.tar.gz"
        ui.info(f"Backing up volume '{vol}'…")
        try:
            utils.run_logged(
                [*docker, "run", "--rm",
                 "-v", f"{vol}:/source:ro",
                 "-v", f"{backup_dir}:/backup",
                 "alpine", "tar", "czf", f"/backup/{filename}",
                 "-C", "/source", "."],
            )
        except utils.CommandError as exc:
            ui.error(f"Volume backup failed for '{vol}': {exc}")
            continue
        backup_path = backup_dir / filename
        ui.info(f"Saved: {backup_path}")
        created.append(backup_path)
    return created


def _offer_volume_backup(
    svc,
    tool_root: Path,
    docker: list[str],
    compose_path: Path,
) -> list[str]:
    """Check for volumes, show sizes, and prompt for backup.

    Returns the list of volume names the user chose to back up (empty if
    declined, no volumes exist, or detection failed).
    """
    volumes = _list_project_volumes(docker, compose_path)
    if not volumes:
        return []

    total_bytes = 0
    vol_info: list[tuple[str, str]] = []
    unknown_count = 0
    for vol in volumes:
        size = _get_volume_size(docker, vol)
        if size is not None:
            total_bytes += size
            vol_info.append((vol, _format_size(size)))
        else:
            vol_info.append((vol, "unknown"))
            unknown_count += 1

    print()
    for name, size in vol_info:
        ui.info(f"Volume '{name}': {size}")

    if unknown_count == len(volumes):
        size_summary = "unknown total size"
    else:
        size_summary = _format_size(total_bytes)
        if unknown_count:
            size_summary += " + unknown"

    if ui.prompt_yes_no(
        f"Back up {len(volumes)} volume(s) ({size_summary}) before updating?",
        default=True,
    ):
        return volumes
    return []


def update_compose_service(svc, tool_root: Path, cfg: dict) -> bool:
    """Pull latest images and restart an existing compose service.

    Offers to back up named Docker volumes before pulling.  When the user
    accepts, containers are stopped first so the backup captures a
    consistent snapshot (important for SQLite databases, etc.).
    """
    compose_path = _compose_path(svc, cfg)
    if not compose_path.exists():
        ui.error(
            f"Compose file not found at {compose_path}. "
            "Use redeploy to regenerate it from the template."
        )
        return False
    if utils.which("docker") is None:
        ui.warn("docker is not on PATH.")
        return False

    docker = _docker_cmd()
    stopped_for_backup = False
    backup_paths: list[Path] = []

    volumes_to_backup = _offer_volume_backup(svc, tool_root, docker, compose_path)
    if volumes_to_backup:
        ui.info(f"Stopping {svc.display_name} for consistent backup…")
        try:
            utils.run_logged(
                [*docker, "compose", "-f", str(compose_path), "stop"],
            )
            stopped_for_backup = True
        except utils.CommandError as exc:
            ui.warn(f"Could not stop containers: {exc}")

        backup_paths = _backup_volumes(
            docker, volumes_to_backup, tool_root, svc.name,
        )
        if len(backup_paths) < len(volumes_to_backup):
            if not ui.prompt_yes_no(
                "Some backups failed. Continue with update?", default=False,
            ):
                if stopped_for_backup:
                    ui.info("Restarting service…")
                    try:
                        utils.run_logged(
                            [*docker, "compose", "-f", str(compose_path), "up", "-d"],
                        )
                    except utils.CommandError:
                        pass
                return False

    ui.info("Pulling images…")
    try:
        utils.run_logged([*docker, "compose", "-f", str(compose_path), "pull"])
    except utils.CommandError as exc:
        ui.error(f"docker compose pull failed: {exc}")
        if stopped_for_backup:
            ui.info("Restarting with current images…")
            try:
                utils.run_logged(
                    [*docker, "compose", "-f", str(compose_path), "up", "-d"],
                )
            except utils.CommandError:
                pass
        return False

    ui.info("Restarting stack…")
    try:
        utils.run_logged([*docker, "compose", "-f", str(compose_path), "up", "-d"])
    except utils.CommandError as exc:
        ui.error(f"docker compose up failed: {exc}")
        return False

    ui.info(f"{svc.display_name} updated.")

    if backup_paths:
        backup_size = sum(p.stat().st_size for p in backup_paths if p.exists())
        if ui.prompt_yes_no(
            f"Update succeeded. Remove backup ({_format_size(backup_size)}) "
            f"to reclaim space?",
            default=False,
        ):
            for p in backup_paths:
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
            ui.info("Backup removed.")
        else:
            ui.info(f"Backup kept at: {backup_paths[0].parent}")

    return True


def uninstall_compose_service(
    svc, tool_root: Path, cfg: dict, *, remove_data: bool = False,
) -> bool:
    """Stop and remove a compose service. Returns True on success."""
    compose_path = _compose_path(svc, cfg)
    if not compose_path.exists():
        ui.info(f"Compose file not found at {compose_path} — already removed.")
        return True
    if utils.which("docker") is None:
        ui.warn("docker is not on PATH — cannot tear down containers.")
        return False

    docker = _docker_cmd()
    cmd = [*docker, "compose", "-f", str(compose_path), "down"]
    if remove_data:
        cmd.append("-v")
    ui.info(f"Running: {' '.join(cmd)}")
    try:
        utils.run_logged(cmd)
    except utils.CommandError as exc:
        ui.error(f"docker compose down failed: {exc}")
        return False

    ui.info(f"{svc.display_name} stopped.")
    return True
