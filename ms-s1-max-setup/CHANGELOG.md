# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Deprecated
- `../docs/service-research.md` — initial install-source / port-table
  research doc. Its findings are now baked into the current service
  templates and this changelog; the file itself is no longer maintained.

## [0.3.1] — 2026-04-22

### Added
- **Distrobox is now an installable service** (Services → Infrastructure
  → Distrobox). Template at `templates/native/distrobox.toml` installs
  `distrobox` and `podman` via apt, matching the Docker template's
  pattern.
- **`--volume HOST:CONTAINER` host-dir pre-create.** Before running
  `distrobox create`, `_install_distrobox` now `mkdir -p`'s each
  host-side volume source. Without this, podman auto-creates missing
  host paths as root, which would later block the user from dropping
  files into the mount without sudo.

### Changed
- **ComfyUI now bind-mounts `{infra_root}/models/comfyui/` over the
  container's default `/opt/ComfyUI/models` directory.** ComfyUI reads
  models from its own default path — no `extra_model_paths.yaml`
  indirection, no `set_extra_paths.sh` call. Per-service subdir
  convention (`{infra_root}/models/<service>/`) lets each AI service
  own its own directory layout rather than forcing every future service
  into one shared schema.
- **`post_install_notes` now substitute template placeholders.** Every
  service template's notes are rendered via the shared template
  context (`{port}`, `{infra_root}`, `{home}`, etc.) before printing.
  Fixes every docker-compose template's notes, which previously
  printed `http://localhost:{port}/` literally.

### Fixed
- **Distrobox-backed service installs auto-handle missing prereqs.**
  Previously, installing a distrobox-backed service (e.g. ComfyUI) when
  `distrobox` was missing from `PATH` raised an unhandled
  `FileNotFoundError` from `subprocess` and aborted the entire setup
  tool. The installer now detects missing prereqs (`distrobox` and a
  container runtime — podman or docker) and prompts to install them
  inline via the same apt steps the standalone Distrobox service uses.
  Declining returns cleanly to the menu with a manual-install hint.

## [0.3.0] — 2026-04-21

### Changed
- **Kernel params no longer auto-add `amd_iommu=off`.** Setting it
  disables IOMMU, which the AMDXDNA NPU driver needs for Lemonade hybrid
  inference and FastFlowLM — the ~6% GPU bandwidth gain isn't worth losing
  the NPU entirely. If `amd_iommu=off` is found in an existing GRUB
  cmdline (e.g. written by an earlier version of this tool), the merger
  now flags it for removal with a clear note explaining the NPU tradeoff.
- **`iommu=pt` is now preserved** (previously the merger replaced it with
  `amd_iommu=off`). Passthrough keeps IOMMU on with low overhead, which
  is fine for NPU.
- **`amd_iommu=on` is preserved** — explicit user choice, doesn't disable
  IOMMU.
- **Menus clear the screen before redrawing.** `ui.clear_screen()` emits
  ANSI erase-display + cursor-home; silently no-ops when stdout isn't a
  TTY so piped output stays clean.
- **First-run onboarding removed both prompts.** The tool now writes
  default config/state and shows a one-screen welcome that tells the user
  where to change the infra root and mode later. Host → Mode (new) and
  Settings → Change infra root are the discoverable paths.
- **`Settings → Change infra root` now validates input** — rejects empty
  values, shell-metacharacters, and paths outside `$HOME`.
- **Kernel Parameters readings** now surface Ubuntu version with an
  upgrade recommendation: on pre-26.04 Ubuntu, suggests
  `sudo do-release-upgrade` when 26.04 LTS is available (2026-04-23) as
  the preferred path to kernel 7.0 + in-tree AMDXDNA; on 26.04+ marks the
  release as fully supported.
- **Mode is now a Host menu item (#5)** instead of a Settings item. The
  Settings Mode entry was removed — one place to change it is enough and
  Host is where it belongs contextually.
- Flows that produce output (`configure_kernel_params` success,
  `configure_headless`, `create_directories`, `add_user_groups`,
  `install_service` post-install notes) now `ui.pause()` before returning
  so the next menu render doesn't wipe what the user just read.

### Added
- `detect.ubuntu_upgrade_recommendation()` and
  `detect.ubuntu_is_fully_supported()` helpers driving the new readings.
- `ui.prompt_dir_path()` with shell-metachar and home-prefix validation.
- `ui.clear_screen()` helper.
- `docs/fastflowlm.md` — reference doc for the NPU runtime: what it is,
  requirements (kernel 7.0+, in-tree AMDXDNA, linux-firmware 20260221+,
  IOMMU enabled), relationship to Lemonade, install order, and a note on
  licensing (proprietary NPU kernels, free under $10M revenue).
- Lemonade post-install notes now point at `docs/fastflowlm.md` for the
  NPU story instead of paraphrasing it inline.

### Removed
- `amd_iommu=off` as a target kernel param (see *Changed* for the full
  reasoning).
- First-run infra-root and headless/desktop prompts (both became Host /
  Settings menu items).
- Settings → "Change headless/desktop mode" (moved to Host → Mode).

### Tests
- GRUB parser tests updated: 32 tests, all pass. Three new tests cover
  `amd_iommu=off` removal with NPU note, `amd_iommu=on` preservation, and
  `iommu=pt` preservation. Two roundtrip tests verify full-file rewrite
  against realistic inputs.

## [0.2.0] — 2026-04-21

### Added
- **New native-install template schema.** `native.steps` is now an array of
  tables (`[[native.steps]]`), where each step is either `{ cmd = [...] }`
  (argv, run via `subprocess.run` with no shell) or
  `{ write_file = "...", content = "...", sudo = true|false }` (content
  piped to `sudo tee` or written directly with pathlib). Removes the
  fragility of embedding `bash -c "..."` shell snippets inside TOML strings.
- Substitution context for native steps gained `{architecture}` (from
  `dpkg --print-architecture`) and `{ubuntu_codename}` (from
  `/etc/os-release`'s `VERSION_CODENAME`). Templates can now build apt
  sources lines without shell interpolation.
- `detect.ubuntu_codename()` and `detect.dpkg_architecture()` helpers.

### Changed
- **Lemonade Server is now installed for real.** Template was rewritten
  to use the official PPA (`ppa:lemonade-team/stable`) with three clean
  argv steps. The 0.1.x template printed echo instructions and then falsely
  marked the service as installed — that lie is gone. Post-install notes
  include FastFlowLM guidance (NPU support, separate project, different
  kernel requirements, user must install it themselves for now).
- **Docker template decomposed into clean argv + write_file.** No more
  `bash -c` with `$(...)` subshells and nested quote escaping. The apt
  sources line is built from `{architecture}` and `{ubuntu_codename}` in
  Python, then written directly via `write_file` + `sudo tee`.
- **Tailscale template now uses the official apt repo** instead of
  piping `curl | sh`. Two argv curls download the keyring and
  sources.list directly to their final paths, then `apt-get install`.
  Matches the "manual install" recipe on `pkgs.tailscale.com`. Updates
  flow through `apt upgrade` alongside everything else.
- **ComfyUI template image tag confirmed** as
  `docker.io/kyuz0/amd-strix-halo-comfyui:latest` (from the dedicated
  `kyuz0/amd-strix-halo-comfyui-toolboxes` repo — *not* the main
  `amd-strix-halo-toolboxes` repo). `distrobox create` flags updated to
  include `--group-add=video --group-add=render --security-opt=seccomp=unconfined`
  per the maintainer's README.
- **Cockpit template migrated** to the new `[[native.steps]]` schema. No
  behavior change.
- **BIOS Check removed as a standalone Host-menu item.** Its live
  readings (RAM, kernel version, linux-firmware version) now render at
  the top of the Kernel Parameters flow where they inform the diff the
  user is about to approve. The static BIOS recommendations (UMA
  framebuffer, IOMMU, Resizable BAR, Power Mode) stay in the docs — the
  tool can't modify BIOS so it doesn't pretend to offer a menu for them.
- Host menu items renumbered: 1. Kernel Parameters, 2. Headless Setup,
  3. Directory Structure, 4. User Groups.
- Spec §5 updated to match the new Host menu and the Kernel Parameters
  system-readings preamble.

### Removed
- `host.show_bios_check()` (function deleted — readings moved into
  `configure_kernel_params`).
- All `echo`-placeholder "install steps" from `lemonade.toml` (replaced
  with a real install) — the pattern of pretending to install while
  actually doing nothing is gone from the codebase.

## [0.1.2] — 2026-04-20

### Changed
- **Backup location redesigned.** Timestamped backups of files the tool
  modifies now live at `<tool_root>/backups/<relative-source-path>.bak.TIMESTAMP`
  instead of sitting alongside the source file. Rationale: keeping them
  inside the tool directory preserves the self-contained principle (delete
  the tool dir, backups go with it), avoids leaving artifacts under `/etc/`,
  and means the backup write itself never requires sudo.
- `utils.backup_file(path, tool_root)` now takes the tool root as its second
  argument. The `use_sudo` flag added in 0.1.1 was removed — unnecessary now
  that the destination is user-owned.
- `compose.install_compose_service` signature gained `tool_root` so it can
  forward it to `utils.backup_file`.
- Spec §7 updated to describe the new backup location so the code and spec
  agree.
- `.gitignore` now ignores `backups/` (removed the stale `*.bak.*` pattern).

### Fixed
- `configure_kernel_params` no longer crashes with `PermissionError` when
  backing up `/etc/default/grub` — the backup now goes into a user-owned
  path under `<tool_root>/backups/etc/default/`.

## [0.1.1] — 2026-04-20

### Fixed
- Initial (incorrect) attempt at the above permission bug, via `sudo cp`
  alongside the source. Superseded by 0.1.2 — the backup location itself
  was wrong.

## [0.1.0] — 2026-04-20

### Added
- Entry point `setup.py` with argparse flags `--no-color`, `--reset-state`, `--version`.
- Main menu loop with five submenus (Quick Setup, Host, Services, Status, Settings)
  and first-run onboarding that writes `config.toml` / `state.toml`.
- `lib/utils.py` — subprocess wrappers, timestamped file backups, ISO 8601 helpers,
  TTY detection, path expansion.
- `lib/config.py` — TOML reader (stdlib `tomllib`) and focused TOML writer covering
  the subset needed for config/state; helpers for `mark_installed`,
  `mark_host_done`, `set_reboot_pending`, `set_port_override`, `reset_state`.
- `lib/detect.py` — kernel version, linux-firmware version, Ubuntu `VERSION_ID`,
  total RAM (proxy for BIOS UMA), TCP port-in-use via `ss`, user group
  membership, Docker / systemd / distrobox runtime probes, known-issue scan
  (bad firmware, old kernel).
- `lib/host.py` — pure-functional GRUB merge logic honoring the spec's rules
  (legacy `iommu=pt` → `amd_iommu=off`, drop `amdgpu.gttsize` and
  `ttm.page_pool_size`, preserve existing `ttm.pages_limit` ≥ 32505856, keep
  unknown user params untouched); GRUB file extraction and rewrite; BIOS
  advisory screen; headless conversion with SSH-preflight check; directory
  creation; user group add.
- `lib/services.py` — TOML template loader with schema validation, menu-entry
  builder, live detection that supplements `state.toml`, install dispatch
  across docker-compose / native / distrobox with port-collision prompting.
- `lib/compose.py` — per-service compose directory writer, `{port}` /
  `{infra_root}` substitution, `docker compose pull && up -d`, backup of any
  pre-existing compose file.
- `lib/ui.py` — ANSI color layer with `--no-color` and TTY auto-detect, menu
  rendering with grouped sections, prompts (text / choice / yes-no / port),
  status badges.
- `tests/test_grub.py` — 30 tests covering token parsing, cmdline extraction,
  every merge rule in the spec (clean file, legacy params, already-correct,
  unknown-user-params, empty cmdline, multiple spaces, ttm bounds, amd_iommu
  normalization), and file-level rewrite (replace, append, newline handling,
  quote escaping, realistic roundtrip).
- Project files: `README.md`, `CHANGELOG.md`, `.gitignore`.

- Service templates for all 10 services listed in the spec:
  - **Infrastructure**: `docker`, `tailscale` (native); `traefik`, `portainer`
    (docker-compose).
  - **AI / Inference**: `lemonade` (native); `comfyui` (distrobox, kyuz0 image).
  - **Knowledge & Automation**: `anythingllm`, `n8n` (docker-compose).
  - **Monitoring & Management**: `netdata` (docker-compose); `cockpit` (native).
- Research doc at `../docs/service-research.md` recording install bases, the
  verified port table used, and two items flagged `NEEDS ON-DEVICE
  VERIFICATION` (Lemonade installer URL, kyuz0 image tag).
