#!/usr/bin/env python3
"""Strix Halo Setup Tool — entry point and top-level menu loop.

Run: ``python3 setup.py``

Python 3.12+, standard library only. No pip, no venv.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if sys.version_info < (3, 12):
    sys.exit(
        "This tool requires Python 3.12 or newer (Ubuntu 24.04+ ships with 3.12). "
        f"Found {sys.version_info.major}.{sys.version_info.minor}."
    )

TOOL_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOL_ROOT))

from lib import config as config_mod  # noqa: E402
from lib import detect  # noqa: E402
from lib import host as host_mod  # noqa: E402
from lib import logger  # noqa: E402
from lib import services as services_mod  # noqa: E402
from lib import ui  # noqa: E402
from lib import utils  # noqa: E402


__version__ = config_mod.TOOL_VERSION


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(
        prog="strix-halo-setup",
        description=(
            "Setup assistant for AMD Strix Halo (gfx1151) on Ubuntu 24.04+, "
            "primarily designed for the Minisforum MS-S1 MAX."
        ),
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colors (useful for logs or non-TTY pipes).",
    )
    parser.add_argument(
        "--reset-state",
        action="store_true",
        help="Remove state.toml so the tool re-discovers all installed services.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"strix-halo-setup {__version__}",
    )
    return parser.parse_args(argv)


# -- Submenu handlers ---------------------------------------------------------
#
# Each handler takes (tool_root, cfg, state) and returns a (possibly updated)
# (cfg, state) tuple. This keeps mutation explicit and avoids hidden globals.


def run_host_menu(tool_root, cfg, state):
    """Option 2 — host configuration submenu."""
    while True:
        items = [
            ("1", "Kernel Parameters", "TTM memory, IOMMU check, GPU/firmware readings",
             state["host"].get("kernel_params")),
            ("2", "Directory Structure", "Create infrastructure directories",
             state["host"].get("directories")),
            ("3", "User Groups", "Docker, render, video group membership",
             state["host"].get("groups")),
            ("b", "Back", "", None),
        ]
        choice = ui.render_menu("Host Configuration", items)
        if choice in ("b", "q"):
            return cfg, state
        if choice == "1":
            if host_mod.configure_kernel_params(tool_root, cfg, state):
                state = config_mod.mark_host_done(tool_root, state, "kernel_params")
                state = config_mod.set_reboot_pending(tool_root, state, True)
        elif choice == "2":
            ok, cfg = host_mod.create_directories(cfg)
            if ok:
                config_mod.save_config(tool_root, cfg)
                state = config_mod.mark_host_done(tool_root, state, "directories")
        elif choice == "3":
            if host_mod.add_user_groups():
                state = config_mod.mark_host_done(tool_root, state, "groups")


def run_services_menu(tool_root, cfg, state):
    """Option 3 — install and configure individual services."""
    templates = services_mod.load_all(tool_root / "templates")
    if not templates:
        ui.warn("No service templates found under templates/.")
        ui.pause()
        return cfg, state

    while True:
        items = services_mod.render_menu_entries(templates, state)
        items.append(("u", "Update All Installed", "Pull latest for all tracked services", None))
        items.append(("b", "Back", "", None))
        choice = ui.render_menu("Services", items, grouped=True)
        if choice in ("b", "q"):
            return cfg, state
        if choice == "u":
            state = _run_bulk_update(tool_root, cfg, state, templates)
            continue
        svc = services_mod.select_service(templates, choice, state)
        if svc is None:
            ui.warn(f"Unknown selection: {choice}")
            continue
        ok, state = services_mod.install_service(
            svc, tool_root, cfg, state, templates=templates,
        )
        if ok:
            state = config_mod.mark_installed(tool_root, state, svc.name)


def _run_bulk_update(tool_root, cfg, state, templates):
    """Update all tracked services. Returns updated state."""
    targets = [
        svc for svc in templates
        if (s := services_mod.detect_status(svc, state)).is_installed and s.tracked
    ]
    if not targets:
        ui.info("No tracked services to update.")
        ui.pause()
        return state

    ui.section("Bulk Update")
    for i, svc in enumerate(targets, 1):
        print(f"  {i}. {svc.display_name} ({svc.install_method})")
    print()
    if not ui.prompt_yes_no(f"Update {len(targets)} service(s)?", default=False):
        return state

    has_native = any(s.install_method == "native" for s in targets)
    if has_native:
        ui.info("Running apt-get update (once for all native services)…")
        try:
            utils.run_logged(["sudo", "apt-get", "update"])
        except utils.CommandError as exc:
            ui.error(f"apt-get update failed: {exc}")
            ui.warn("Skipping native service updates.")
            has_native = False

    succeeded: list[str] = []
    failed: list[str] = []
    for i, svc in enumerate(targets, 1):
        ui.info(f"[{i}/{len(targets)}] Updating {svc.display_name}…")
        skip_apt = has_native and svc.install_method == "native"
        ok = services_mod.update_service(
            svc, tool_root, cfg, state, skip_apt_update=skip_apt,
        )
        (succeeded if ok else failed).append(svc.display_name)

    print()
    ui.section("Update Summary")
    ui.info(f"{len(succeeded)} succeeded, {len(failed)} failed.")
    if failed:
        for name in failed:
            ui.warn(f"  Failed: {name}")
    ui.pause()
    return state


def run_status(tool_root, cfg, state):
    """Option 4 — read-only dashboard."""
    ui.section("System Status")
    sysinfo = detect.system_summary()
    for line in sysinfo:
        print(f"  {line}")
    print()
    ui.section("Host Configuration")
    for key, label in [
        ("kernel_params", "Kernel parameters"),
        ("directories", "Directory structure"),
        ("groups", "User groups"),
    ]:
        done = state["host"].get(key)
        badge = ui.badge_done() if done else ui.badge_todo()
        when = f" ({done})" if done else ""
        print(f"  {badge} {label}{when}")
    print()
    ui.section("Services")
    templates = services_mod.load_all(tool_root / "templates")
    for svc in templates:
        status = services_mod.detect_status(svc, state)
        print(f"  {status.badge} {svc.display_name:<18} {status.detail}")
    print()
    issues = detect.known_issues()
    if issues:
        ui.section("Detected Issues")
        for issue in issues:
            ui.warn(f"  - {issue}")
        print()
    ui.pause()
    return cfg, state


def _change_paths(tool_root: Path, cfg: dict) -> dict:
    """Submenu for changing compose_dir and models_dir. Returns updated cfg."""
    paths = cfg.get("paths", {})
    while True:
        compose_raw = paths.get("compose_dir", "~/ai-stack/core")
        models_raw = paths.get("models_dir", "")
        items = [
            ("1", "Compose directory", f"Current: {compose_raw}", None),
            ("2", "Models directory",
             f"Current: {models_raw or '(not configured)'}", None),
            ("b", "Back", "", None),
        ]
        choice = ui.render_menu("Paths", items)
        if choice in ("b", "q"):
            return cfg

        if choice == "1":
            new_raw = ui.prompt_dir_path(
                "Compose directory", default=compose_raw,
                must_be_under_home=False,
            )
            if utils.expand_path(new_raw) != utils.expand_path(compose_raw):
                cfg.setdefault("paths", {})["compose_dir"] = new_raw
                config_mod.save_config(tool_root, cfg)
                ui.info(f"Compose directory set to {new_raw}.")
            else:
                ui.info("No change.")
            ui.pause()

        elif choice == "2":
            new_raw = ui.prompt_dir_path(
                "Models directory (empty to clear)",
                default=models_raw or "/srv/ai-stack/models",
                must_be_under_home=False,
            )
            new_expanded = utils.expand_path(new_raw) if new_raw else None
            if new_expanded and host_mod._is_under_home(new_expanded):
                ui.error(
                    "Lemonade Server runs with ProtectHome=yes — it cannot "
                    "access paths under /home/. Choose a path outside /home/."
                )
                ui.pause()
                continue
            cfg.setdefault("paths", {})["models_dir"] = new_raw
            config_mod.save_config(tool_root, cfg)
            if new_raw:
                ui.info(f"Models directory set to {new_raw}.")
            else:
                ui.info("Models directory cleared.")
            ui.pause()


def run_settings(tool_root, cfg, state):
    """Option 5 — tool configuration."""
    while True:
        log_status = "on" if cfg["logging"]["enabled"] else "off"
        items = [
            ("1", "View config.toml", "Print current tool configuration", None),
            ("2", "Change paths", f"Compose: {cfg.get('paths', {}).get('compose_dir', '~/ai-stack/core')}", None),
            ("3", "View state.toml", "Print tool activity history", None),
            ("4", "Logging", f"Currently: {log_status}", None),
            ("5", "Reset tool state", "Remove state.toml (confirmation required)", None),
            ("b", "Back", "", None),
        ]
        choice = ui.render_menu("Settings", items)
        if choice in ("b", "q"):
            return cfg, state
        if choice == "1":
            ui.print_file(tool_root / "config.toml")
            ui.pause()
        elif choice == "2":
            cfg = _change_paths(tool_root, cfg)
        elif choice == "3":
            ui.print_file(tool_root / "state.toml")
            ui.pause()
        elif choice == "4":
            cfg = run_logging_settings(tool_root, cfg)
        elif choice == "5":
            if ui.prompt_yes_no(
                "Remove state.toml and forget all tracked installs?", default=False
            ):
                config_mod.reset_state(tool_root)
                state = config_mod.load_state(tool_root)
                ui.info("State reset.")
                ui.pause()


def run_logging_settings(tool_root, cfg):
    """Logging submenu under Settings."""
    while True:
        log_cfg = cfg["logging"]
        enabled = log_cfg["enabled"]
        verbose = log_cfg["verbose"]
        keep = log_cfg["keep_last"]
        log_path = logger.log_path()

        items = [
            ("1", "Toggle logging", f"Currently: {'enabled' if enabled else 'disabled'}", None),
            ("2", "Toggle verbose", f"Currently: {'on' if verbose else 'off'}", None),
            ("3", "Log retention", f"Keep last {keep} log files", None),
            ("4", "View latest log", str(log_path) if log_path else "no active log", None),
            ("5", "Open logs directory", str(tool_root / "logs"), None),
            ("b", "Back", "", None),
        ]
        choice = ui.render_menu("Logging Settings", items)
        if choice in ("b", "q"):
            return cfg
        if choice == "1":
            cfg["logging"]["enabled"] = not enabled
            config_mod.save_config(tool_root, cfg)
            new_state = "enabled" if cfg["logging"]["enabled"] else "disabled"
            ui.info(f"Logging {new_state}. Takes full effect on next run.")
            ui.pause()
        elif choice == "2":
            cfg["logging"]["verbose"] = not verbose
            config_mod.save_config(tool_root, cfg)
            new_state = "on" if cfg["logging"]["verbose"] else "off"
            ui.info(f"Verbose logging {new_state}.")
            ui.pause()
        elif choice == "3":
            raw = ui.prompt_text("Keep how many log files?", default=str(keep))
            try:
                new_keep = int(raw)
                if new_keep < 1:
                    raise ValueError
            except ValueError:
                ui.warn("Must be a positive integer.")
                ui.pause()
                continue
            cfg["logging"]["keep_last"] = new_keep
            config_mod.save_config(tool_root, cfg)
            ui.info(f"Log retention set to {new_keep}.")
            ui.pause()
        elif choice == "4":
            if log_path and log_path.exists():
                ui.print_file(log_path)
            else:
                ui.info("No log file for this session.")
            ui.pause()
        elif choice == "5":
            logs_dir = tool_root / "logs"
            if logs_dir.exists():
                logs = sorted(logs_dir.glob("setup-*.log"), reverse=True)
                if logs:
                    ui.section("Log files")
                    for lf in logs[:20]:
                        print(f"  {lf.name}")
                else:
                    ui.info("No log files found.")
            else:
                ui.info("Logs directory does not exist yet.")
            ui.pause()


# -- Main menu ----------------------------------------------------------------


def main_menu(tool_root: Path) -> int:
    """Main menu loop. First-run onboarding is handled on the way in."""
    cfg, state, first_run = config_mod.load_or_init(tool_root)
    if first_run:
        cfg, state = onboarding(tool_root)

    log_cfg = cfg.get("logging", {})
    log_path = logger.init(
        tool_root,
        enabled=log_cfg.get("enabled", True),
        verbose=log_cfg.get("verbose", False),
        keep_last=log_cfg.get("keep_last", 10),
    )
    if state.get("reboot_pending") and host_mod.kernel_params_applied():
        state = config_mod.set_reboot_pending(tool_root, state, False)

    while True:
        items = [
            ("1", "Host", "Kernel params, directories, groups", None),
            ("2", "Services", "Install and configure individual tools", None),
            ("3", "Status", "What's installed and current system state", None),
            ("4", "Settings", "Tool configuration", None),
            ("q", "Quit", "", None),
        ]
        header = f"Strix Halo Setup Tool · v{__version__}"
        subheader = detect.brief_environment_line(cfg)
        if log_path:
            subheader += f"  |  Log: {log_path.name}"
        if state.get("reboot_pending"):
            subheader += (
                "\n\n  ⚠ Pending reboot — kernel parameter changes "
                "from a previous run haven't taken effect yet."
            )
        choice = ui.render_menu(header, items, subheader=subheader)
        if choice == "q":
            return 0
        handler = {
            "1": run_host_menu,
            "2": run_services_menu,
            "3": run_status,
            "4": run_settings,
        }.get(choice)
        if handler is None:
            ui.warn(f"Unknown selection: {choice}")
            continue
        cfg, state = handler(tool_root, cfg, state)


def onboarding(tool_root: Path):
    """First-run welcome. Writes default config.toml and state.toml — no prompts.

    Infrastructure directory and headless/desktop mode are both changeable
    from the menus (Settings → Change infra root, Host → Mode). Forcing
    answers at startup before the user has context didn't serve anyone.
    """
    cfg = config_mod.default_config()
    config_mod.save_config(tool_root, cfg)
    state = config_mod.default_state()
    config_mod.save_state(tool_root, state)

    ui.clear_screen()
    ui.section("Welcome")
    print(
        "Strix Halo Setup Tool. First run — defaults written:\n"
        f"  Compose directory: {cfg['paths']['compose_dir']}\n"
        "\n"
        "Change from the menus when you're ready:\n"
        "  • Settings → Change paths to configure directories\n"
    )
    ui.pause()
    return cfg, state


def main(argv: list[str] | None = None) -> int:
    """Program entry point."""
    args = parse_args(argv)
    ui.configure_colors(enabled=not args.no_color)

    if args.reset_state:
        removed = config_mod.reset_state(TOOL_ROOT)
        ui.info(
            "state.toml removed — tool will re-discover installed services."
            if removed
            else "No state.toml to remove."
        )

    try:
        return main_menu(TOOL_ROOT)
    except KeyboardInterrupt:
        print()
        ui.info("Exiting.")
        return 130
    finally:
        logger.close()


if __name__ == "__main__":
    raise SystemExit(main())
