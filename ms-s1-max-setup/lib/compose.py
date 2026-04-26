"""Docker Compose installer helpers.

Each compose-based service gets its own directory under ``<infra_root>/core/`` —
no multi-service compose files. The template provides the YAML body; the
tool writes it, substitutes ``{port}`` and ``{infra_root}``, then runs
``docker compose pull`` and ``docker compose up -d``.
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path

from . import ui, utils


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
    try:
        utils.run_sudo(["usermod", "-aG", "docker", user], capture=False)
    except utils.CommandError:
        ui.warn(f"Could not add {user} to docker group — you may need sudo for docker commands.")

    state = config_mod.mark_installed(tool_root, state, "docker")
    ui.info("Docker Engine installed and tracked.")
    return True, state


def install_compose_service(
    svc, tool_root: Path, cfg: dict, port: int | None, state: dict,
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

    infra_root = utils.expand_path(cfg["host"]["infra_root"])
    target_dir = infra_root / "core" / svc.name
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        ui.error(f"Cannot create {target_dir}: {exc}")
        return False, state

    resolved = body.format(
        port=port if port is not None else "",
        infra_root=str(infra_root),
        home=str(Path.home()),
    )
    compose_path = target_dir / filename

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


def _compose_path(svc, cfg) -> Path:
    """Resolve the compose file path for *svc*."""
    infra_root = utils.expand_path(cfg["host"]["infra_root"])
    filename = svc.docker_compose.get("filename", "docker-compose.yml")
    return infra_root / "core" / svc.name / filename


def update_compose_service(svc, tool_root: Path, cfg: dict) -> bool:
    """Pull latest images and restart an existing compose service."""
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

    ui.info("Pulling images…")
    try:
        utils.run_logged([*docker, "compose", "-f", str(compose_path), "pull"])
    except utils.CommandError as exc:
        ui.error(f"docker compose pull failed: {exc}")
        return False

    ui.info("Restarting stack…")
    try:
        utils.run_logged([*docker, "compose", "-f", str(compose_path), "up", "-d"])
    except utils.CommandError as exc:
        ui.error(f"docker compose up failed: {exc}")
        return False

    ui.info(f"{svc.display_name} updated.")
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
