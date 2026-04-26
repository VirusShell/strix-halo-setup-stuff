#!/usr/bin/env python3
"""MS-S1 MAX Setup Tool — entry point and top-level menu loop.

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
        prog="ms-s1-max-setup",
        description="Setup assistant for the Minisforum MS-S1 MAX on Ubuntu 24.04+.",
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
        version=f"ms-s1-max-setup {__version__}",
    )
    return parser.parse_args(argv)


# -- Submenu handlers ---------------------------------------------------------
#
# Each handler takes (tool_root, cfg, state) and returns a (possibly updated)
# (cfg, state) tuple. This keeps mutation explicit and avoids hidden globals.


def run_host_menu(tool_root, cfg, state):
    """Option 2 — host configuration submenu."""
    while True:
        mode = cfg["host"]["mode"]
        items = [
            ("1", "Kernel Parameters", "TTM memory, IOMMU check, GPU/firmware readings",
             state["host"].get("kernel_params")),
            ("2", "Headless Setup", "Disable GUI — reduces attack surface",
             state["host"].get("headless")),
            ("3", "Directory Structure", "Create infrastructure directories",
             state["host"].get("directories")),
            ("4", "User Groups", "Docker, render, video group membership",
             state["host"].get("groups")),
            ("5", "Mode", f"Currently: {mode}. Toggle headless/desktop preference.",
             None),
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
            if host_mod.configure_headless(cfg):
                state = config_mod.mark_host_done(tool_root, state, "headless")
        elif choice == "3":
            if host_mod.create_directories(cfg):
                state = config_mod.mark_host_done(tool_root, state, "directories")
        elif choice == "4":
            if host_mod.add_user_groups():
                state = config_mod.mark_host_done(tool_root, state, "groups")
        elif choice == "5":
            cfg = _prompt_and_save_mode(tool_root, cfg)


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
        svc = services_mod.by_index(templates, choice)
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
        ("headless", "Headless setup"),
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


def _prompt_and_save_mode(tool_root, cfg):
    """Prompt for headless/desktop mode and persist. Returns updated cfg."""
    new_mode = ui.prompt_choice(
        "Mode", choices=["headless", "desktop"], default=cfg["host"]["mode"]
    )
    cfg["host"]["mode"] = new_mode
    config_mod.save_config(tool_root, cfg)
    ui.info(f"Mode set to {new_mode}.")
    ui.pause()
    return cfg


def _check_infra_root_content(root: Path) -> list[str]:
    """Return human-readable descriptions of content found under *root*."""
    findings: list[str] = []
    for subdir in ("core", "models", "data"):
        path = root / subdir
        if path.is_dir() and any(path.iterdir()):
            findings.append(f"{path} (non-empty)")
    return findings


def _change_infra_root(tool_root: Path, cfg: dict, state: dict) -> dict:
    """Prompt for new infra_root with migration warnings. Returns updated cfg."""
    old_raw = cfg["host"]["infra_root"]
    new_raw = ui.prompt_dir_path(
        "New infrastructure directory",
        default=old_raw,
        must_be_under_home=False,
    )
    old_expanded = utils.expand_path(old_raw)
    new_expanded = utils.expand_path(new_raw)

    if old_expanded == new_expanded:
        ui.info("No change.")
        ui.pause()
        return cfg

    findings = _check_infra_root_content(old_expanded)
    if findings:
        ui.warn("Existing content detected at the current infrastructure root:")
        for f in findings:
            print(f"    {f}")
        print()
        ui.info(
            "The tool will use the new path for future installs. "
            "Existing files will NOT be moved automatically."
        )
        ui.info(
            f"To migrate manually:  mv {old_expanded}/* {new_expanded}/"
        )

        templates = services_mod.load_all(tool_root / "templates")
        tracked_distrobox = [
            svc.distrobox.get("container_name", svc.name)
            for svc in templates
            if svc.install_method == "distrobox"
            and state.get("installed", {}).get(svc.name)
        ]
        if tracked_distrobox:
            names = ", ".join(tracked_distrobox)
            ui.warn(
                f"Distrobox container(s) ({names}) have paths baked in from "
                "creation. To pick up the new root, remove and reinstall via "
                "this tool (Services menu → select service → redeploy)."
            )

        print()
        if not ui.prompt_yes_no("Proceed with changing infra_root?", default=False):
            ui.info("No changes made.")
            ui.pause()
            return cfg

    cfg["host"]["infra_root"] = new_raw
    config_mod.save_config(tool_root, cfg)
    ui.info(f"Infrastructure root set to {new_raw}.")
    ui.pause()
    return cfg


def run_settings(tool_root, cfg, state):
    """Option 5 — tool configuration."""
    while True:
        log_status = "on" if cfg["logging"]["enabled"] else "off"
        items = [
            ("1", "View config.toml", "Print current tool configuration", None),
            ("2", "Change infra root", f"Current: {cfg['host']['infra_root']}", None),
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
            cfg = _change_infra_root(tool_root, cfg, state)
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
    if log_path:
        ui.info(f"Logging to {log_path}")

    while True:
        if state.get("reboot_pending"):
            ui.warn(
                "Pending reboot — kernel parameter changes from a previous run "
                "haven't taken effect yet."
            )
            print()
        items = [
            ("1", "Host", "Kernel params, headless, directories, groups, mode", None),
            ("2", "Services", "Install and configure individual tools", None),
            ("3", "Status", "What's installed and current system state", None),
            ("4", "Settings", "Tool configuration", None),
            ("q", "Quit", "", None),
        ]
        header = f"MS-S1 MAX Setup Tool · v{__version__}"
        subheader = detect.brief_environment_line(cfg)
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
        "MS-S1 MAX Setup Tool. First run — defaults written:\n"
        f"  Infrastructure root: {cfg['host']['infra_root']}\n"
        f"  Mode:                {cfg['host']['mode']}\n"
        "\n"
        "Change either from the menus when you're ready:\n"
        "  • Host → Mode to switch between headless and desktop\n"
        "  • Settings → Change infra root to pick a different directory\n"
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
