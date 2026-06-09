"""Terminal UI: menus, prompts, status badges, ANSI colors.

All functions here are stdlib-only and defensive about non-TTY stdout (e.g.,
pipes, log files, CI). When stdout is not a TTY or ``--no-color`` is set,
colors are disabled silently.
"""

from __future__ import annotations

import sys
from pathlib import Path


# -- Color state --------------------------------------------------------------

_COLORS_ENABLED = True


def configure_colors(*, enabled: bool) -> None:
    """Enable or disable ANSI colors globally for this run."""
    global _COLORS_ENABLED
    _COLORS_ENABLED = enabled and sys.stdout.isatty()


def clear_screen() -> None:
    """Clear the terminal and move the cursor to home.

    Emits ANSI erase-display (2J) + cursor-home (H). Silent no-op when stdout
    isn't a TTY (same gating as colors) — avoids trashing logs/pipes.
    """
    if _COLORS_ENABLED:
        # \x1b[2J clears the visible screen; \x1b[H moves cursor to 1,1.
        # \x1b[3J clears scrollback (helpful on terminals that keep history).
        print("\033[3J\033[2J\033[H", end="")


def _c(code: str) -> str:
    return code if _COLORS_ENABLED else ""


def _reset() -> str:
    return "\033[0m" if _COLORS_ENABLED else ""


# -- Semantic colors ----------------------------------------------------------


def _green(s: str) -> str:
    return f"{_c(chr(27) + '[32m')}{s}{_reset()}"


def _yellow(s: str) -> str:
    return f"{_c(chr(27) + '[33m')}{s}{_reset()}"


def _red(s: str) -> str:
    return f"{_c(chr(27) + '[31m')}{s}{_reset()}"


def _cyan(s: str) -> str:
    return f"{_c(chr(27) + '[36m')}{s}{_reset()}"


def _dim(s: str) -> str:
    return f"{_c(chr(27) + '[2m')}{s}{_reset()}"


def _bold(s: str) -> str:
    return f"{_c(chr(27) + '[1m')}{s}{_reset()}"


# -- Badges -------------------------------------------------------------------


def badge_done() -> str:
    return _green("[✓]")


def badge_todo() -> str:
    return _dim("[ ]")


def badge_info() -> str:
    return _cyan("[i]")


def badge_warn() -> str:
    return _yellow("[!]")


def badge_error() -> str:
    return _red("[x]")


# -- Output primitives --------------------------------------------------------


def info(msg: str) -> None:
    print(f"{badge_info()} {msg}")
    from . import logger
    logger.write("INFO", msg)


def warn(msg: str) -> None:
    print(f"{badge_warn()} {msg}")
    from . import logger
    logger.write("WARN", msg)


def error(msg: str) -> None:
    print(f"{badge_error()} {msg}", file=sys.stderr)
    from . import logger
    logger.write("ERROR", msg)


def section(title: str) -> None:
    """Render a top-of-screen section header with an underline rule."""
    print(_bold(title))
    print("─" * max(len(title), 3))


def divider(width: int = 40) -> None:
    print("─" * width)


# -- Menus --------------------------------------------------------------------

MenuItem = tuple  # (key, label, description, state_hint)
# state_hint: None, str "info", or a truthy/falsy value for ✓/☐ badge


def _status_badge(hint) -> str:
    if hint is None or hint == "":
        return "   "
    if hint == "info":
        return badge_info()
    if hint:
        return badge_done()
    return badge_todo()


def render_menu(
    title: str,
    items: list[MenuItem],
    *,
    subheader: str | None = None,
    grouped: bool = False,
) -> str:
    """Draw a menu, read one line of input, return the normalized choice string.

    ``items`` is a list of tuples:
        (key, label, description, state_hint)

    When ``grouped`` is true, any item with ``key == ""`` and a non-empty
    ``label`` is rendered as a group header (the Services menu uses this).
    """
    clear_screen()
    section(title)
    if subheader:
        print(_dim(subheader))
    print()
    for key, label, description, hint in items:
        if grouped and key == "":
            print(_bold(f" {label}"))
            continue
        badge = _status_badge(hint)
        key_part = f"{key:>3}." if key not in ("b", "q") else f"  {key}."
        label_part = f"{label:<22}"
        desc_part = _dim(description) if description else ""
        print(f" {badge} {key_part} {label_part} {desc_part}")
    print()
    return input("Select: ").strip().lower()


# -- Prompts ------------------------------------------------------------------


def prompt_yes_no(question: str, *, default: bool = False) -> bool:
    """Prompt Y/n or y/N. Blank input returns ``default``."""
    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        answer = input(f"{question} {suffix} ").strip().lower()
        if not answer:
            return default
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        warn("Please answer y or n.")


def prompt_text(question: str, *, default: str | None = None) -> str:
    """Prompt for free-form text. Blank input returns ``default`` when set."""
    suffix = f" [{default}]" if default else ""
    while True:
        answer = input(f"{question}{suffix}: ").strip()
        if answer:
            return answer
        if default is not None:
            return default
        warn("A value is required.")


def prompt_choice(question: str, *, choices: list[str], default: str) -> str:
    """Prompt for one of ``choices``. Blank returns ``default``."""
    choices_display = " / ".join(
        _bold(c) if c == default else c for c in choices
    )
    while True:
        answer = input(f"{question} ({choices_display}) [{default}]: ").strip().lower()
        if not answer:
            return default
        if answer in choices:
            return answer
        warn(f"Please choose one of: {', '.join(choices)}")


def prompt_dir_path(
    question: str,
    *,
    default: str,
    must_be_under_home: bool = True,
) -> str:
    """Prompt for a directory path with basic validation.

    Rules:
      - blank → returns ``default``
      - rejects shell metacharacters (``; | & $ ` * ? < > ( ) { } [ ] ! " ' \\n \\t``)
        to avoid accidental command-injection if the path is later embedded
        in shell contexts
      - when ``must_be_under_home`` is true (the common case here), rejects
        paths that resolve outside the user's home directory
    """
    import os
    from pathlib import Path

    bad_chars = set(";|&$`*?<>(){}[]!\"'\n\t")

    suffix = f" [{default}]" if default else ""
    while True:
        raw = input(f"{question}{suffix}: ").strip()
        if not raw:
            return default
        if any(ch in bad_chars for ch in raw):
            warn(
                "Path contains shell-unsafe characters. Use only letters, "
                "digits, underscores, hyphens, dots, slashes, spaces, and ~."
            )
            continue
        expanded = Path(os.path.expandvars(os.path.expanduser(raw))).resolve()
        if must_be_under_home:
            home = Path.home().resolve()
            try:
                expanded.relative_to(home)
            except ValueError:
                warn(f"Path must be under your home directory ({home}).")
                continue
        return raw  # return user's raw form (may include ~) — expansion happens later


def prompt_port(question: str, *, default: int) -> int:
    """Prompt for a TCP port. Validates range (1–65535). Blank returns default."""
    while True:
        raw = input(f"{question} [{default}]: ").strip()
        if not raw:
            return default
        try:
            port = int(raw)
        except ValueError:
            warn("Ports are integers.")
            continue
        if 1 <= port <= 65535:
            return port
        warn("Port must be between 1 and 65535.")


def pause() -> None:
    """Wait for the user to press Enter before returning to the menu."""
    input(_dim("Press Enter to continue…"))


# -- File display -------------------------------------------------------------


def print_file(path: Path) -> None:
    """Dump a text file's contents with a thin header."""
    path = Path(path)
    if not path.exists():
        warn(f"{path} does not exist.")
        return
    section(str(path))
    try:
        print(path.read_text(encoding="utf-8"))
    except OSError as exc:
        error(f"Failed to read {path}: {exc}")
