"""Service template loader and installer dispatch.

Service definitions live in ``templates/`` — one TOML file per service.
Adding a service is adding a template file; the tool's core logic does not
change.

Template schema (per file):

    name = "portainer"              # unique; used as key in state.toml
    display_name = "Portainer"
    category = "Infrastructure"     # one of the Services menu groups
    description = "Web UI for managing containers"
    install_method = "docker-compose"   # "docker-compose" | "native" | "distrobox"
    default_port = 9443                  # optional
    detect_container = "portainer"       # optional substring for docker ps
    detect_systemd_unit = "cockpit.socket"  # optional
    detect_distrobox = "comfyui"         # optional
    detect_cmd = "distrobox"             # optional binary on PATH
    post_install_notes = ""              # optional multi-line

    # Variant grouping (optional) — templates sharing the same variant_of
    # key appear as a single menu entry with a sub-choice prompt:
    variant_of = "textgen"        # group key; all variants must match
    variant_label = "Full (ROCm)"  # label shown in the variant sub-menu
    variant_description = "..."    # description shown in the variant sub-menu

    # Template-level variables — merged into the substitution context so
    # templates can define constants (like a version) in one place:
    [vars]
    my_version = "1.2.3"

    # For docker-compose:
    [docker_compose]
    filename = "docker-compose.yml"
    body = '''
    services:
      portainer:
        ...
    '''

    # For native:
    #   Each [[native.steps]] entry is either { cmd = [...] } or
    #   { write_file = "...", content = "...", sudo = true/false }.
    #   Optional modifiers on any step:
    #     skip_if = ["cmd", ...]   — run cmd; if exit 0, skip this step
    #     optional = "Prompt?"     — ask the user; skip on decline
    #     append = true            — append to file instead of overwrite
    #   Placeholders: {port}, {home}, {architecture}, {ubuntu_codename},
    #   {infra_root}, plus any keys from [vars].
    #
    #   [[native.update_steps]] — same schema as [[native.steps]].
    #   If present, used instead of the default apt-get upgrade path.
    #
    #   [[native.uninstall_steps]] — same schema as [[native.steps]].
    #   If present, used instead of the default apt-get remove path.

    # For distrobox:
    [distrobox]
    container_name = "comfyui"
    image = "ghcr.io/kyuz0/amd-strix-halo-toolboxes:comfyui"
    create_args = ["--home", "$HOME/ai-stack/data/comfyui"]
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import compose, detect, ui, utils


SUPPORTED_METHODS = {"docker-compose", "native", "distrobox"}

_CONFIG_OPTION_TYPES = {"text", "bool", "choice", "port"}


@dataclass
class ConfigOption:
    key: str
    label: str
    type: str
    default: str | int | bool
    choices: list[str] | None = None
    true_value: str = "True"
    false_value: str = "False"


@dataclass
class _ConfigItem:
    index: int
    label: str
    key: str
    type: str
    value: str | int | bool
    option: ConfigOption | None


@dataclass
class ServiceTemplate:
    name: str
    display_name: str
    category: str
    description: str
    install_method: str
    default_port: int | None = None
    required_ports: list[int] = field(default_factory=list)
    detect_container: str | None = None
    detect_systemd_unit: str | None = None
    detect_distrobox: str | None = None
    detect_cmd: str | None = None
    post_install_notes: str = ""
    docker_compose: dict = field(default_factory=dict)
    native: dict = field(default_factory=dict)
    distrobox: dict = field(default_factory=dict)
    vars: dict = field(default_factory=dict)
    backends: list[dict] = field(default_factory=list)
    config_options: list[ConfigOption] = field(default_factory=list)
    source_path: Path | None = None
    menu_index: int | None = None
    variant_of: str | None = None
    variant_label: str | None = None
    variant_description: str | None = None


# -- Loading ------------------------------------------------------------------


def load_all(templates_dir: Path) -> list[ServiceTemplate]:
    """Load every ``*.toml`` template under ``templates_dir`` recursively.

    Returns a list sorted by (category, display_name) so menu order is stable.
    """
    templates_dir = Path(templates_dir)
    if not templates_dir.exists():
        return []
    loaded: list[ServiceTemplate] = []
    for path in sorted(templates_dir.rglob("*.toml")):
        try:
            loaded.append(_parse_template(path))
        except (tomllib.TOMLDecodeError, KeyError, ValueError) as exc:
            ui.error(f"Skipping bad template {path}: {exc}")
    loaded.sort(key=lambda s: (s.category, s.display_name))
    return loaded


def _parse_config_option(raw: dict, template_path: Path) -> ConfigOption:
    for field_name in ("key", "label", "type", "default"):
        if field_name not in raw:
            raise KeyError(
                f"config_option missing '{field_name}' in {template_path.name}"
            )
    opt_type = raw["type"]
    if opt_type not in _CONFIG_OPTION_TYPES:
        raise ValueError(
            f"config_option type must be one of {sorted(_CONFIG_OPTION_TYPES)}, "
            f"got '{opt_type}' in {template_path.name}"
        )
    if opt_type == "choice" and not raw.get("choices"):
        raise ValueError(
            f"config_option '{raw['key']}' type=choice requires 'choices' list "
            f"in {template_path.name}"
        )
    return ConfigOption(
        key=raw["key"],
        label=raw["label"],
        type=raw["type"],
        default=raw["default"],
        choices=raw.get("choices"),
        true_value=raw.get("true_value", "True"),
        false_value=raw.get("false_value", "False"),
    )


def _parse_template(path: Path) -> ServiceTemplate:
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    method = data.get("install_method")
    if method not in SUPPORTED_METHODS:
        raise ValueError(
            f"install_method must be one of {sorted(SUPPORTED_METHODS)}, got {method!r}"
        )
    required = ["name", "display_name", "category", "description", "install_method"]
    for key in required:
        if key not in data:
            raise KeyError(f"Missing required key: {key}")
    config_options = [
        _parse_config_option(opt, path)
        for opt in data.get("config_options", [])
    ]
    return ServiceTemplate(
        name=data["name"],
        display_name=data["display_name"],
        category=data["category"],
        description=data["description"],
        install_method=data["install_method"],
        default_port=data.get("default_port"),
        required_ports=data.get("required_ports", []),
        detect_container=data.get("detect_container"),
        detect_systemd_unit=data.get("detect_systemd_unit"),
        detect_distrobox=data.get("detect_distrobox"),
        detect_cmd=data.get("detect_cmd"),
        post_install_notes=data.get("post_install_notes", ""),
        docker_compose=data.get("docker_compose", {}),
        native=data.get("native", {}),
        distrobox=data.get("distrobox", {}),
        vars=data.get("vars", {}),
        backends=data.get("backends", []),
        config_options=config_options,
        source_path=path,
        variant_of=data.get("variant_of"),
        variant_label=data.get("variant_label"),
        variant_description=data.get("variant_description"),
    )


# -- Menu integration ---------------------------------------------------------


def render_menu_entries(
    templates: list[ServiceTemplate], state: dict
) -> list[tuple]:
    """Build the tuple list expected by ``ui.render_menu(grouped=True)``.

    Entries are grouped by category using empty-key header rows.
    Each service gets a sequential numeric key starting at 1.

    Templates that share a ``variant_of`` key are collapsed into a single
    menu entry.  All templates in the group receive the same ``menu_index``
    so that ``select_service`` can find the full group later.
    """
    entries: list[tuple] = []
    last_cat = None
    index = 1
    seen_variants: set[str] = set()
    variant_indices: dict[str, int] = {}

    for svc in templates:
        if svc.variant_of:
            if svc.variant_of in seen_variants:
                svc.menu_index = variant_indices[svc.variant_of]
                continue
            seen_variants.add(svc.variant_of)

        if svc.category != last_cat:
            entries.append(("", svc.category, "", None))
            last_cat = svc.category

        if svc.variant_of:
            group = [t for t in templates if t.variant_of == svc.variant_of]
            done = any(detect_status(t, state).is_installed for t in group)
        else:
            done = detect_status(svc, state).is_installed

        entries.append((str(index), svc.display_name, svc.description, done))
        svc.menu_index = index
        if svc.variant_of:
            variant_indices[svc.variant_of] = index
        index += 1
    return entries


def by_index(templates: list[ServiceTemplate], key: str) -> ServiceTemplate | None:
    """Return the *first* template matching the numeric menu key, or None."""
    try:
        idx = int(key)
    except ValueError:
        return None
    for svc in templates:
        if svc.menu_index == idx:
            return svc
    return None


def select_service(
    templates: list[ServiceTemplate], key: str, state: dict
) -> ServiceTemplate | None:
    """Return the template for ``key``, prompting for variant if needed.

    When the key maps to a variant group (multiple templates sharing the
    same ``variant_of``), a sub-menu is shown so the user can choose which
    variant to install or manage.
    """
    try:
        idx = int(key)
    except ValueError:
        return None
    matches = [svc for svc in templates if svc.menu_index == idx]
    if not matches:
        return None
    if len(matches) == 1:
        return matches[0]

    items: list[tuple] = []
    for i, svc in enumerate(matches, 1):
        status = detect_status(svc, state)
        label = svc.variant_label or svc.display_name
        desc = svc.variant_description or svc.description
        items.append((str(i), label, desc, status.is_installed))
    items.append(("b", "Back", "", None))

    choice = ui.render_menu(
        f"{matches[0].display_name} — Choose variant", items,
    )
    if choice in ("b", None):
        return None
    try:
        ci = int(choice)
    except ValueError:
        return None
    if 1 <= ci <= len(matches):
        return matches[ci - 1]
    return None


# -- Detection ---------------------------------------------------------------


@dataclass
class DetectedStatus:
    is_installed: bool
    tracked: bool
    badge: str
    detail: str


def detect_status(svc: ServiceTemplate, state: dict) -> DetectedStatus:
    """Decide whether ``svc`` is installed — combining state.toml and live probes.

    Detection supplements state.toml: if live probes say the service is there,
    treat it as installed even if state.toml doesn't record it (per spec §7).
    """
    tracked = state.get("installed", {}).get(svc.name)
    live_running = False
    live_detail = ""

    if svc.detect_container and detect.docker_container_running(svc.detect_container):
        live_running = True
        live_detail = "running (docker)"
    elif svc.detect_systemd_unit and detect.systemd_unit_active(svc.detect_systemd_unit):
        live_running = True
        live_detail = f"active ({svc.detect_systemd_unit})"
    elif svc.detect_distrobox and detect.distrobox_container_exists(svc.detect_distrobox):
        live_running = True
        live_detail = "present (distrobox)"
    elif svc.detect_cmd and utils.which(svc.detect_cmd) is not None:
        live_running = True
        live_detail = f"found on PATH ({svc.detect_cmd})"

    is_installed = bool(tracked) or live_running
    if is_installed:
        badge = ui.badge_done()
        if tracked and live_running:
            detail = f"installed {tracked}; {live_detail}"
        elif tracked:
            detail = f"installed {tracked}"
        else:
            detail = live_detail + " (untracked — installed outside this tool)"
    else:
        badge = ui.badge_todo()
        detail = "not installed"
    return DetectedStatus(
        is_installed=is_installed, tracked=bool(tracked), badge=badge, detail=detail,
    )


# -- Installation dispatch ---------------------------------------------------


def install_service(
    svc: ServiceTemplate,
    tool_root: Path,
    cfg: dict,
    state: dict,
    *,
    templates: list[ServiceTemplate] | None = None,
) -> tuple[bool, dict]:
    """Present the confirmation screen and dispatch to the right installer.

    Returns ``(success, state)`` — state may be updated if prereqs were
    auto-installed (e.g. distrobox for a distrobox-backed service).

    Three paths based on current status:

      A. Not installed → normal install flow.
      B. Tracked (in state.toml) → action menu (update / redeploy / uninstall).
      C. Untracked (detected but not in state.toml) → adopt prompt.
    """
    from . import config as config_mod

    status = detect_status(svc, state)
    ui.section(svc.display_name)
    print(f"  {svc.description}")
    print(f"  Install method: {svc.install_method}")
    if svc.default_port:
        print(f"  Default port:   {svc.default_port}")
    if svc.source_path:
        print(f"  Template:       {svc.source_path.name}")
    print()

    if status.is_installed:
        ui.info(f"{svc.display_name}: {status.detail}")
        print()

        # Path C — Untracked: offer to adopt
        if not status.tracked:
            ui.info(
                "This service was detected but is not managed by this tool."
            )
            if ui.prompt_yes_no(
                "Track it? This enables update, redeploy, and uninstall.",
                default=False,
            ):
                state = config_mod.mark_installed(tool_root, state, svc.name)
                ui.info(f"{svc.display_name} is now tracked.")
            ui.pause()
            return False, state

        # Path B — Tracked: action menu
        action = ui.render_menu(
            f"{svc.display_name} — Actions",
            [
                ("1", "Update", "Pull latest images or packages", None),
                ("2", "Redeploy", "Remove and reinstall from template", None),
                ("3", "Uninstall", "Remove the service", None),
                ("b", "Back", "", None),
            ],
            subheader=status.detail,
        )

        if action in ("b", None):
            return False, state

        if action == "1":
            ok = update_service(svc, tool_root, cfg, state)
            if ok:
                ui.info(f"{svc.display_name} updated successfully.")
            ui.pause()
            return False, state

        if action == "3":
            if not ui.prompt_yes_no(
                f"Uninstall {svc.display_name}?", default=False,
            ):
                return False, state
            ok, state = uninstall_service(
                svc, tool_root, cfg, state, templates=templates,
            )
            ui.pause()
            return False, state

        if action == "2":
            if not ui.prompt_yes_no(
                "This will remove and reinstall. "
                "Data volumes are preserved. Continue?",
                default=False,
            ):
                return False, state
            ok, state = uninstall_service(
                svc, tool_root, cfg, state, templates=templates,
                preserve_volumes=True,
            )
            if not ok:
                ui.error("Teardown failed — aborting redeploy.")
                ui.pause()
                return False, state
            is_redeploy = True
            # Fall through to the install flow below.

    # Path A — Normal install (also reached after successful redeploy teardown)
    is_redeploy = locals().get("is_redeploy", False)

    screen_result = _run_config_screen(svc, cfg, tool_root, is_redeploy=is_redeploy)
    if screen_result is not None:
        port = screen_result["port"]
        config_values = screen_result["config_values"]
        config_rendered = screen_result["config_rendered"]
        items = _build_config_items(svc, cfg)
        for item in items:
            if item.key == "port" and port is not None:
                item.value = port
            elif item.key in config_values:
                item.value = config_values[item.key]
        _check_port_collisions(items, svc, cfg, tool_root, is_redeploy=is_redeploy)
        port = next((it.value for it in items if it.key == "port"), port)
    else:
        port = None
        config_values = {}
        config_rendered = {}

    if svc.required_ports and not is_redeploy:
        blocked = []
        for rp in svc.required_ports:
            if detect.port_in_use(rp):
                holder = detect.what_uses_port(rp) or "unknown"
                blocked.append((rp, holder))
        if blocked:
            ui.error("Required ports are not available:")
            for rp, holder in blocked:
                print(f"  Port {rp}: held by {holder}")
            ui.info("Free these ports before installing.")
            ui.pause()
            return False, state

    if not ui.prompt_yes_no(
        f"Install {svc.display_name}?", default=False
    ):
        return False, state

    if svc.install_method == "docker-compose":
        ok, state = compose.install_compose_service(
            svc, tool_root, cfg, port, state,
            config_rendered=config_rendered,
        )
    elif svc.install_method == "native":
        ok = _install_native(svc, port, cfg, config_rendered=config_rendered)
    elif svc.install_method == "distrobox":
        ok, state = _install_distrobox(svc, tool_root, cfg, state)
    else:
        ui.error(f"Unknown install method: {svc.install_method}")
        return False, state

    if ok and config_values:
        config_mod.save_service_config(tool_root, cfg, svc.name, config_values)

    if ok and svc.post_install_notes:
        print()
        ui.section("Post-install notes")
        try:
            rendered = svc.post_install_notes.format(
                **_template_ctx(
                    cfg, port, svc.vars, state=state,
                    backends=svc.backends, config_values=config_rendered,
                )
            )
        except (KeyError, IndexError) as exc:
            ui.warn(f"Unknown placeholder in {svc.name} post_install_notes: {exc}")
            rendered = svc.post_install_notes
        print(rendered.rstrip())
        print()
    if not ok:
        ui.error(f"{svc.display_name} installation failed — see output above.")
    ui.pause()
    return ok, state


# -- Update / uninstall dispatch ---------------------------------------------


def update_service(
    svc: ServiceTemplate,
    tool_root: Path,
    cfg: dict,
    state: dict,
    *,
    skip_apt_update: bool = False,
) -> bool:
    """Update an installed service in place. Returns True on success."""
    ui.section(f"Updating {svc.display_name}")
    if svc.install_method == "docker-compose":
        return compose.update_compose_service(svc, tool_root, cfg)
    if svc.install_method == "native":
        return _update_native(svc, cfg, skip_apt_update=skip_apt_update)
    if svc.install_method == "distrobox":
        return _update_distrobox(svc)
    ui.error(f"Unknown install method: {svc.install_method}")
    return False


def uninstall_service(
    svc: ServiceTemplate,
    tool_root: Path,
    cfg: dict,
    state: dict,
    *,
    templates: list[ServiceTemplate] | None = None,
    preserve_volumes: bool = False,
) -> tuple[bool, dict]:
    """Remove a tracked service. Returns ``(success, updated_state)``."""
    from . import config as config_mod

    ui.section(f"Uninstalling {svc.display_name}")

    if svc.name == "docker" and templates:
        dependents = _compose_dependents(state, templates)
        if dependents:
            names = ", ".join(dependents)
            ui.warn(
                f"Docker Engine is required by {len(dependents)} "
                f"compose-based service(s): {names}"
            )
            if not ui.prompt_yes_no("Uninstall Docker anyway?", default=False):
                return False, state

    if svc.install_method == "docker-compose":
        if preserve_volumes:
            remove_data = False
        else:
            remove_data = ui.prompt_yes_no(
                "Also remove data volumes?", default=False,
            )
        ok = compose.uninstall_compose_service(
            svc, tool_root, cfg, remove_data=remove_data,
        )
    elif svc.install_method == "native":
        ok = _uninstall_native(svc, cfg)
    elif svc.install_method == "distrobox":
        ok = _uninstall_distrobox(svc)
    else:
        ui.error(f"Unknown install method: {svc.install_method}")
        return False, state

    if ok:
        state = config_mod.unmark_installed(tool_root, state, svc.name)
        ui.info(f"{svc.display_name} uninstalled and untracked.")
    else:
        ui.error(f"{svc.display_name} uninstall failed — see output above.")
    return ok, state


def _compose_dependents(
    state: dict, templates: list[ServiceTemplate],
) -> list[str]:
    """Return display names of tracked compose services (Docker dependents)."""
    installed = state.get("installed", {})
    return [
        svc.display_name
        for svc in templates
        if svc.install_method == "docker-compose" and svc.name in installed
    ]


def _update_native(
    svc: ServiceTemplate, cfg: dict, *, skip_apt_update: bool = False,
) -> bool:
    update_steps = svc.native.get("update_steps", [])
    if update_steps:
        ctx = _template_ctx(cfg, port=None, template_vars=svc.vars)
        return _run_native_steps(svc.name, update_steps, ctx, phase="update")

    packages = svc.native.get("uninstall", {}).get("packages", [])
    if not packages:
        ui.warn(
            f"No package list available for {svc.display_name}. "
            "Run 'sudo apt-get upgrade' manually."
        )
        return False
    if not skip_apt_update:
        ui.info("Running apt-get update…")
        try:
            utils.run_logged(["sudo", "apt-get", "update"])
        except utils.CommandError as exc:
            ui.error(f"apt-get update failed: {exc}")
            return False
    ui.info(f"Upgrading: {' '.join(packages)}")
    try:
        utils.run_logged(
            ["sudo", "apt-get", "install", "--only-upgrade", "-y", *packages],
        )
    except utils.CommandError as exc:
        ui.error(f"Upgrade failed: {exc}")
        return False
    return True


def _update_distrobox(svc: ServiceTemplate) -> bool:
    name = svc.distrobox.get("container_name")
    if not name:
        ui.error(f"Template for {svc.name} is missing distrobox.container_name.")
        return False
    ui.info(f"Upgrading distrobox container '{name}'…")
    try:
        utils.run_logged(["distrobox", "upgrade", name])
    except utils.CommandError as exc:
        ui.error(f"distrobox upgrade failed: {exc}")
        return False
    return True


def _uninstall_native(svc: ServiceTemplate, cfg: dict | None = None) -> bool:
    uninstall_steps = svc.native.get("uninstall_steps", [])
    if uninstall_steps:
        if cfg is None:
            ui.error("Bug: _uninstall_native needs cfg for custom uninstall steps.")
            return False
        ctx = _template_ctx(cfg, port=None, template_vars=svc.vars)
        return _run_native_steps(svc.name, uninstall_steps, ctx, phase="uninstall")

    uninstall_cfg = svc.native.get("uninstall", {})
    packages = uninstall_cfg.get("packages", [])
    if not packages:
        ui.warn(
            f"Automated removal not available for {svc.display_name}."
        )
        if svc.source_path:
            ui.info(f"Check the template at {svc.source_path} for guidance.")
        return False
    warn_msg = uninstall_cfg.get("warn")
    if warn_msg:
        ui.warn(str(warn_msg))
        if not ui.prompt_yes_no("Continue?", default=False):
            return False

    unit = svc.detect_systemd_unit
    if unit:
        try:
            utils.run_sudo(
                ["systemctl", "disable", "--now", unit], capture=False, check=False,
            )
        except utils.CommandError:
            pass

    ui.info(f"Removing: {' '.join(packages)}")
    try:
        utils.run_logged(["sudo", "apt-get", "remove", "-y", *packages])
    except utils.CommandError as exc:
        ui.error(f"apt-get remove failed: {exc}")
        return False

    ui.info("Cleaning up unused dependencies…")
    try:
        utils.run_logged(["sudo", "apt-get", "autoremove", "-y"])
    except utils.CommandError:
        ui.warn("apt-get autoremove failed — some leftover packages may remain.")

    return True


def _uninstall_distrobox(svc: ServiceTemplate) -> bool:
    name = svc.distrobox.get("container_name")
    if not name:
        ui.error(f"Template for {svc.name} is missing distrobox.container_name.")
        return False
    ui.info(f"Stopping distrobox container '{name}'…")
    try:
        utils.run_logged(["distrobox", "stop", name, "--yes"])
    except utils.CommandError:
        pass  # may already be stopped
    ui.info(f"Removing distrobox container '{name}'…")
    try:
        utils.run_logged(["distrobox", "rm", name, "--force"])
    except utils.CommandError as exc:
        ui.error(f"distrobox rm failed: {exc}")
        return False
    return True


def _resolve_port(
    svc: ServiceTemplate,
    cfg: dict,
    tool_root: Path,
    *,
    skip_collision_check: bool = False,
) -> int | None:
    """Determine which port to use for ``svc``, prompting on collision.

    Order: config.toml override > template default. Prompts when collision.
    When ``skip_collision_check`` is True (redeploy), the port-in-use check
    is skipped — the service we just tore down may still hold the socket.
    """
    from . import config as config_mod  # local import — avoid cycle at module load

    if svc.default_port is None:
        return None
    override = cfg.get("ports", {}).get(svc.name)
    port = override or svc.default_port

    if not skip_collision_check and detect.port_in_use(port):
        holder = detect.what_uses_port(port)
        holder_note = f" (held by: {holder})" if holder else ""
        ui.warn(f"Port {port} is already in use{holder_note}.")
        while True:
            new_port = ui.prompt_port(
                f"Choose an alternative port for {svc.display_name}",
                default=port,
            )
            if new_port == port or not detect.port_in_use(new_port):
                port = new_port
                break
            ui.warn(f"Port {new_port} is also in use.")
        config_mod.set_port_override(tool_root, cfg, svc.name, port)
    return port


# -- Interactive config screen -----------------------------------------------


def _build_config_items(svc: ServiceTemplate, cfg: dict) -> list[_ConfigItem]:
    """Build the ordered list of config items with resolved current values.

    Port is synthesized as item #1 from ``default_port`` (not declared in
    ``[[config_options]]``). Config options follow in declaration order.
    Saved values from config.toml override template defaults.
    """
    from . import config as config_mod

    saved = config_mod.load_service_config(cfg, svc.name)
    items: list[_ConfigItem] = []
    idx = 1

    if svc.default_port is not None:
        port_saved = cfg.get("ports", {}).get(svc.name)
        items.append(_ConfigItem(
            index=idx, label="Port", key="port", type="port",
            value=port_saved or svc.default_port, option=None,
        ))
        idx += 1

    for opt in svc.config_options:
        default = opt.default
        if default == "__auto__" and opt.type == "text":
            import socket
            default = socket.gethostname()
        value = saved.get(opt.key, default)
        if opt.type == "bool" and isinstance(value, str):
            value = value.lower() in ("true", "yes", "1")
        items.append(_ConfigItem(
            index=idx, label=opt.label, key=opt.key, type=opt.type,
            value=value, option=opt,
        ))
        idx += 1

    return items


def _display_config_screen(display_name: str, items: list[_ConfigItem]) -> None:
    """Print the config screen with numbered options and dot-leader alignment."""
    print()
    ui.section(f"Configuration for {display_name}")
    for item in items:
        if item.type == "bool":
            display_val = "Yes" if item.value else "No"
        else:
            display_val = str(item.value)
        label = f"{item.index}. {item.label} "
        dots = "." * max(1, 40 - len(label))
        print(f"  {label}{dots} {display_val}")
    print()


def _parse_selector(raw: str, count: int) -> list[int] | None:
    """Parse selector input. Returns sorted unique 0-based indices, or None on error."""
    if not raw:
        return None
    for ch in raw:
        if not ch.isdigit():
            ui.warn(f"Invalid input '{raw}' — enter 'a', 'd', or option numbers.")
            return None
    indices = sorted(set(int(ch) for ch in raw))
    invalid = [str(i) for i in indices if i < 1 or i > count]
    if invalid:
        ui.warn(f"No option {', '.join(invalid)} — valid range is 1–{count}.")
        return None
    return [i - 1 for i in indices]


def _prompt_for_item(item: _ConfigItem) -> str | int | bool:
    """Prompt the user for a new value, dispatching by type."""
    if item.type == "port":
        return ui.prompt_port(f"  {item.label}", default=item.value)
    if item.type == "bool":
        return ui.prompt_yes_no(f"  {item.label}?", default=item.value)
    if item.type == "choice" and item.option:
        return ui.prompt_choice(
            f"  {item.label}", choices=item.option.choices, default=str(item.value),
        )
    return ui.prompt_text(f"  {item.label}", default=str(item.value))


def _finalize_config(
    items: list[_ConfigItem], svc: ServiceTemplate,
) -> dict:
    """Convert config items into the return dict for the install flow."""
    port = None
    config_values: dict[str, str | int | bool] = {}
    config_rendered: dict[str, str] = {}

    for item in items:
        if item.key == "port":
            port = item.value
            continue
        config_values[item.key] = item.value
        if item.type == "bool" and item.option:
            config_rendered[item.key] = (
                item.option.true_value if item.value else item.option.false_value
            )
        else:
            config_rendered[item.key] = str(item.value)

    return {
        "port": port,
        "config_values": config_values,
        "config_rendered": config_rendered,
    }


def _check_port_collisions(
    items: list[_ConfigItem],
    svc: ServiceTemplate,
    cfg: dict,
    tool_root: Path,
    *,
    is_redeploy: bool = False,
) -> list[_ConfigItem]:
    """Check all port-type items for collisions. Prompts for alternatives."""
    if is_redeploy:
        return items

    from . import config as config_mod

    for item in items:
        if item.type != "port":
            continue
        port = item.value
        if not detect.port_in_use(port):
            continue
        holder = detect.what_uses_port(port)
        holder_note = f" (held by: {holder})" if holder else ""
        ui.warn(f"Port {port} is already in use{holder_note}.")
        while True:
            new_port = ui.prompt_port(
                f"Choose an alternative for {item.label}",
                default=port,
            )
            if new_port == port or not detect.port_in_use(new_port):
                item.value = new_port
                break
            ui.warn(f"Port {new_port} is also in use.")
        if item.key == "port":
            config_mod.set_port_override(tool_root, cfg, svc.name, item.value)

    return items


def _run_config_screen(
    svc: ServiceTemplate,
    cfg: dict,
    tool_root: Path,
    *,
    is_redeploy: bool = False,
) -> dict | None:
    """Show the config screen, prompt for changes, return resolved values.

    Returns None if the template has no port and no config options.
    """
    items = _build_config_items(svc, cfg)
    if not items:
        return None

    while True:
        _display_config_screen(svc.display_name, items)
        hint = '  [Enter] confirm / [a]ll / [d]efaults / numbers to change (e.g. "135"): '
        raw = input(hint).strip().lower()

        if raw in ("", "d"):
            break

        if raw == "a":
            selected = list(range(len(items)))
        else:
            selected = _parse_selector(raw, len(items))
            if selected is None:
                continue

        for idx in selected:
            items[idx].value = _prompt_for_item(items[idx])

    return _finalize_config(items, svc)


# -- Native installer --------------------------------------------------------
#
# Native-install templates use an array-of-tables schema — see
# `templates/native/docker.toml` for an example. Each [[native.steps]] entry
# is either:
#
#   { cmd = ["sudo", "apt-get", "install", "-y", "foo"] }
#
# (a plain argv command run via subprocess, no shell) or:
#
#   { write_file = "/etc/apt/sources.list.d/foo.list",
#     content = "deb ...\n",
#     sudo = true,
#     append = true }          # optional: append instead of overwrite
#
# Optional modifiers (on any step type):
#
#   skip_if = ["grep", "-q", "pattern", "/etc/file"]
#       Run this command first; if it exits 0, skip the step silently.
#
#   optional = "Set memlock limits?"
#       Prompt the user; skip the step if they decline.
#       Checked after skip_if — if already done, the user isn't asked.
#
# Substitution context includes {port}, {home}, {architecture},
# {ubuntu_codename}, {infra_root}, plus any keys from the template's [vars].


_NATIVE_STEP_KEYS = {"cmd", "write_file", "content", "sudo", "optional", "skip_if", "append", "requires_var"}


def _render_backends(backends: list[dict], state: dict, cfg: dict) -> str:
    if not backends:
        return ""
    installed = state.get("installed", {})
    port_overrides = cfg.get("ports", {})
    lines = ["Connecting to LLM backends (Admin Settings -> Connections):"]
    for b in backends:
        svc = b.get("service", "")
        label = b.get("label", svc)
        url = b.get("url", "")
        if "{port}" in url:
            port = port_overrides.get(svc, b.get("default_port"))
            if port is not None:
                url = url.format(port=port)
        if svc == "_external":
            marker = f"({b.get('note', 'external')})"
        else:
            alt = b.get("alt_service")
            is_installed = svc in installed or (alt and alt in installed)
            marker = "[installed]" if is_installed else "[not installed]"
        lines.append(f"  {label + ':':<20s} {url}  {marker}")
    return "\n".join(lines)


def _template_ctx(
    cfg: dict, port: int | None, template_vars: dict | None = None,
    *, state: dict | None = None, backends: list[dict] | None = None,
    config_values: dict[str, str] | None = None,
) -> dict:
    """Shared placeholder context for template substitution.

    Used by native steps, distrobox create_args, and post_install_notes so
    every template sees the same keys in the same way.  Template-level
    ``[vars]`` are merged last so they can reference the built-in keys but
    cannot shadow them.  Var values are resolved against the context built
    so far, so later vars can reference earlier ones (TOML preserves key
    order).
    """
    mem = detect.total_memory_gb()
    paths = cfg.get("paths", {})
    compose_dir = utils.expand_path(paths.get("compose_dir", "~/ai-stack/core"))
    models_raw = paths.get("models_dir", "")
    models_dir = str(utils.expand_path(models_raw)) if models_raw else ""
    ctx = {
        "port": port if port is not None else "",
        "home": str(Path.home()),
        "user": utils.current_user(),
        "architecture": detect.dpkg_architecture() or "",
        "ubuntu_codename": detect.ubuntu_codename() or "",
        "compose_dir": str(compose_dir),
        "models_dir": models_dir,
        "models_dir_display": models_dir or "(not configured)",
        "infra_root": str(compose_dir.parent),  # deprecated — use compose_dir
        "group": cfg["host"].get("group", "ai-stack"),
        "gc_threshold": "0.9" if (mem and mem >= 128) else "0.8",
    }
    ctx["backend_connections"] = (
        _render_backends(backends, state, cfg)
        if backends and state is not None
        else ""
    )
    if config_values:
        for key, rendered in config_values.items():
            ctx[f"config_{key}"] = rendered
    if template_vars:
        for key, value in template_vars.items():
            if key not in ctx:
                ctx[key] = str(value).format(**ctx)
    return ctx


def _run_native_steps(
    svc_name: str, steps: list, ctx: dict, *, phase: str = "install",
) -> bool:
    """Run a list of ``[[native.*]]`` step dicts. Returns True if all succeed."""
    for i, step in enumerate(steps, start=1):
        label = f"{svc_name} {phase} step {i}"
        if not isinstance(step, dict):
            ui.error(
                f"Template for {svc_name}: {phase} step {i} is not a table. "
                f"The native-step schema uses cmd=[…] or write_file=… entries "
                f"— see any template for an example."
            )
            return False
        unknown = set(step.keys()) - _NATIVE_STEP_KEYS
        if unknown:
            ui.error(f"Template {label} has unknown step keys: {sorted(unknown)}")
            return False

        requires = step.get("requires_var")
        if requires and not ctx.get(requires):
            continue

        if _should_skip_step(step, ctx, label=label):
            continue

        optional_prompt = step.get("optional")
        if optional_prompt:
            rendered_prompt = str(optional_prompt).format(**ctx)
            if not ui.prompt_yes_no(rendered_prompt, default=False):
                ui.info("Skipped.")
                continue

        if not _execute_native_step(step, ctx, label=label):
            return False
    return True


def _install_native(
    svc: ServiceTemplate, port: int | None, cfg: dict,
    *, config_rendered: dict[str, str] | None = None,
) -> bool:
    steps = svc.native.get("steps", [])
    if not steps:
        ui.error(f"Template for {svc.name} has no native.steps defined.")
        return False
    ctx = _template_ctx(cfg, port, svc.vars, config_values=config_rendered)
    return _run_native_steps(svc.name, steps, ctx, phase="install")


def _should_skip_step(step: dict, ctx: dict, *, label: str) -> bool:
    """Check the ``skip_if`` guard: if the command exits 0, skip the step."""
    skip_cmd = step.get("skip_if")
    if not skip_cmd:
        return False
    if not isinstance(skip_cmd, list) or not all(isinstance(a, str) for a in skip_cmd):
        ui.warn(f"Template {label}: skip_if must be a list of strings — ignoring.")
        return False
    resolved = [arg.format(**ctx) for arg in skip_cmd]
    result = utils.run(resolved, capture=True, check=False)
    if result.returncode == 0:
        ui.info(f"{label}: already done — skipping.")
        return True
    return False


def _execute_native_step(step: dict, ctx: dict, *, label: str) -> bool:
    """Execute one [[native.steps]] entry. Returns True on success."""
    if "cmd" in step:
        raw = step["cmd"]
        if not isinstance(raw, list) or not all(isinstance(a, str) for a in raw):
            ui.error(f"Template {label}: cmd must be a list of strings.")
            return False
        cmd = [arg.format(**ctx) for arg in raw]
        ui.info(f"Running: {' '.join(cmd)}")
        try:
            utils.run_logged(cmd)
        except utils.CommandError as exc:
            ui.error(str(exc))
            return False
        return True

    if "write_file" in step:
        path = Path(str(step["write_file"]).format(**ctx))
        content = str(step.get("content", "")).format(**ctx)
        use_sudo = bool(step.get("sudo", False))
        use_append = bool(step.get("append", False))
        ui.info(f"{'Appending to' if use_append else 'Writing'} {path}"
                f"{' (via sudo)' if use_sudo else ''}")
        return _write_file_step(path, content, use_sudo=use_sudo, append=use_append)

    ui.error(f"Template {label} has no 'cmd' or 'write_file' — unknown step type.")
    return False


def _write_file_step(
    path: Path, content: str, *, use_sudo: bool, append: bool = False
) -> bool:
    """Write or append ``content`` to ``path``. Uses ``sudo tee`` when ``use_sudo``."""
    if use_sudo:
        ok = utils.sudo_write_file(path, content, append=append)
        if not ok:
            ui.error(f"sudo tee {path} failed.")
            return False
    else:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            mode = "a" if append else "w"
            with open(path, mode, encoding="utf-8") as fh:
                fh.write(content)
        except OSError as exc:
            ui.error(f"Cannot write {path}: {exc}")
            return False
    return True


# -- Distrobox installer -----------------------------------------------------


def _ensure_distrobox_prereqs(
    tool_root: Path, cfg: dict, state: dict
) -> tuple[bool, dict]:
    """Ensure distrobox + a container runtime are on PATH; offer to install if not.

    Returns ``(ok, state)``. State is updated when the prereq install succeeds
    so that distrobox is tracked in ``state.toml``.
    """
    from . import config as config_mod  # local import — avoid cycle at module load

    have_distrobox = utils.which("distrobox") is not None
    have_runtime = utils.which("podman") is not None or utils.which("docker") is not None
    if have_distrobox and have_runtime:
        return True, state

    missing = []
    if not have_distrobox:
        missing.append("distrobox")
    if not have_runtime:
        missing.append("a container runtime (podman/docker)")
    ui.warn(f"Missing prereq: {', '.join(missing)}.")

    template_path = tool_root / "templates" / "native" / "distrobox.toml"
    if not template_path.exists():
        ui.error(
            f"Cannot auto-install — expected template not found: {template_path}\n"
            "Install manually:  sudo apt install -y distrobox podman"
        )
        return False, state

    if not ui.prompt_yes_no(
        "Install distrobox + podman now via apt (sudo required)?", default=True
    ):
        ui.info("Skipped. Install manually:  sudo apt install -y distrobox podman")
        return False, state

    try:
        prereq = _parse_template(template_path)
    except (tomllib.TOMLDecodeError, KeyError, ValueError) as exc:
        ui.error(f"Cannot load {template_path.name}: {exc}")
        return False, state
    if not _install_native(prereq, None, cfg):
        ui.error("distrobox prereq install failed.")
        return False, state

    if utils.which("distrobox") is None:
        ui.error("distrobox still not on PATH after install — check apt output above.")
        return False, state

    state = config_mod.mark_installed(tool_root, state, "distrobox")
    ui.info("distrobox marked as installed.")
    return True, state


def _install_distrobox(
    svc: ServiceTemplate, tool_root: Path, cfg: dict, state: dict
) -> tuple[bool, dict]:
    """Install a distrobox-backed service. Returns ``(ok, state)``."""
    d = svc.distrobox
    name = d.get("container_name")
    image = d.get("image")
    if not name or not image:
        ui.error(f"Template for {svc.name} is missing distrobox.container_name or image.")
        return False, state

    ok, state = _ensure_distrobox_prereqs(tool_root, cfg, state)
    if not ok:
        return False, state

    ctx = _template_ctx(cfg, port=None, template_vars=svc.vars)
    create_args = d.get("create_args", [])
    resolved_args = [arg.format(**ctx) for arg in create_args]

    # Pre-create any host-side source dirs for --volume HOST:CONTAINER mounts.
    # Without this, podman auto-creates missing host paths as root, which
    # later blocks the user from dropping model files in without sudo.
    for host_path in _extract_volume_host_paths(resolved_args):
        try:
            host_path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            ui.error(f"Cannot create volume source dir {host_path}: {exc}")
            return False, state

    cmd = ["distrobox", "create", "--name", name, "--image", image, *resolved_args]
    ui.info(f"Running: {' '.join(cmd)}")
    try:
        utils.run_logged(cmd)
    except utils.CommandError as exc:
        ui.error(str(exc))
        return False, state
    return True, state


def _extract_volume_host_paths(args: list[str]) -> list[Path]:
    """Pull the HOST side out of every ``--volume HOST:CONTAINER`` pair in argv."""
    hosts: list[Path] = []
    for i, arg in enumerate(args):
        if i == 0 or args[i - 1] not in ("--volume", "-v"):
            continue
        host, _, container = arg.partition(":")
        if not host or not container:
            continue
        hosts.append(Path(host))
    return hosts
