# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Release packaging.** `scripts/package.sh` builds clean
  `strix-halo-setup-<version>.zip`/`.tar.gz` artifacts (tool only — no research,
  docs, tests, or runtime state), and a `Release` GitHub Actions workflow runs
  the test suite, verifies the pushed tag matches `TOOL_VERSION`, and publishes
  those artifacts to a GitHub Release on every `v*` tag.

## [0.16.0] — 2026-06-08

### Changed
- **Rebranded to "Strix Halo Setup Tool"** ahead of the public GitHub release
  (`strix-halo-setup-stuff`). The tool directory is now `strix-halo-setup/`
  (was `ms-s1-max-setup/`), and the CLI `prog`, `--version` string, menu
  header, first-run welcome, session-log header, and `config.toml`/`state.toml`
  comment headers all read "Strix Halo Setup Tool" / `strix-halo-setup`. The
  tool still targets AMD Strix Halo (`gfx1151`) and remains primarily designed
  for and tested on the Minisforum MS-S1 MAX — hardware references to the
  MS-S1 MAX are unchanged. Test fixtures (`tests/`), `.gitignore`, and the
  AnythingLLM removal script were updated to the new directory name. Dated
  documents under `research/` and `docs/archive/` keep the old name as a
  historical record.

## [0.15.0] — 2026-06-08

### Added
- **MIT `LICENSE`** at the repository root.
- **Root `README.md`** for the repository landing page, moved up from
  `ms-s1-max-setup/README.md` and updated to reflect the current repo layout
  (tests/docs/research live at the root) and usage path.
- **Volume backup on compose update.** `update_compose_service` now offers to
  back up a service's named Docker volumes (`tar.gz` under
  `backups/volumes/<service>/`) before pulling — showing the on-disk size
  first and offering to remove the backup afterwards to reclaim space.
  Containers are stopped for a consistent snapshot and restarted if the pull
  or backup fails. New helpers: `_list_project_volumes`, `_get_volume_size`,
  `_backup_volumes`, `_offer_volume_backup`, `_format_size`.
- `scripts/link-textgen-models.sh` — standalone script to retroactively
  symlink an existing TextGen install's models directory to shared storage.
  Moves existing models (no-clobber), idempotent if already linked.

### Changed
- **Open WebUI template stripped to upstream defaults.** Removed all
  hardcoded environment variables (`WEBUI_AUTH`, `WEBUI_SECRET_KEY`,
  `ENABLE_SIGNUP`, `DEFAULT_USER_ROLE`, `RAG_EMBEDDING_ENGINE`,
  `OLLAMA_BASE_URL`, `ENABLE_AUTOCOMPLETE_GENERATION`) and all four
  `[[config_options]]` entries. OpenWebUI now manages its own auth,
  signup, secret key, embedding engine, and backend discovery. Port
  remains the only user-facing config option.
- **TextGen templates reworked to work with upstream installer design.**
  Both `textgen-full` and `textgen-gguf` now clone/extract TextGen at
  `~/ai-stack/textgen/` (flat, no nested `textgen/textgen/` subdirectory),
  delegate first-run setup to TextGen's own `start_linux.sh`, and write
  `CMD_FLAGS.txt` for persistent config.
- **TextGen Full** gains two interactive config options: **ROCm environment
  tuning** (gfx1151 stability vars) and **native gfx1151 PyTorch wheels**
  (auto-replaces generic ROCm wheels after first run). Both opt-in, both
  self-healing on update.
- **TextGen GGUF** renamed from "GGUF-only (Vulkan)" to "Portable (Vulkan)"
  with simplified install — no custom launcher, user runs `start_linux.sh`
  directly.
- Model storage linking now shows an interactive **`optional` prompt**
  during install for both TextGen variants, matching Lemonade's behavior.
  Previously the symlink step ran silently (or was silently skipped).
- Config screen hint text clarified: `[Enter] confirm` replaces bare
  `[d]efaults` label.
- `requires_var` skip no longer emits a log line — reduces noise for
  optional steps that are expected to be absent.

### Deprecated
- `../docs/service-research.md` — initial install-source / port-table
  research doc. Its findings are now baked into the current service
  templates.

### Removed
- **Repository prepared for public release.** Removed `docs/archive/archive.7z`
  and the now-dead `.claudeignore`; untracked `.claude/settings.local.json`
  (per-machine Claude Code settings) and added it to `.gitignore`.

### Fixed
- **Redeploy no longer asks to remove data volumes.** The confirmation
  message promises volumes are preserved; now the uninstall subroutine
  skips the volume-removal prompt during redeploy (via
  `preserve_volumes` flag).

## [0.14.0] — 2026-05-03

### Added
- **Interactive config screen for service templates.** Templates can now
  declare `[[config_options]]` entries with four types: `text`, `bool`,
  `choice`, and `port`. Before install, a numbered config screen shows
  port as item #1 (synthesized from `default_port`) followed by declared
  options. Users enter `d`/Enter (accept defaults), `a` (prompt all), or
  concatenated digits (e.g. `"135"`) to change specific items. Values
  persist in `config.toml` under `[service_config.<name>]` and flow into
  compose body and native steps via `{config_<key>}` placeholders. On
  redeploy, saved values become the new defaults.
- **`ConfigOption` dataclass** in `services.py`: `key`, `label`, `type`,
  `default`, `choices` (for choice type), `true_value`/`false_value`
  (for bool rendering in Docker env vars).
- **`_ConfigItem` dataclass** (internal): unified display model for the
  config screen, combining the synthesized port entry with declared config
  options.
- **Config screen functions** in `services.py`:
  `_parse_config_option()`, `_build_config_items()`,
  `_display_config_screen()`, `_parse_selector()`, `_prompt_for_item()`,
  `_finalize_config()`, `_check_port_collisions()`,
  `_run_config_screen()`.
- **`save_service_config()` and `load_service_config()`** in `config.py`
  — persist and retrieve config option values under
  `[service_config.<name>]` in `config.toml`.
- **`[service_config]` in default_config()** — new top-level config
  table for per-service config option values.
- **TOML writer subtable support.** `_write_toml()` now handles one
  level of sub-tables (e.g. `[service_config.open-webui]`). Raises
  `ValueError` if nesting exceeds two levels.
- **`_deep_merge()` dict-of-dicts support.** Correctly merges
  `service_config` sub-tables without flattening or overwriting sibling
  entries.
- **`config_rendered` parameter** on `install_compose_service()` and
  `_install_native()` — carries rendered config values into the compose
  body and native step substitution context.
- **`{config_<key>}` placeholders** in compose body and native step
  templates — resolved from user-configured values.
- **`__auto__` sentinel** for config option defaults — triggers
  `socket.gethostname()` for text-type options (used by Netdata hostname).
- **Bool rendering flexibility** — `true_value`/`false_value` on
  `ConfigOption` lets template authors control Docker env var format
  (e.g. `True`/`False` vs `true`/`false` vs `yes`/`no`).
- **47 unit tests** in `tests/test_config_system.py` covering
  `_parse_config_option` validation, `_parse_selector` input parsing,
  `_build_config_items` (port synthesis, saved values, bool coercion,
  `__auto__`), `_finalize_config` (port extraction, bool rendering),
  `_write_toml` subtable roundtrip, `_deep_merge` dict-of-dicts,
  persistence round-trip, and template load validation.

### Changed
- **Open WebUI template** gained 4 config options: `signup` (bool),
  `default_role` (choice: pending/user/admin), `autocomplete` (bool),
  `rag_engine` (choice: ollama/openai). Compose body updated with
  `{config_*}` placeholders.
- **n8n template** gained 3 config options: `protocol` (choice:
  http/https), `hostname` (text, default localhost), `timezone` (text,
  default UTC). Post-install notes show configured values.
- **Traefik template** gained 2 config options: `http_port` (port,
  default 80), `https_port` (port, default 443). Removed from
  `required_ports` — collision detection now handled by the config
  screen with prompts for alternatives instead of hard-failing.
- **Netdata template** gained 1 config option: `hostname` (text,
  default `__auto__`). Compose body updated.
- **TextGen templates** (full and gguf) gained 1 config option:
  `api_port` (port, default 5000). Removed `api_port` from `[vars]`
  and `required_ports`. References updated from `{api_port}` to
  `{config_api_port}`.
- **`install_service()`** now runs `_run_config_screen()` instead of
  `_resolve_port()`, and calls `save_service_config()` after successful
  install.
- **`_template_ctx()`** signature gained `config_values` keyword
  parameter — merges config values with `config_` prefix into the
  substitution context.
- **Log line moved to menu subheader** — `ui.info(f"Logging to ...")`
  replaced with inline text in the menu subheader string so it survives
  `clear_screen()`.

### Tests
- 96 tests total (49 GRUB + 47 config system), all pass.

## [0.13.1] — 2026-05-02

### Added
- **Template variant grouping** — templates can declare `variant_of`,
  `variant_label`, and `variant_description` to appear as a single menu
  entry with a sub-choice prompt. Eliminates duplicate entries for
  services that offer multiple install modes (e.g., TextGen Full vs GGUF).
- `services.select_service()` — resolves a menu key to a template,
  presenting a variant sub-menu when the key maps to a variant group.

### Changed
- **TextGen templates** now use the variant system: one "TextGen" menu
  entry with a "Choose variant" sub-menu (Full ROCm vs GGUF-only Vulkan)
  instead of two separate entries.
- `setup.py` uses `select_service()` instead of `by_index()` for service
  selection.

## [0.13.0] — 2026-05-02

### Added
- **TextGen (GGUF) service template.** Portable Vulkan build for
  GGUF/llama.cpp models. Downloads the pre-built portable release from
  GitHub (v4.6.2), writes CMD_FLAGS.txt with `--no-mmap --api --listen`,
  and generates a minimal launcher that delegates to TextGen's own
  `start_linux.sh`. No ROCm, no PyTorch, no custom venv — Vulkan RADV
  provides native gfx1151 support. Menu index 20.
- **TextGen (Full) service template.** Full install with Transformers,
  training, and llama.cpp via ROCm. Clones the repo and lets TextGen's
  own `one_click.py` handle Miniforge, conda, PyTorch, and dependencies
  on first run (user selects GPU interactively). Launcher sets ROCm env
  vars (`HSA_ENABLE_SDMA=0`, `HIP_VISIBLE_DEVICES=0`,
  `PYTORCH_TUNABLEOP_ENABLED=0`, `PYTORCH_HIP_ALLOC_CONF`) and delegates
  to `start_linux.sh`. Update via `git pull` (one_click.py handles deps).
  Menu index 21.
- **ROCm gfx1151 env var audit.** Cross-service audit at
  `research/rocm-gfx1151-env-var-audit.md` documenting which env vars
  are runtime-level (affect all ROCm apps) vs app-specific, identifying
  cargo-cult candidates (`HSA_USE_SVM=0`), and tracking gaps between
  templates.
- **TextGen research docs.** Installer architecture analysis, portable vs
  full requirements comparison, backend availability matrix, Vulkan vs
  ROCm evaluation for gfx1151, CMD_FLAGS.txt mechanism, and rework plan.

### Changed
- **TextGen templates reworked to work WITH TextGen's design.** The old
  template bypassed the official installer entirely (custom venv,
  experimental ROCm wheels, manual requirements, torchao hack). The new
  templates use TextGen's own launch scripts, installer, and CMD_FLAGS.txt
  mechanism. Two templates replace one: GGUF-only (Vulkan) for users who
  just need llama.cpp inference, and Full for users who need Transformers,
  training, or multiple backends.
- **ComfyUI uninstall steps improved.** User data (models, outputs,
  workflows, custom nodes) is now preserved by moving it out of the clone
  before removal. Optional prompts offer to delete user data and snapshots
  separately. Install directory is cleaned up with `rmdir` only if empty.

### Removed
- **Old textgen service template** (`textgen.toml`). Replaced by
  `textgen-gguf.toml` and `textgen-full.toml`.

## [0.12.0] — 2026-04-28

### Added
- **Open WebUI service template.** Docker Compose template for Open WebUI,
  a self-hosted AI chat platform with RAG, tools, and multi-provider support.
  Standalone deployment (no bundled Ollama) — connects to host LLM backends
  via `host.docker.internal`. Memory-optimized defaults: embeddings offloaded
  to Ollama, autocomplete generation disabled. Post-install notes cover
  connecting to Lemonade Server, textgen, and Ollama, plus secret key
  management and version pinning.

## [0.11.0] — 2026-04-28

### Added
- **textgen service template.** Native install template for oobabooga/textgen
  (formerly text-generation-webui) with gfx1151 ROCm configuration. Same
  pattern as ComfyUI: uv venv with Python 3.13, PyTorch from AMD gfx1151
  wheel index, two-step install to prevent CUDA wheel contamination,
  `torchao` removal (crashes on ROCm), launch script with HSA/HIP env vars,
  `CMD_FLAGS.txt` with `--api --listen`. Ports 7860 (Gradio UI) + 5000
  (OpenAI-compatible API), both checked for conflicts before install.
  Offers `models_dir` symlink when configured. Includes update and
  uninstall flows.

## [0.10.4] — 2026-04-27

### Fixed
- **ComfyUI template: pip installs CUDA torch instead of AMD ROCm torch.**
  `--extra-index-url https://pypi.org/simple/` caused pip to see PyPI's
  torch 2.11.0 (CUDA-only) as a higher version than AMD's
  torch 2.10.0+rocm7.12.0 and install the wrong wheel. Split the single
  pip install step into a two-step pattern: first `--no-deps --index-url`
  from AMD's index only (pins the ROCm wheels), then a normal install with
  both indexes to fill in transitive deps without replacing torch.

### Changed
- **Updated brief: two-step PyTorch install documentation.** The
  `--extra-index-url` section in `docs/comfyui/updated-brief.md` now
  documents the two-step pattern and explains why a single
  `--extra-index-url` doesn't work (pip version ordering ignores local
  version suffixes like `+rocm7.12.0`).

## [0.10.3] — 2026-04-27

### Fixed
- **ComfyUI template: mkdir creates venv directory before uv.** Step 4
  created `python_embeded/wheels/` via `mkdir -p`, which created the
  parent directory as a side effect. `uv venv` then refused because the
  directory existed but wasn't a venv. Moved `wheels/` creation to a
  separate step after the venv is created.

## [0.10.2] — 2026-04-27

### Changed
- **ComfyUI launch script: env var updates.** Based on bkpaine1's
  `comfyui-amd.sh` (93 ML experiments on gfx1151):
  - Added `unset HSA_OVERRIDE_GFX_VERSION` — clears stale env from older
    guides that can cause silent correctness issues with native wheels.
  - Added `HSA_USE_SVM=0` — prevents memory crashes on unified memory APUs.
  - Added `backend:native,` prefix to `PYTORCH_HIP_ALLOC_CONF` — explicitly
    selects PyTorch's native HIP memory allocator.
  - Removed `MIOPEN_USER_DB_PATH` — was set to its default value (no-op).
  templates and this changelog; the file itself is no longer maintained.

## [0.10.1] — 2026-04-27

### Fixed
- **ComfyUI template: `uv venv` missing pip.** Added `--seed` flag to
  `uv venv` so pip is installed in the venv. ComfyUI-Manager requires pip
  at startup regardless of `use_uv` config — without it, Manager crashes
  with "No module named pip".
- **ComfyUI template: PyTorch install fails on transitive deps.** Added
  `--extra-index-url https://pypi.org/simple/` to the torch install step.
  AMD's gfx1151 index only hosts torch/torchvision/torchaudio — transitive
  deps like `filelock`, `pillow`, `sympy` must come from PyPI.

### Changed
- **ComfyUI template: portable-mirror directory layout.** Rewrote the
  template to mirror the Windows ComfyUI-portable structure:
  - Root default changed from `~/comfyui` to `~/ai-stack/comfyui-halo`.
  - Venv moved from `venvs/comfyui/` to `python_embeded/` (matching
    portable's embedded Python directory).
  - Wheel cache at `python_embeded/wheels/`.
  - Models, output, input stay in-tree under `ComfyUI/` (no symlinks).
  - Separate `env-vars.sh` removed — env vars are inline in
    `run_amd_gpu.sh`.
  - Launch script moved from `~/.local/bin/start-comfyui` to
    `run_amd_gpu.sh` at the install root.
  - Added `update/update_comfyui.sh` for standalone updates.
- **ComfyUI template: removed `detect_cmd`.** The old `start-comfyui` was
  on PATH; the new `run_amd_gpu.sh` is not. Detection now relies on
  state tracking only.

## [0.10.0] — 2026-04-26

### Added
- **`[paths]` config table.** Replaced `host.infra_root` with
  `paths.compose_dir` (default `~/ai-stack/core`) and `paths.models_dir`
  (optional, empty by default). Automatic one-time migration: existing
  `host.infra_root` is converted to `paths.compose_dir =
  "{old_root}/core"` on first load and saved transparently.
- **`models_dir` /home/ validation.** When configuring `models_dir` via
  Settings or the directory setup flow, paths under `/home/` are rejected
  with a hard block — systemd services with `ProtectHome=yes` (e.g.
  Lemonade) cannot see `/home/` and the service breaks.
- **Lemonade auto-start and model directory config.** The Lemonade
  template now auto-enables and starts the service on install (with a
  `skip_if` guard for reinstalls). Two new `requires_var = "models_dir"`
  steps configure `extra_models_dir` and restart the service if it was
  already running — skipped when `models_dir` is not set.
- **Docker render/video group handling.** `compose.ensure_docker()` now
  adds the current user to `render` and `video` groups alongside `docker`
  (needed for GPU passthrough in containers). Shows a combined logout
  warning listing all groups added.
- **FastFlowLM Lemonade restart guard.** The FastFlowLM template's
  optional Lemonade restart step now has a `skip_if` guard that checks
  whether `lemonade-server.service` exists, replacing the manual "(Skip
  if Lemonade is not installed.)" prompt text.
- **Traefik `required_ports` pre-check.** New `required_ports = [80,
  443]` field on the Traefik template. `install_service()` checks port
  availability before install (skipped during redeploy) and reports which
  process holds each blocked port.
- **`required_ports` template field.** `ServiceTemplate` dataclass gained
  `required_ports: list[int]`. Any template can declare ports that must be
  free before install proceeds.
- **`requires_var` native step modifier.** A step with `requires_var =
  "key"` is silently skipped when the named template variable is empty or
  falsy. Checked before `skip_if` and `optional`.
- **ComfyUI dynamic `gc_threshold`.** The ComfyUI template now uses
  `{gc_threshold}` (0.9 for ≥128 GB RAM, 0.8 otherwise) instead of the
  hardcoded 0.8.
- **AnythingLLM outputs bind mount.** The `outputs` directory is now a
  host bind mount (`~/ai-stack/anythingllm/outputs/`) instead of a named
  volume, with `pre_create_dirs` ensuring the host directory exists.
  Storage and hotdir remain named volumes.
- **`pre_create_dirs` in docker_compose templates.** Compose templates can
  now declare a list of host directories to create before `docker compose
  up`. Used by AnythingLLM for the outputs bind mount.
- **Lemonade config symlink offer.** `create_directories()` now offers to
  symlink `/var/lib/lemonade/.cache/lemonade/config.json` into
  `~/ai-stack/lemonade/` if Lemonade is installed.
- **`{models_dir}`, `{models_dir_display}`, `{compose_dir}`,
  `{gc_threshold}`, `{user}` template variables.** Available in native
  steps, compose bodies, and post_install_notes alongside existing
  placeholders.
- **`_migrate_infra_root()` in config.py.** One-shot migration function
  that pops `host.infra_root` and writes `paths.compose_dir`.
- **`_resolve_compose_dir()` in compose.py.** Reads compose directory
  from the new `[paths]` config table.
- **`_change_paths()` in setup.py.** Settings submenu for editing
  `compose_dir` and `models_dir` independently.
- **`scripts/remove-anythingllm.sh`** — complete removal script for
  AnythingLLM: stops compose stack with `-v`, removes leftover named
  volumes, removes image, removes bind mount and compose directories.

### Changed
- **Config shape: `host.infra_root` → `paths.compose_dir` +
  `paths.models_dir`.** The `[host]` table no longer contains path
  settings; `host.mode` is also removed (headless feature deleted).
- **Headless feature removed entirely.** `configure_headless()` in
  host.py, "Mode" host menu item, and all `host.mode` config references
  deleted. Research found the headless flow was irrelevant for the MS-S1
  MAX.
- **Host menu reduced to 3 items**: Kernel Parameters, Directory
  Structure, User Groups.
- **`create_directories()` returns `(bool, dict)`.** Now creates
  `compose_dir` unconditionally, optionally offers `models_dir` with
  /home/ validation, and calls `_offer_lemonade_symlink()`.
- **`_template_ctx()` rebuilt** with `paths.compose_dir` and
  `paths.models_dir` as primary sources. `{infra_root}` is still emitted
  (as `compose_dir`'s parent) for backward compatibility but deprecated.
- **`install_compose_service()` uses `compose_dir`** from the new
  `[paths]` config and formats compose bodies with `{compose_dir}`,
  `{home}`, and the deprecated `{infra_root}`.
- **Settings "Change infra root" → "Change paths"** with a submenu for
  compose_dir and models_dir.
- `detect.brief_environment_line()` no longer appends mode.
- `detect.sshd_running()` removed (dead code after headless removal).
- Docker template substitution comment updated to list `{compose_dir}`,
  `{models_dir}`.
- Lemonade template `post_install_notes` updated: documents auto-start,
  uses `{models_dir_display}`, references shared model directory.

### Removed
- `host.configure_headless()` — headless conversion flow.
- `host.mode` config key — headless/desktop distinction.
- `detect.sshd_running()` — only used by headless flow.
- `setup._prompt_and_save_mode()` — mode selection prompt.
- `setup._check_infra_root_content()` and `setup._change_infra_root()` —
  replaced by `_change_paths()`.

## [0.9.0] — 2026-04-25

### Added
- **ComfyUI service template.** Native install of ComfyUI with ROCm GPU
  acceleration for AMD gfx1151 (Radeon 8060S). Installs via Services →
  AI / Creative → ComfyUI. The template automates the full setup:
  `uv` for Python 3.13 venv management, PyTorch from AMD's gfx1151 wheel
  index, ComfyUI git clone, ComfyUI-Manager (included by default),
  environment variables (`HSA_ENABLE_SDMA=0`, `HIP_VISIBLE_DEVICES=0`,
  `PYTORCH_HIP_ALLOC_CONF`), and a launch script with researched flags
  (`--disable-mmap`, `--fp32-vae`, `--highvram`, `--disable-smart-memory`,
  `--use-pytorch-cross-attention`). Output and input directories are
  symlinked outside the clone for persistence across updates. Optional
  shared model directory via `extra_model_paths.yaml` with `is_default:
  true` pointing to `{infra_root}/models/`.
- **`[[native.update_steps]]` template schema.** Native templates can now
  define custom update steps that replace the default `apt-get upgrade`
  path. Same step schema as `[[native.steps]]` (cmd, write_file,
  skip_if, optional, append). Existing templates without this section
  continue using the apt path unchanged.
- **`[[native.uninstall_steps]]` template schema.** Native templates can
  now define custom uninstall steps that replace the default `apt-get
  remove` path. Same step schema. Existing templates without this section
  continue using the apt path unchanged.
- **Template `[vars]` now resolve against the base context.** Var values
  containing `{home}`, `{infra_root}`, etc. are expanded when the context
  is built, and later vars can reference earlier vars. This enables
  composite vars like `comfyui_root = "{home}/comfyui"` and
  `venv_pip = "{comfyui_root}/venvs/comfyui/bin/pip"`.

### Changed
- `_install_native()` refactored: the step-running loop is now
  `_run_native_steps()`, reused by install, update, and uninstall paths.
- `_uninstall_native()` signature gained an optional `cfg` parameter
  (needed for template context when running custom uninstall steps).

## [0.8.0] — 2026-04-25

### Added
- **Group-based permissions for non-home infra roots.** When `infra_root`
  is outside `$HOME` (e.g. `/srv/ai-stack`), `create_directories()` now
  creates a shared UNIX group (configurable via `host.group` in
  config.toml, default `ai-stack`), adds the current user, creates dirs
  with `sudo`, and sets ownership + setgid (2775) so new files inherit
  the group. Paths under `$HOME` still use simple user-owned mkdir.
- **`{group}` template variable.** Available in native step commands,
  write_file content, and post_install_notes alongside existing
  `{port}`, `{home}`, `{infra_root}`, etc.
- **Lemonade model access step.** Post-install now optionally adds the
  `lemonade` system user to the infra group, letting the service read
  models under `{infra_root}/models/` without weakening systemd's
  `ProtectHome` sandbox. Post-install notes include `extra_models_dir`
  configuration instructions.
- `host._is_under_home()`, `host._group_exists()`,
  `host._setup_shared_group()` — helpers for the non-home directory flow.
- `config.toml` gains `[host] group = "ai-stack"` — user-configurable
  group name for shared directory ownership.

### Changed
- **Default `infra_root` changed from `~/ai-stack` to `/srv/ai-stack`.**
  Paths under `/home/` are invisible to systemd services running with
  `ProtectHome=yes` (e.g. Lemonade Server). `/srv/` is FHS-compliant
  for site-specific data and avoids the conflict entirely. Existing
  installs keep their configured path — this only affects new installs
  and onboarding.
- **`Settings → Change infra root` now accepts paths outside `$HOME`.**
  Previously rejected by `prompt_dir_path(must_be_under_home=True)`.
- **ComfyUI distrobox template removed.** The distrobox install method
  is still supported, but ComfyUI's tightly coupled design made the
  template impractical to maintain alongside infra_root changes.

## [0.7.0] — 2026-04-25

### Added
- **Service action menu for tracked services.** Selecting an already-
  installed, tracked service now shows an action menu (update / redeploy /
  uninstall / back) instead of a dead-end message. Update pulls latest
  images or packages; redeploy tears down and reinstalls from the current
  template (picking up config changes, new infra_root, etc.); uninstall
  removes the service and untracks it.
- **Adopt prompt for untracked services.** Services detected via live
  probes but not in `state.toml` now show an adopt prompt: "Track it?"
  Adopting enables update, redeploy, and uninstall on the next visit.
- **"Update All Installed" bulk operation.** New `u` option in the Services
  menu. Collects all tracked services, runs a single `apt-get update` for
  native services, then updates each service sequentially with a progress
  counter and summary.
- **`[native.uninstall]` template sections.** All 6 native templates
  (`cockpit`, `tailscale`, `lemonade`, `distrobox`, `docker`,
  `fastflowlm`) now declare their apt package names for automated removal.
  Distrobox includes a `warn` string about breaking running containers.
- **Docker dependency guard.** Uninstalling or redeploying Docker Engine
  checks for tracked compose-based services and warns before proceeding.
- **Infra root migration warning.** Changing `infra_root` in Settings now
  detects existing content at the old path (compose files, models, data)
  and warns the user with manual migration instructions. Distrobox
  containers with baked-in paths are flagged with a redeploy suggestion.
- `config.unmark_installed()` — removes a service from the installed
  registry in `state.toml`.
- `compose.update_compose_service()` — pulls latest images and restarts
  an existing compose stack.
- `compose.uninstall_compose_service()` — runs `docker compose down`
  with optional `-v` for volume removal.
- `services.update_service()` — dispatches update by install method.
- `services.uninstall_service()` — dispatches uninstall by install method
  with Docker dependency guard.

### Changed
- `DetectedStatus` gained a `tracked` field (bool) distinguishing
  state.toml-tracked services from live-detected-only ones. This drives
  the three-path model in `install_service()`.
- `install_service()` signature gained an optional `templates` keyword
  parameter for the Docker dependency guard.

## [0.6.0] — 2026-04-25

### Added
- **FastFlowLM service template.** NPU runtime for hybrid GPU+NPU
  inference on AMD Ryzen AI, installable via Services → AI / Inference →
  FastFlowLM. Template downloads the `.deb` from GitHub releases, installs
  via apt, and optionally sets system-wide memlock limits. Version is held
  in a `[vars]` section for easy updates. Detection via `flm` on PATH.
- **Native step schema: `[vars]` section.** Templates can now define
  template-level variables in a `[vars]` table. These are merged into
  the substitution context alongside `{port}`, `{home}`, etc. — usable
  in step commands, write_file content, and post_install_notes.
- **Native step schema: `optional` modifier.** A step with
  `optional = "Prompt text?"` asks the user before executing. Declining
  skips the step without failing the install.
- **Native step schema: `skip_if` modifier.** A step with
  `skip_if = ["cmd", ...]` runs the command first; if it exits 0, the
  step is silently skipped. Checked before `optional` — if already done,
  the user isn't prompted.
- **Native step schema: `append` modifier.** A `write_file` step with
  `append = true` appends to the file instead of overwriting. Uses
  `sudo tee -a` when `sudo = true`.
- `research/fastflowlm-integration-research.md` — research findings on
  FastFlowLM packaging, licensing, Lemonade integration surface,
  verification commands, and known issues.

### Changed
- **`docs/fastflowlm.md` rewritten.** Updated with current info: DKMS
  backport option for pre-7.0 kernels, `flm validate` verification
  command, `lemonade backends` integration check, concrete install steps,
  known issues table, and corrected license language (no interactive
  acceptance — installing constitutes acceptance).
- **Lemonade post-install notes updated** to reference the new FastFlowLM
  service template (installable via Services menu) and include `lemonade
  backends` verification command, instead of only pointing at
  docs/fastflowlm.md.
- `utils.sudo_write_file()` gained an `append` keyword argument
  (`tee -a` mode).

## [0.5.0] — 2026-04-24

### Added
- **IOMMU audit with kernel-doc validation tables.** New
  `audit_iommu_params()` function checks IOMMU-related kernel params
  against the authoritative `iommu=` and `amd_iommu=` value sets from
  kernel documentation. Detects NPU-breaking settings (`amd_iommu=off`,
  `iommu=off`) and invalid/unrecognized values. Presented interactively
  with context-aware defaults: if Lemonade is installed, default is to
  remove the offending param; if not, the user is informed but default
  is to keep it.
- `IommuFinding` dataclass for structured audit results.
- `VALID_IOMMU_VALUES` and `VALID_AMD_IOMMU_VALUES` frozen sets.
- `utils.sudo_write_file()` — consolidated sudo-tee utility used by
  both GRUB writes and native-install file steps.
- 11 new IOMMU audit tests (43 total, up from 32).

### Changed
- **IOMMU handling separated from the deterministic merge.**
  `merge_kernel_params()` no longer auto-removes `amd_iommu=off` — it
  now preserves all IOMMU params and leaves decisions to the interactive
  `audit_iommu_params()` step. This fixes two problems: `iommu=off`
  (same NPU-killing effect) was previously undetected, and removal was
  unconditional regardless of whether the user had Lemonade installed.
- **Quick Setup removed from the main menu.** The stub printed "not yet
  implemented" as the first option a new user would see on a fresh
  machine. Menu renumbered 1–4 (Host, Services, Status, Settings).
- **Netdata no longer prompts for port changes.** Netdata uses
  `network_mode: host` — the port comes from Netdata's own config, not
  docker-compose port mapping. Removed `default_port` from the template;
  port info (19999) is in the post-install notes where it belongs.
- `configure_kernel_params()` now accepts an optional `state` dict for
  Lemonade-awareness in the IOMMU audit.
- `setup.py.__version__` now imports from `config.TOOL_VERSION` instead
  of hardcoding a duplicate string.
- Inline `import textwrap` and `import subprocess` in `host.py` moved
  to module-level (subprocess eliminated entirely — was only needed for
  the now-consolidated sudo-tee code).
- Ubuntu 26.04 references updated from future tense ("available
  2026-04-23", "once it's released") to present tense — 26.04 LTS is
  now released.
- `fastflowlm.md` "Why we don't automate this" rewritten — removed
  stale "in flux" / "in a few weeks" hedging, now correctly states the
  actual blocker (license acceptance requires explicit user action).

### Fixed
- **`ui.render_menu` key formatting** — navigation keys (`b`, `q`) had
  an identical if/else branch producing the same format as number keys.
  Now left-aligned to visually distinguish them.
- **Status dashboard used internal names** (`svc.name`) instead of
  display names (`svc.display_name`). "anythingllm" → "AnythingLLM",
  "comfyui" → "ComfyUI", etc.
- **Main menu Host description stale** — still said "BIOS check" which
  was removed in v0.2.0. Updated to "Kernel params, headless,
  directories, groups, mode".
- **Hardcoded uncolored `[i]` badge** in upgrade recommendation —
  `textwrap.wrap` used a plain `[i]` string while every other badge
  uses `ui.badge_info()` with ANSI colors.
- **Dead `ServiceStatus` dataclass** removed — was defined but never
  used (superseded by `DetectedStatus`).
- **`svc.menu_index` was a dynamic attribute** set on `ServiceTemplate`
  instances without being in the dataclass definition. Now a proper
  `menu_index: int | None = None` field.
- **Duplicate `sudo tee` implementations** in `host.py` and
  `services.py` consolidated into `utils.sudo_write_file()`.
- README corrected: no longer claims first run asks two questions
  (changed in v0.3.0); tested-on updated from 25.10 to 26.04 LTS.

### Tests
- 43 tests, all pass. 11 new IOMMU audit tests covering: `amd_iommu=off`
  critical, `iommu=off` critical, both simultaneously, valid values
  (`iommu=pt`, `amd_iommu=force_isolation`), invalid values, bare flags,
  mixed valid+invalid. Two merge tests updated to reflect IOMMU
  preservation (audit handles removal separately).

## [0.4.0] — 2026-04-22

### Added
- **Session logging.** Every run writes a timestamped log file to
  `<tool_root>/logs/setup-YYYYMMDDTHHMMSS.log`. Captures every
  `ui.info`/`warn`/`error` message and every subprocess invocation
  (argv, live stdout/stderr, exit code). Enabled by default; configure
  via Settings → Logging (toggle on/off, verbose mode, retention count).
  Config keys: `[logging] enabled`, `verbose`, `keep_last`.
- `lib/logger.py` — session-scoped logger with file rotation.
- `utils.run_logged()` — streams subprocess output live to the terminal
  AND tees every line to the log file simultaneously. Used by native
  step execution, distrobox create, and docker compose operations.
- **Settings → Logging submenu** — toggle logging, toggle verbose, set
  retention, view latest log, list log files.
- **`detect_cmd` template field** — new detection probe for CLI tools
  that have no systemd unit or container (e.g. distrobox). Checks
  `which <cmd>` to determine if the tool is present on PATH.

### Fixed
- **Silent install failures no longer invisible.** When a service
  install fails, `install_service` now pauses before returning to the
  menu. Previously the error printed to stderr but `render_menu` called
  `clear_screen` immediately, wiping the error before the user could
  read it.
- **Distrobox tracked in state.toml when auto-installed as a prereq.**
  Installing a distrobox-backed service (e.g. ComfyUI) that triggers
  the distrobox prereq install now calls `mark_installed` for distrobox,
  so it shows `[✓]` in subsequent menu renders. Previously distrobox
  was installed on disk but untracked.
- `distrobox.toml` gains `detect_cmd = "distrobox"` as a belt-and-
  braces live probe — untracked distrobox installs (done outside this
  tool) are now detected.
- `TOOL_VERSION` in `config.py` and `__version__` in `setup.py` are now
  aligned (both were previously out of sync: 0.3.0 vs 0.3.1).

### Changed
- `install_service` now returns `(bool, dict)` instead of `bool` — the
  state dict may be updated when prereqs are auto-installed.
- Native step execution and docker compose operations now use
  `utils.run_logged()` instead of `utils.run(capture=False)`.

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
