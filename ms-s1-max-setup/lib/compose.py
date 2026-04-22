"""Docker Compose installer helpers.

Each compose-based service gets its own directory under ``<infra_root>/core/`` —
no multi-service compose files. The template provides the YAML body; the
tool writes it, substitutes ``{port}`` and ``{infra_root}``, then runs
``docker compose pull`` and ``docker compose up -d``.
"""

from __future__ import annotations

from pathlib import Path

from . import ui, utils


def install_compose_service(
    svc, tool_root: Path, cfg: dict, port: int | None
) -> bool:
    """Write the compose file and bring the stack up. Returns True on success."""
    dc = svc.docker_compose
    body: str = dc.get("body") or ""
    if not body.strip():
        ui.error(f"Template for {svc.name} has no docker_compose.body.")
        return False
    filename: str = dc.get("filename", "docker-compose.yml")

    infra_root = utils.expand_path(cfg["host"]["infra_root"])
    target_dir = infra_root / "core" / svc.name
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        ui.error(f"Cannot create {target_dir}: {exc}")
        return False

    resolved = body.format(
        port=port if port is not None else "",
        infra_root=str(infra_root),
        home=str(Path.home()),
    )
    compose_path = target_dir / filename

    # Back up any pre-existing compose file before overwriting.
    if compose_path.exists():
        backup = utils.backup_file(compose_path, tool_root)
        ui.info(f"Existing compose file backed up to {backup}")

    try:
        compose_path.write_text(resolved, encoding="utf-8")
    except OSError as exc:
        ui.error(f"Cannot write {compose_path}: {exc}")
        return False

    ui.info(f"Wrote {compose_path}")

    if utils.which("docker") is None:
        ui.warn(
            "docker is not on PATH — install Docker Engine first (Services menu). "
            "Compose file written but stack was not started."
        )
        return False

    ui.info("Pulling images…")
    try:
        utils.run(
            ["docker", "compose", "-f", str(compose_path), "pull"],
            capture=False,
        )
    except utils.CommandError as exc:
        ui.error(f"docker compose pull failed: {exc}")
        return False

    ui.info("Starting stack…")
    try:
        utils.run(
            ["docker", "compose", "-f", str(compose_path), "up", "-d"],
            capture=False,
        )
    except utils.CommandError as exc:
        ui.error(f"docker compose up failed: {exc}")
        return False

    ui.info(f"{svc.display_name} started.")
    return True
