"""Host-level configuration: GRUB params, headless mode, directories, groups.

The GRUB parser is the most safety-critical piece of the tool. Corrupting
``/etc/default/grub`` can render the machine unbootable, so the merge logic
is isolated in pure-functional helpers and exercised by ``tests/test_grub.py``.
"""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

from . import detect, ui, utils


GRUB_DEFAULT_PATH = Path("/etc/default/grub")

# Target kernel parameters:
#   ttm.pages_limit=32505856  (minimum — larger is OK, kept as-is)
#
# IOMMU handling is separate from the merge logic — see audit_iommu_params().
# The merge function handles TTM and deprecated params; IOMMU decisions are
# context-dependent (Lemonade installed?) and presented interactively.
TARGET_TTM_PAGES_LIMIT = "ttm.pages_limit"
TARGET_TTM_PAGES_LIMIT_MIN = 32505856  # 124 GiB at 4 KiB pages

# -- IOMMU validation tables ---------------------------------------------------
#
# From kernel documentation. The tool doesn't set any IOMMU param — it only
# audits existing ones for NPU-breaking or invalid values.

VALID_IOMMU_VALUES = frozenset({
    "off", "force", "noforce", "biomerge", "merge", "nomerge",
    "panic", "nopanic", "forcesac", "soft", "pt", "nopt",
})

VALID_AMD_IOMMU_VALUES = frozenset({
    "off", "force_isolation", "force_enable", "fullflush",
    "pgtbl_v1", "pgtbl_v2", "irtcachedis", "nohugepages",
})


# -- Kernel parameters --------------------------------------------------------


def _print_system_readings() -> None:
    """Show OS / RAM / kernel / linux-firmware readings relevant to GPU+NPU stability.

    Surfaced at the top of the Kernel Parameters flow because they influence
    the advice the tool gives (bad firmware → defer; old kernel → inform; low
    visible RAM → likely UMA misconfig in BIOS). BIOS recommendations proper
    (UMA framebuffer, IOMMU, Resizable BAR, Power Mode) are in the docs — the
    tool can't modify them, so it doesn't pretend to offer a menu for them.
    """
    ui.section("System Readings")
    rel = detect.os_release()
    if rel.get("PRETTY_NAME"):
        supported = detect.ubuntu_is_fully_supported()
        if supported is True:
            print(f"  {ui.badge_done()} OS: {rel['PRETTY_NAME']} "
                  "(kernel 7.0+, in-tree AMDXDNA)")
        elif supported is False:
            print(f"  {ui.badge_info()} OS: {rel['PRETTY_NAME']}")
        else:
            print(f"  OS: {rel['PRETTY_NAME']}")
    mem = detect.total_memory_gb()
    if mem:
        print(f"  Total visible RAM: {mem} GiB "
              f"(low value may indicate BIOS UMA framebuffer set too high)")
    kernel = detect.kernel_version()
    if kernel:
        ok = detect.kernel_meets_minimum()
        badge = ui.badge_done() if ok else ui.badge_warn()
        print(f"  {badge} Kernel: {kernel} (minimum 6.18.4 for gfx1151 stability)")
    fw = detect.linux_firmware_version()
    if fw:
        bad = detect.firmware_is_bad()
        badge = ui.badge_warn() if bad else ui.badge_done()
        note = " (BREAKS ROCm — avoid this version)" if bad else ""
        print(f"  {badge} linux-firmware: {fw}{note}")
    upgrade = detect.ubuntu_upgrade_recommendation()
    if upgrade:
        print()
        wrapped = textwrap.wrap(upgrade, width=70)
        for i, line in enumerate(wrapped):
            prefix = f"  {ui.badge_info()} " if i == 0 else "        "
            print(f"{prefix}{line}")
    print()


@dataclass(frozen=True)
class GrubMergeResult:
    """Outcome of merging current GRUB params with target state."""
    old_cmdline: str
    new_cmdline: str
    added: list[str]
    removed: list[str]
    replaced: list[tuple[str, str]]  # (old_token, new_token)
    notes: list[str]

    @property
    def changed(self) -> bool:
        return self.old_cmdline != self.new_cmdline


def parse_cmdline_tokens(cmdline: str) -> list[str]:
    """Split a GRUB_CMDLINE_LINUX_DEFAULT value into its whitespace-separated tokens.

    Collapses runs of whitespace, preserves token order. Empty input → [].
    """
    if not cmdline:
        return []
    return cmdline.split()


def _token_key(token: str) -> str:
    """Return the left side of ``key=value``, or the whole token for bare flags."""
    return token.split("=", 1)[0]


def _token_value(token: str) -> str | None:
    if "=" in token:
        return token.split("=", 1)[1]
    return None


@dataclass(frozen=True)
class IommuFinding:
    """One problematic or invalid IOMMU-related kernel param."""
    token: str
    severity: str  # "critical" (kills NPU) | "invalid" (unrecognized value)
    explanation: str


def audit_iommu_params(cmdline: str) -> list[IommuFinding]:
    """Check IOMMU-related kernel params for NPU-breaking or invalid values.

    Separate from ``merge_kernel_params`` because IOMMU decisions are
    context-dependent (is Lemonade installed?) and user-driven rather than
    automatic. The merge function handles TTM and deprecated params; this
    function handles IOMMU.

    Only one thing actually matters for NPU operation: ``amd_iommu=off``
    and ``iommu=off`` must not be set. Everything else — ``iommu=pt``, no
    IOMMU param at all, any other combination — is fine. The NPU doesn't
    care about passthrough vs full translation; it just needs the IOMMU
    subsystem to exist.
    """
    findings: list[IommuFinding] = []
    for tok in parse_cmdline_tokens(cmdline):
        key = _token_key(tok)
        value = _token_value(tok)
        if value is None:
            continue

        if key == "amd_iommu":
            if value == "off":
                findings.append(IommuFinding(
                    token=tok,
                    severity="critical",
                    explanation=(
                        "Disables AMD IOMMU entirely. The AMDXDNA NPU "
                        "driver requires IOMMU to be initialized — "
                        "without it, the NPU is invisible to userspace "
                        "and FastFlowLM cannot function."
                    ),
                ))
            elif value not in VALID_AMD_IOMMU_VALUES:
                findings.append(IommuFinding(
                    token=tok,
                    severity="invalid",
                    explanation=(
                        f"'{value}' is not a recognized amd_iommu value. "
                        f"Valid: {', '.join(sorted(VALID_AMD_IOMMU_VALUES))}"
                    ),
                ))

        elif key == "iommu":
            if value == "off":
                findings.append(IommuFinding(
                    token=tok,
                    severity="critical",
                    explanation=(
                        "Disables IOMMU entirely (same effect as "
                        "amd_iommu=off on AMD platforms). The AMDXDNA "
                        "NPU driver requires IOMMU — without it, the "
                        "NPU is invisible to userspace and FastFlowLM "
                        "cannot function."
                    ),
                ))
            elif value not in VALID_IOMMU_VALUES:
                findings.append(IommuFinding(
                    token=tok,
                    severity="invalid",
                    explanation=(
                        f"'{value}' is not a recognized iommu value. "
                        f"Valid: {', '.join(sorted(VALID_IOMMU_VALUES))}"
                    ),
                ))

    return findings


def merge_kernel_params(current_cmdline: str) -> GrubMergeResult:
    """Apply the tool's kernel-parameter rules to ``current_cmdline``.

    Rules:
      * ``ttm.pages_limit=<n>`` — required. Keep when n >= minimum; raise
        otherwise. Append at the default minimum when absent.
      * ``amdgpu.gttsize=*`` — remove (deprecated on kernel 6.17+).
      * ``ttm.page_pool_size=*`` — remove (redundant with ttm.pages_limit).
      * Everything else — preserve (including IOMMU params, which are
        audited separately by ``audit_iommu_params``).

    Pure function — no I/O. Returns a structured description of what
    changed so the UI can display it and the user can confirm.
    """
    tokens = parse_cmdline_tokens(current_cmdline)
    added: list[str] = []
    removed: list[str] = []
    replaced: list[tuple[str, str]] = []
    notes: list[str] = []

    out: list[str] = []
    seen_ttm_pages_limit = False

    for tok in tokens:
        key = _token_key(tok)

        # amdgpu.gttsize — deprecated on kernel 6.17+.
        if key == "amdgpu.gttsize":
            removed.append(tok)
            notes.append("'amdgpu.gttsize' is deprecated on kernel 6.17+; removing.")
            continue

        # ttm.page_pool_size — redundant with ttm.pages_limit.
        if key == "ttm.page_pool_size":
            removed.append(tok)
            notes.append("'ttm.page_pool_size' is redundant with ttm.pages_limit; removing.")
            continue

        # Existing ttm.pages_limit — keep when >= minimum, else raise.
        if key == TARGET_TTM_PAGES_LIMIT:
            value = _token_value(tok) or ""
            try:
                num = int(value)
            except ValueError:
                num = 0
            if num >= TARGET_TTM_PAGES_LIMIT_MIN:
                out.append(tok)
            else:
                new_tok = f"{TARGET_TTM_PAGES_LIMIT}={TARGET_TTM_PAGES_LIMIT_MIN}"
                replaced.append((tok, new_tok))
                notes.append(
                    f"'{tok}' is below minimum; raising to "
                    f"'{TARGET_TTM_PAGES_LIMIT_MIN}'."
                )
                out.append(new_tok)
            seen_ttm_pages_limit = True
            continue

        # Everything else: preserve untouched. IOMMU params are audited
        # separately by audit_iommu_params() and handled interactively.
        out.append(tok)

    if not seen_ttm_pages_limit:
        new_tok = f"{TARGET_TTM_PAGES_LIMIT}={TARGET_TTM_PAGES_LIMIT_MIN}"
        out.append(new_tok)
        added.append(new_tok)

    new_cmdline = " ".join(out)
    return GrubMergeResult(
        old_cmdline=current_cmdline,
        new_cmdline=new_cmdline,
        added=added,
        removed=removed,
        replaced=replaced,
        notes=notes,
    )


# GRUB file read/write -------------------------------------------------------


_GRUB_LINE_RE = re.compile(
    r'^(?P<prefix>\s*)GRUB_CMDLINE_LINUX_DEFAULT\s*=\s*'
    r'(?P<quote>["\']?)(?P<value>.*?)(?P=quote)\s*$'
)


def extract_cmdline_default(grub_text: str) -> tuple[str, int | None]:
    """Find the last uncommented GRUB_CMDLINE_LINUX_DEFAULT line.

    Returns ``(cmdline_value, line_index)`` or ``("", None)`` if absent.
    GRUB's own semantics: the last assignment wins.
    """
    last_value = ""
    last_idx: int | None = None
    for idx, raw in enumerate(grub_text.splitlines()):
        if raw.lstrip().startswith("#"):
            continue
        match = _GRUB_LINE_RE.match(raw)
        if match:
            last_value = match.group("value")
            last_idx = idx
    return last_value, last_idx


def rewrite_grub_text(grub_text: str, new_cmdline: str) -> str:
    """Return ``grub_text`` with its last GRUB_CMDLINE_LINUX_DEFAULT line replaced.

    - If no uncommented line exists, one is appended.
    - Quote style: always emit double-quoted value. Internal double quotes are
      escaped with backslash (GRUB's shell-like quoting accepts this).
    - Trailing newline behavior of the input is preserved: if the input ends
      with a newline, so does the output; otherwise no trailing newline is added.
    """
    lines = grub_text.splitlines()
    had_trailing_newline = grub_text.endswith(("\n", "\r"))

    replacement = f'GRUB_CMDLINE_LINUX_DEFAULT="{_escape_grub_value(new_cmdline)}"'

    _, idx = extract_cmdline_default(grub_text)
    if idx is None:
        lines.append(replacement)
    else:
        lines[idx] = replacement

    joined = "\n".join(lines)
    return joined + "\n" if had_trailing_newline else joined


def _escape_grub_value(value: str) -> str:
    """Escape double quotes and backslashes for inside a double-quoted GRUB value."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def configure_kernel_params(
    tool_root: Path, cfg: dict, state: dict | None = None,
) -> bool:
    """Interactive entry point for kernel-parameter configuration.

    Returns ``True`` when a change was applied (caller marks state).

    The flow has two phases:
      1. **Automatic merge** — TTM and deprecated-param changes are computed
         deterministically by ``merge_kernel_params``.
      2. **IOMMU audit** — ``audit_iommu_params`` flags NPU-breaking or
         invalid IOMMU values. Each finding is presented individually and
         the user decides whether to remove it, with context-aware defaults
         (Lemonade installed → default yes; not installed → default no).
    """
    if not GRUB_DEFAULT_PATH.exists():
        ui.warn(f"{GRUB_DEFAULT_PATH} does not exist — is this Ubuntu?")
        ui.pause()
        return False

    try:
        current_text = GRUB_DEFAULT_PATH.read_text(encoding="utf-8")
    except OSError as exc:
        ui.error(f"Cannot read {GRUB_DEFAULT_PATH}: {exc}")
        ui.pause()
        return False

    current_cmdline, _ = extract_cmdline_default(current_text)
    result = merge_kernel_params(current_cmdline)

    _print_system_readings()

    ui.section("Kernel Parameters")
    print(f"Current:\n  {current_cmdline or '(empty)'}\n")

    # Show automatic changes (TTM, deprecated params)
    if result.added or result.removed or result.replaced:
        for note in result.notes:
            print(f"  {ui.badge_info()} {note}")
        print()

    # -- IOMMU audit (context-dependent, interactive) --------------------------

    iommu_findings = audit_iommu_params(result.new_cmdline)
    tokens_to_remove: list[str] = []

    if iommu_findings:
        lemonade_installed = (
            detect.systemd_unit_active("lemonade-server.service")
            or bool((state or {}).get("installed", {}).get("lemonade"))
        )

        ui.section("IOMMU Audit")
        for finding in iommu_findings:
            if finding.severity == "critical":
                ui.warn(f"{finding.token}: {finding.explanation}")
                if lemonade_installed:
                    ui.warn(
                        "Lemonade Server is installed — NPU acceleration "
                        "via FastFlowLM will not work with this setting."
                    )
                else:
                    ui.info(
                        "Lemonade is not currently installed. This setting "
                        "would prevent NPU acceleration if you install it "
                        "later."
                    )
                if ui.prompt_yes_no(
                    f"Remove '{finding.token}'?",
                    default=lemonade_installed,
                ):
                    tokens_to_remove.append(finding.token)
            elif finding.severity == "invalid":
                ui.warn(f"{finding.token}: {finding.explanation}")
                if ui.prompt_yes_no(
                    f"Remove '{finding.token}'?", default=True,
                ):
                    tokens_to_remove.append(finding.token)
        print()

    # Incorporate IOMMU removals into the proposed cmdline.
    if tokens_to_remove:
        remove_set = set(tokens_to_remove)
        patched = [
            t for t in parse_cmdline_tokens(result.new_cmdline)
            if t not in remove_set
        ]
        result = GrubMergeResult(
            old_cmdline=result.old_cmdline,
            new_cmdline=" ".join(patched),
            added=result.added,
            removed=result.removed + tokens_to_remove,
            replaced=result.replaced,
            notes=result.notes,
        )

    # -- Final summary and confirm ---------------------------------------------

    if not result.changed:
        ui.info("Kernel parameters are already correct. Nothing to do.")
        ui.pause()
        return False

    print(f"Proposed:\n  {result.new_cmdline}\n")
    if result.added:
        print(f"  Added:    {', '.join(result.added)}")
    if result.removed:
        print(f"  Removed:  {', '.join(result.removed)}")
    if result.replaced:
        print("  Replaced:")
        for old, new in result.replaced:
            print(f"    {old}  →  {new}")
    print()

    if not ui.prompt_yes_no("Apply this change?", default=False):
        ui.info("No changes made.")
        return False

    new_text = rewrite_grub_text(current_text, result.new_cmdline)

    backup = utils.backup_file(GRUB_DEFAULT_PATH, tool_root)
    if backup is None:
        ui.error("Unable to create backup — aborting.")
        return False
    ui.info(f"Backup: {backup}")

    if not utils.sudo_write_file(GRUB_DEFAULT_PATH, new_text):
        ui.error("sudo tee failed. GRUB not modified.")
        return False

    ui.info("Updated /etc/default/grub. Running update-grub…")
    rc = utils.run_interactive(["sudo", "update-grub"])
    if rc != 0:
        ui.error(
            f"update-grub exited with {rc}. "
            f"Your backup is at {backup} — restore it if needed."
        )
        return False

    ui.info("Kernel parameter change applied. A reboot is required to take effect.")
    ui.pause()
    return True


# -- Headless setup -----------------------------------------------------------


def configure_headless(cfg: dict) -> bool:
    """Apply the headless-conversion steps from the spec."""
    if cfg.get("host", {}).get("mode") != "headless":
        ui.warn("Tool mode is 'desktop' — skip this option, or change mode in Settings.")
        ui.pause()
        return False

    ui.section("Headless Setup")

    if not detect.sshd_running():
        ui.error(
            "SSH service does not appear to be active. Do NOT disable the "
            "desktop without working SSH — you will lose access to the machine."
        )
        ui.pause()
        return False

    print(
        "This converts the machine to a headless, multi-user target:\n"
        "  - systemctl set-default multi-user.target\n"
        "  - systemctl disable gdm\n\n"
        "RAM savings are under 1 GB on a 128 GB system — this is primarily\n"
        "useful for reducing attack surface, not for performance.\n\n"
        "Reversal: systemctl set-default graphical.target\n"
    )
    if not ui.prompt_yes_no("Proceed with the core conversion?", default=False):
        return False

    try:
        utils.run_sudo(["systemctl", "set-default", "multi-user.target"], capture=False)
        utils.run_sudo(["systemctl", "disable", "gdm"], capture=False, check=False)
    except utils.CommandError as exc:
        ui.error(str(exc))
        return False

    remove_snap = ui.prompt_yes_no(
        "Also remove snap packages and the GNOME desktop? (aggressive)", default=False
    )
    if remove_snap:
        ui.info(
            "Snap/GNOME removal is destructive and distro-specific. "
            "Refer to docs/operations.md rather than automating blindly — the "
            "tool intentionally does not perform this step on your behalf."
        )

    disable_extras = ui.prompt_yes_no(
        "Disable bluetooth and cups?", default=False
    )
    if disable_extras:
        for unit in ("bluetooth", "cups"):
            utils.run_sudo(["systemctl", "disable", unit], capture=False, check=False)

    ui.info("Headless conversion applied. A reboot (or full logout) is recommended.")
    ui.pause()
    return True


# -- Directory structure ------------------------------------------------------


def _is_under_home(path: Path) -> bool:
    """True when *path* resolves to somewhere under the user's home directory."""
    try:
        path.resolve().relative_to(Path.home().resolve())
        return True
    except ValueError:
        return False


def _group_exists(name: str) -> bool:
    """True when a UNIX group with *name* exists on this system."""
    try:
        utils.run(["getent", "group", name], capture=True, check=True)
        return True
    except utils.CommandError:
        return False


def _setup_shared_group(group: str, root: Path, subdirs: list[str]) -> bool:
    """Create group, add user, create dirs with setgid. Returns True on success."""
    user = utils.current_user()

    if not _group_exists(group):
        ui.info(f"Creating group '{group}'...")
        try:
            utils.run_sudo(["groupadd", group], capture=False)
        except utils.CommandError as exc:
            ui.error(f"Failed to create group '{group}': {exc}")
            return False

    if not detect.user_in_group(group, user):
        ui.info(f"Adding {user} to group '{group}'...")
        try:
            utils.run_sudo(["usermod", "-aG", group, user], capture=False)
        except utils.CommandError as exc:
            ui.error(f"Failed to add {user} to '{group}': {exc}")
            return False

    all_dirs = [str(root)] + [str(root / s) for s in subdirs]
    try:
        utils.run_sudo(["mkdir", "-p", *all_dirs], capture=False)
        utils.run_sudo(["chown", f"{user}:{group}", *all_dirs], capture=False)
        utils.run_sudo(["chmod", "2775", *all_dirs], capture=False)
    except utils.CommandError as exc:
        ui.error(f"Failed to set up directory permissions: {exc}")
        return False

    return True


def create_directories(cfg: dict) -> bool:
    """Create the infrastructure directory tree from the user's config."""
    root = utils.expand_path(cfg["host"]["infra_root"])
    subdirs = ["core", "models", "data"]
    needs_sudo = not _is_under_home(root)
    group = cfg["host"].get("group", "ai-stack")

    ui.section("Directory Structure")
    print(f"Root: {root}")
    for sub in subdirs:
        print(f"  will ensure: {root / sub}")
    if needs_sudo:
        print(f"\n  Path is outside $HOME — will use sudo with group '{group}'.")
        print(f"  Directories will be owned by {utils.current_user()}:{group}")
        print("  with setgid (2775) so new files inherit the group.")
    print()

    if not ui.prompt_yes_no("Create directories?", default=True):
        return False

    if needs_sudo:
        if not _setup_shared_group(group, root, subdirs):
            return False
    else:
        try:
            root.mkdir(parents=True, exist_ok=True)
            for sub in subdirs:
                (root / sub).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            ui.error(f"Failed to create directories: {exc}")
            return False

    _write_layout_readme(root, cfg)
    ui.info(f"Infrastructure directories ready under {root}.")
    if needs_sudo and not detect.user_in_group(group):
        ui.warn("Log out and back in for group membership to take effect.")
    ui.pause()
    return True


def _write_layout_readme(root: Path, cfg: dict) -> None:
    readme = root / "README.md"
    if readme.exists():
        return
    readme.write_text(
        "# AI Stack\n\n"
        "Directory layout created by ms-s1-max-setup:\n\n"
        "- `core/`   — core infrastructure compose files\n"
        "- `models/` — shared model storage (mounted into services)\n"
        "- `data/`   — persistent service data\n\n"
        f"Mode: {cfg['host']['mode']}\n",
        encoding="utf-8",
    )


# -- User groups --------------------------------------------------------------


def add_user_groups() -> bool:
    """Ensure the current user is in docker, render, and video groups."""
    want = ["docker", "render", "video"]
    missing = [g for g in want if not detect.user_in_group(g)]

    ui.section("User Groups")
    user = utils.current_user()
    print(f"User: {user}")
    if not missing:
        ui.info(f"{user} is already in: {', '.join(want)}")
        ui.pause()
        return False

    print(f"Missing groups: {', '.join(missing)}")
    if not ui.prompt_yes_no(
        f"Add {user} to {', '.join(missing)}?", default=True
    ):
        return False

    for group in missing:
        try:
            utils.run_sudo(["usermod", "-aG", group, user], capture=False)
        except utils.CommandError as exc:
            ui.error(f"Failed to add {user} to {group}: {exc}")
            return False

    ui.info("Group membership updated. Log out and back in for changes to take effect.")
    ui.pause()
    return True
