# Codebase Map — strix-halo-setup

Last updated: 2026-06-08 | Tool version: 0.16.0

## Project Overview

Interactive CLI setup tool for AMD Strix Halo (gfx1151) on Ubuntu, primarily
designed for the Minisforum MS-S1 MAX. Configures
host-level settings (kernel params, directories, user groups) and installs
services via Docker Compose, native apt, or distrobox. Python 3.12+, stdlib
only — no pip, no venv.

## Directory Layout

```
strix-halo-setup-stuff/                # Repo root
├── README.md                          # Project landing page (usage, repo layout)
├── LICENSE                             # MIT
├── CLAUDE.md                           # Project instructions for Claude Code
├── TODO.md                             # Backlog: open items and ideas
├── CODEBASE_MAP.md                     # THIS FILE
├── .gitignore
├── docs/                               # Documentation (live only)
│   ├── comfyui/                        # AMD Strix Halo (gfx1151) AI stack
│   │   ├── updated-brief.md            # Authoritative setup reference (all decisions)
│   │   ├── guide-review-2026-04-25.md  # Open issues in the old setup guide
│   │   ├── flags-research.md           # ComfyUI launch flags for gfx1151
│   │   └── comfyui-reqs.txt            # ComfyUI requirements checklist
│   ├── interactive-config/             # Interactive config system spec (shipped v0.14.0)
│   │   └── requirements.md, design.md, tasks.md
│   ├── strix-halo_textgen_configuration.md  # TextGen claim cross-validation (sourced)
│   ├── fastflowlm.md                   # NPU runtime reference
│   └── archive/                        # Superseded docs and completed plans
│       ├── claude.web-ultraplan.md     # Open WebUI notes plan (shipped 59ea383)
│       ├── setup-tool/                 # Setup tool design history
│       │   ├── spec.md, service-management-ux-plan.md, service-research.md
│       │   ├── audit-2026-04-24.md, manual-step-audit-2026-04-26.md
│       └── comfyui/                    # Superseded guides and session notes
│           ├── setup-guide.md          # Superseded by updated-brief.md
│           ├── addendum.md             # Superseded by updated-brief.md
│           ├── kyuz0-toolbox-analysis.md
│           └── install-session-notes.md
├── scripts/                            # Standalone utility scripts
│   ├── remove-anythingllm.sh           # Complete AnythingLLM removal
│   ├── link-textgen-models.sh          # Retroactively symlink TextGen models to shared storage
│   ├── verify-fhs-paths.sh             # Probe live FHS service paths on the box
│   └── package.sh                      # Build release zip/tar.gz (tool only) — used by CI
├── tests/                              # Unit tests (pytest)
│   ├── test_grub.py                    # GRUB merge logic
│   └── test_config_system.py           # Interactive config system
├── research/                           # Research output
│   ├── comfyui-gfx1151-env-vars-and-flags.md
│   ├── comfyui-model-directory-architecture.md
│   ├── fastflowlm-integration-research.md
│   ├── fhs-service-filesystem-maps.md
│   ├── fhs-service-paths-research.md
│   ├── lemonade-protecthome-research.md
│   ├── open-webui-research.md
│   ├── rocm-gfx1151-env-var-audit.md
│   ├── textgen-installer-architecture.md
│   └── textgen/
│       ├── PLAN-textgen-template-rework.md
│       └── textgen-requirements-and-backends.md
├── .github/workflows/                  # CI — release.yml packages a zip on each v* tag
│
└── strix-halo-setup/                   # THE TOOL (self-contained)
    ├── setup.py                        # Entry point + main menu loop
    ├── config.toml                     # [runtime] User preferences
    ├── state.toml                      # [runtime] Activity history
    ├── lib/                            # Core modules
    │   ├── config.py                   # TOML read/write, state mutations
    │   ├── ui.py                       # Menus, prompts, ANSI colors, badges
    │   ├── services.py                 # Template loading, detection, install dispatch
    │   ├── compose.py                  # Docker Compose service installer
    │   ├── detect.py                   # Live system inspection (ports, docker, systemd, etc.)
    │   ├── host.py                     # GRUB params, directories, groups
    │   ├── utils.py                    # Subprocess wrappers, backup, path helpers
    │   ├── logger.py                   # Session log file (one per run)
    │   └── __init__.py                 # (empty)
    ├── templates/                      # Service definitions (one TOML per service)
    │   ├── docker-compose/             # Compose-based services
    │   │   ├── portainer.toml
    │   │   ├── traefik.toml
    │   │   ├── n8n.toml
    │   │   ├── open-webui.toml
    │   │   ├── anythingllm.toml
    │   │   └── netdata.toml
    │   ├── native/                     # Native-installed services
    │   │   ├── docker.toml
    │   │   ├── cockpit.toml
    │   │   ├── tailscale.toml
    │   │   ├── lemonade.toml
    │   │   ├── fastflowlm.toml
    │   │   ├── comfyui.toml
    │   │   ├── textgen-full.toml       # TextGen variant group
    │   │   ├── textgen-gguf.toml       # TextGen variant group
    │   │   └── distrobox.toml
    │   └── distrobox/                  # Distrobox container services (empty)
    ├── backups/                        # [runtime] Auto-created before file overwrites
    ├── logs/                           # [runtime] Session logs (setup-*.log)
    ├── CHANGELOG.md
    └── .gitignore
```

## Module Responsibilities

### `setup.py` — Entry Point

- `main()` → parse args, configure colors, init logger, enter `main_menu()`
- `main_menu()` → persistent loop: Host | Services | Status | Settings | Quit
- `onboarding()` → first-run welcome, writes default config + state
- Submenu handlers: `run_host_menu()`, `run_services_menu()`, `run_status()`, `run_settings()`, `run_logging_settings()`, `_run_bulk_update()`, `_change_paths()`
- Each handler takes `(tool_root, cfg, state)`, returns `(cfg, state)`

### `lib/config.py` — Configuration Persistence

- **Version**: `TOOL_VERSION = "0.15.0"`
- **Files**: `config.toml` (user prefs) + `state.toml` (activity log), both inside tool directory
- **Read**: `load_or_init()` → `(config, state, first_run)`. Deep-merges with defaults. Runs `_migrate_infra_root()` on load and auto-saves if migration occurred.
- **Write**: Custom TOML emitter (stdlib has no writer). Supports one level of sub-tables (e.g., `[service_config.open-webui]`). Raises `ValueError` if nesting exceeds two levels.
- **Merge**: `_deep_merge(base, override)` — supports flat tables and dict-of-dicts (for `service_config` sub-tables)
- **Migration**: `_migrate_infra_root()` — one-time conversion of `host.infra_root` → `paths.compose_dir`. Returns bool; `load_or_init()` saves if True.
- **State mutations** (each saves to disk immediately):
  - `mark_installed(tool_root, state, service_name)` → `state["installed"][name] = iso_date`
  - `unmark_installed(tool_root, state, service_name)` → removes from `state["installed"]`
  - `mark_host_done(tool_root, state, step)` → `state["host"][step] = iso_date`
  - `set_reboot_pending(tool_root, state, bool)`
  - `set_port_override(tool_root, cfg, service_name, port)`
  - `save_service_config(tool_root, cfg, service_name, values)` → persists config option values under `[service_config.<name>]`
  - `load_service_config(cfg, service_name)` → loads saved values, returns `{}` if none
  - `reset_state(tool_root)` → deletes state.toml

**config.toml shape:**
```toml
[tool]
version = "0.15.0"
[host]
group = "ai-stack"             # shared group for non-home dirs
[paths]
compose_dir = "~/ai-stack/core"  # docker-compose files live here
models_dir = ""                  # optional; validated not under /home/
[ports]                        # per-service port overrides
[service_config]               # per-service config option values
[service_config.n8n]           # example: values from interactive config screen
hostname = "n8n.local"
[logging]
enabled = true
verbose = false
keep_last = 10
```

**state.toml shape:**
```toml
reboot_pending = false
[installed]
docker = "2026-04-20"      # service_name = iso_date
[host]
kernel_params = "2026-04-20"
```

### `lib/services.py` — Template Loader + Install Dispatch

**Key types:**
- `ServiceTemplate` dataclass — parsed from TOML. Fields: `name`, `display_name`, `category`, `description`, `install_method`, `default_port`, `required_ports` (list[int]), `detect_*` (4 probe fields), `docker_compose` dict, `native` dict, `distrobox` dict, `vars` dict, `backends` list[dict], `config_options` list[ConfigOption], `source_path`, `menu_index`, `variant_of`, `variant_label`, `variant_description`
- `ConfigOption` dataclass — `key`, `label`, `type` (text|bool|choice|port), `default`, `choices` (for choice type), `true_value`/`false_value` (for bool rendering)
- `_ConfigItem` dataclass — internal: `index`, `label`, `key`, `type`, `value`, `option` (ConfigOption|None). Used by the config screen; port is synthesized as item #1.
- `DetectedStatus` dataclass — `is_installed`, `tracked`, `badge`, `detail`

**Key functions:**
- `load_all(templates_dir)` → list of `ServiceTemplate`, sorted by (category, display_name)
- `detect_status(svc, state)` → combines state.toml tracking + live probes
- `select_service(templates, key, state)` → resolves menu key to a template; shows variant sub-menu when key maps to a variant group (multiple templates sharing `variant_of`)
- `install_service(svc, tool_root, cfg, state, *, templates=None)` → the main install/manage flow:
  - **Path A** (not installed): Config screen → confirm → dispatch → save config → mark installed
  - **Path B** (tracked): Action menu — update / redeploy / uninstall / back
  - **Path C** (untracked): Adopt prompt — `mark_installed()` to start tracking
- `update_service(svc, tool_root, cfg, state, *, skip_apt_update=False)` → dispatch by method: compose→pull+up, native→custom steps or apt upgrade, distrobox→distrobox upgrade
- `uninstall_service(svc, tool_root, cfg, state, *, templates=None)` → dispatch by method with Docker dependency guard. Calls `unmark_installed()` on success.
- `_parse_config_option(raw, template_path)` → validates and returns `ConfigOption` from TOML dict
- `_build_config_items(svc, cfg)` → builds ordered `_ConfigItem` list; port synthesized as #1, config options follow. Loads saved values from `config.toml`, resolves `__auto__` sentinel
- `_display_config_screen(display_name, items)` → renders numbered config list with dot-leader alignment
- `_parse_selector(raw, count)` → validates concatenated digit input (e.g., "135"), returns sorted 0-based indices or None
- `_prompt_for_item(item)` → type-dispatched prompt (port/bool/choice/text)
- `_finalize_config(items, svc)` → converts items to `{"port", "config_values", "config_rendered"}` dict; renders bools via `true_value`/`false_value`
- `_check_port_collisions(items, svc, cfg, tool_root, *, is_redeploy)` → checks all port-type items for conflicts, prompts for alternatives
- `_run_config_screen(svc, cfg, tool_root, *, is_redeploy)` → full interactive loop: display → selector input → prompt selected → re-display → accept
- `_render_backends(backends, state, cfg)` → builds the backend connection listing with `[installed]`/`[not installed]` markers and dynamic port resolution (`cfg["ports"]` override → `default_port` fallback)
- `_template_ctx(cfg, port, vars, *, state, backends, config_values)` → substitution context: `{port}`, `{home}`, `{user}`, `{architecture}`, `{ubuntu_codename}`, `{compose_dir}`, `{models_dir}`, `{models_dir_display}`, `{infra_root}` (deprecated), `{group}`, `{gc_threshold}`, `{backend_connections}`, `{config_*}` (from config_values), plus template `[vars]`. Var values are resolved against prior context, enabling chained vars (e.g., `venv_pip = "{comfyui_root}/..."`)
- `_run_native_steps(svc_name, steps, ctx, *, phase)` → shared step runner for install, update, and uninstall phases. Supports `requires_var` modifier — skips step when named variable is empty/falsy.
- `_install_native(svc, port, cfg, *, config_rendered)` → builds context with config values, delegates to `_run_native_steps()`
- `_install_distrobox()` → ensures prereqs (auto-installs distrobox+podman), pre-creates volume host dirs, runs `distrobox create`

### `lib/compose.py` — Docker Compose Installer

- `ensure_docker(tool_root, cfg, state)` — ensures Docker is available; auto-adds user to docker, render, video groups with combined logout warning.
- `_resolve_compose_dir(cfg)` — reads `paths.compose_dir` from config (default `~/ai-stack/core`).
- `install_compose_service(svc, tool_root, cfg, port, state, *, config_rendered=None)`:
  1. Resolve `compose_dir` from `[paths]` config
  2. Create `{compose_dir}/{svc.name}/`
  3. Create `pre_create_dirs` host directories (if template declares them)
  4. Format compose body with `{port}`, `{compose_dir}`, `{home}`, `{infra_root}` (deprecated), `{secret_hex}`, `{config_*}` (from config_rendered). Missing placeholder → clear error with template and key name.
  5. Backup existing file, write new one
  6. `docker compose pull` + `docker compose up -d`
- `update_compose_service(svc, tool_root, cfg)` — locates existing compose file, offers volume backup (with size display), then runs `docker compose pull` + `up -d`. Stops containers before backup for consistency. On successful update, offers to remove the backup to reclaim space. Restarts containers if backup fails or pull fails after stop.
- Volume backup helpers: `_list_project_volumes()` (compose label filter), `_get_volume_size()` (via alpine container), `_backup_volumes()` (tar.gz to `backups/volumes/<service>/`), `_offer_volume_backup()` (size display + prompt), `_format_size()` (human-readable bytes)
- `uninstall_compose_service(svc, tool_root, cfg, *, remove_data=False)` — runs `docker compose down` (with `-v` if `remove_data`). Does not delete compose dir from disk.

### `lib/detect.py` — Live System Inspection

**Service detection probes:**
- `docker_container_running(name)` — `docker ps` substring match
- `systemd_unit_active(unit)` — `systemctl is-active --quiet`
- `distrobox_container_exists(name)` — `distrobox list` grep
- Binary on PATH — `utils.which()`

**System info:**
- `kernel_version()`, `parse_kernel_tuple()`, `kernel_meets_minimum()` (min 6.18.4)
- `linux_firmware_version()`, `firmware_is_bad()` (known bad: "20251125")
- `os_release()`, `ubuntu_version()`, `ubuntu_codename()`, `dpkg_architecture()`
- `total_memory_gb()` — `/proc/meminfo`
- `port_in_use(port)`, `what_uses_port(port)` — via `ss`
- `user_groups()`, `user_in_group()`
- `system_summary()`, `known_issues()`, `brief_environment_line()`
- `ubuntu_upgrade_recommendation()`, `ubuntu_is_fully_supported()` (>= 26.04)

### `lib/host.py` — Host Configuration

- **GRUB management** (safety-critical):
  - `merge_kernel_params(cmdline)` → pure function, returns `GrubMergeResult`
  - Rules: ensure `ttm.pages_limit >= 32505856`; remove deprecated `amdgpu.gttsize` and `ttm.page_pool_size`
  - `audit_iommu_params(cmdline)` → separate from merge; flags `iommu=off` / `amd_iommu=off` as NPU-breaking
  - `configure_kernel_params()` → interactive flow: system readings → merge → IOMMU audit → confirm → backup → write → update-grub
  - `extract_cmdline_default()`, `rewrite_grub_text()` — parse/rewrite `/etc/default/grub`
- `create_directories(cfg)` → `(bool, dict)` — creates `compose_dir` unconditionally, optionally offers `models_dir` with /home/ validation (ProtectHome constraint). Calls `_offer_lemonade_symlink()`. Returns updated cfg (models_dir may be set).
- `_offer_lemonade_symlink()` — if Lemonade config exists at `/var/lib/lemonade/`, offers a convenience symlink into `~/ai-stack/lemonade/`.
- `_is_under_home()`, `_group_exists()`, `_setup_shared_group()` — helpers for non-home directory creation with group permissions
- `add_user_groups()` — adds current user to docker, render, video

### `lib/ui.py` — Terminal Interface

- ANSI color helpers (auto-disabled off-TTY)
- Badge functions: `badge_done()` ✓, `badge_todo()` ☐, `badge_info()` i, `badge_warn()` !, `badge_error()` x
- `render_menu(title, items, grouped=)` — draws menu, returns user choice. Supports group headers (empty key)
- Prompts: `prompt_yes_no()`, `prompt_text()`, `prompt_choice()`, `prompt_dir_path()`, `prompt_port()`
- `pause()`, `clear_screen()`, `section()`, `divider()`, `print_file()`

### `lib/utils.py` — Shared Utilities

- Time: `iso_date()`, `iso_timestamp_compact()`, `iso_datetime_utc()`
- Filesystem: `backup_file()` (copies to `<tool_root>/backups/`), `expand_path()`
- Subprocess: `run()`, `run_logged()` (streams to terminal + log), `run_sudo()`, `run_interactive()`, `sudo_write_file()`
- `CommandError` exception with cmd, returncode, stdout, stderr
- `which()`, `is_root()`, `is_linux()`, `current_user()`

### `lib/logger.py` — Session Logging

- One log file per run: `logs/setup-YYYYMMDDTHHMMSS.log`
- `init()` → opens file, rotates old logs (keeps N)
- `write(level, msg)`, `cmd_start(argv)`, `cmd_output(line)`, `cmd_exit(rc)`
- `close()` — called in `setup.py` finally block

## Template Schema

Each service is a `.toml` file. Required fields: `name`, `display_name`, `category`, `description`, `install_method`.

**install_method values:**
| Method | Template section | Installer | Storage |
|--------|-----------------|-----------|---------|
| `docker-compose` | `[docker_compose]` with `body` YAML | `compose.install_compose_service()` | `{compose_dir}/{name}/docker-compose.yml` |
| `native` | `[[native.steps]]` array | `services._install_native()` | System packages via apt |
| `distrobox` | `[distrobox]` with `container_name`, `image`, `create_args` | `services._install_distrobox()` | Distrobox/podman container |

**Detection fields** (all optional, checked in order):
- `detect_container` — docker ps substring
- `detect_systemd_unit` — systemctl is-active
- `detect_distrobox` — distrobox list
- `detect_cmd` — binary on PATH

**Additional template-level fields (optional):**
- `required_ports = [80, 443]` — ports that must be free before install (checked in `install_service()`, skipped during redeploy)
- `[docker_compose] pre_create_dirs = ["{home}/ai-stack/foo/bar"]` — host directories created before compose up

**Interactive config options (`[[config_options]]`, optional):**

Declares configurable settings shown in an interactive config screen before install. Port is always synthesized as item #1 from `default_port` — do NOT declare it as a config option.

```toml
[[config_options]]
key = "hostname"            # unique key; becomes {config_hostname} placeholder
label = "Hostname"          # display label in config screen
type = "text"               # text | bool | choice | port
default = "localhost"       # default value; "__auto__" triggers socket.gethostname()

[[config_options]]
key = "signup"
label = "Allow signups"
type = "bool"
default = true
true_value = "true"         # rendered value when True (for Docker env vars)
false_value = "false"       # rendered value when False

[[config_options]]
key = "role"
label = "Default role"
type = "choice"
default = "user"
choices = ["pending", "user", "admin"]
```

Config screen UX: numbered list → user enters `d`/Enter (defaults), `a` (all), or concatenated digits (e.g., "135") → prompts selected items → re-displays with updated values. Values saved to `[service_config.<name>]` in config.toml. On redeploy, saved values become defaults.

**Variant grouping fields (optional):**
- `variant_of = "textgen"` — group key; templates sharing this value appear as one menu entry
- `variant_label = "Full"` — label shown in the variant sub-menu
- `variant_description = "..."` — description shown in the variant sub-menu

When a user selects a variant group, `select_service()` presents a sub-menu listing each variant with its label, description, and install status.

**Backend connections (`[[backends]]`, optional):**

Declares LLM backends that this service can connect to. Rendered as `{backend_connections}` in post_install_notes with install-status markers.

| Field | Required | Description |
|-------|----------|-------------|
| `service` | yes | Template `name` to check in state, or `_external` for unmanaged services |
| `label` | yes | Display name in the listing |
| `url` | yes | Connection URL; may contain `{port}` for dynamic resolution |
| `default_port` | no | Fallback port when `{port}` is in URL and no config override exists |
| `alt_service` | no | Alternative service name to check (for variant groups, e.g., `textgen-full`) |
| `note` | no | Marker text for `_external` services (e.g., "not managed by this tool") |

**Compose body placeholders:**
- `{port}`, `{home}`, `{compose_dir}`, `{infra_root}` (deprecated), `{secret_hex}` (generates 64-char random hex string via `secrets.token_hex(32)`), `{config_<key>}` (from `[[config_options]]` — e.g., `{config_hostname}`)

**Native step types:**
```toml
[[native.steps]]
cmd = ["sudo", "apt-get", "install", "-y", "pkg"]   # command execution
skip_if = ["which", "pkg"]                           # skip if exits 0
optional = "Enable feature?"                         # prompt; skip on decline
requires_var = "models_dir"                          # skip if var is empty/falsy

[[native.steps]]
write_file = "/etc/apt/sources.list.d/foo.list"      # file write
content = "deb [arch={architecture}] https://..."
sudo = true
append = false
```

**Native update steps** (optional, sibling to `[[native.steps]]`):
```toml
[[native.update_steps]]
cmd = ["git", "-C", "{comfyui_root}/ComfyUI", "pull"]
```
Same schema as `[[native.steps]]`. If present, replaces the default
`apt-get upgrade` path. If absent, falls back to upgrading packages from
`[native.uninstall].packages`.

**Native uninstall steps** (optional, sibling to `[[native.steps]]`):
```toml
[[native.uninstall_steps]]
cmd = ["rm", "-rf", "{comfyui_root}/python_embeded"]
```
Same schema as `[[native.steps]]`. If present, replaces the default
`apt-get remove` path.

**Native uninstall section** (optional, legacy apt-based path):
```toml
[native.uninstall]
packages = ["pkg-name"]          # apt package names for removal
warn = "Warning shown first"     # optional; requires confirmation
```
Accessed via `svc.native.get("uninstall", {})`. Also used by `update_service()` to determine upgrade targets. Ignored when `[[native.uninstall_steps]]` is present.

## Key Data Flows

### Service Install / Manage Flow
```
User selects service number in Services menu
  → services_mod.select_service(templates, choice, state)
    → single template: returns it directly
    → variant group: shows sub-menu, user picks variant, returns chosen template
  → services_mod.install_service(svc, tool_root, cfg, state, templates=templates)
    → detect_status(svc, state) — check state.toml + live probes
    → Path A (not installed):
        → _run_config_screen() — numbered config list, selector input, prompts
        → _check_port_collisions() — all port-type items
        → prompt_yes_no("Install?")
        → dispatch: compose | native | distrobox installer (with config_rendered)
        → save_service_config() — persist values to config.toml
        → show post_install_notes (with {config_*} placeholders resolved)
        → config_mod.mark_installed()
    → Path B (installed + tracked):
        → prompt_choice: update / redeploy / uninstall / back
        → update:    update_service() — pull/upgrade in place
        → uninstall: uninstall_service() — teardown + unmark_installed()
        → redeploy:  uninstall_service() then fall through to Path A
    → Path C (installed + untracked):
        → prompt "Track it?" → mark_installed() if yes

"u" in Services menu → _run_bulk_update()
  → collect tracked services → single apt-get update → update each
```

### Path Config Usage
```
config.toml["paths"]["compose_dir"]  (default: "~/ai-stack/core")
config.toml["paths"]["models_dir"]   (default: "", optional)
config.toml["host"]["group"]         (default: "ai-stack")
  → utils.expand_path() resolves ~ and env vars
  → host.create_directories(cfg):
      compose_dir created always (user-owned or sudo+setgid)
      models_dir offered optionally, validated not under /home/ (ProtectHome)
      if outside $HOME → sudo mkdir + shared group + setgid (2775)
  → compose._resolve_compose_dir(cfg) → writes to: {compose_dir}/{svc.name}/
  → Template substitution: {compose_dir}, {models_dir}, {models_dir_display},
    {group}, {infra_root} (deprecated alias for compose_dir parent)
```

### State Tracking
```
state.toml["installed"][service_name] = "YYYY-MM-DD"   # tracked
  + live probes (docker ps, systemctl, distrobox list, which)  # detected

detect_status() combines both:
  tracked + running  → "installed YYYY-MM-DD; running (docker)"
  tracked only       → "installed YYYY-MM-DD"
  running only       → "running (docker) (untracked — installed outside this tool)"
  neither            → "not installed"
```

## Services Catalog (15 templates)

| Service | Method | Category | Detect By |
|---------|--------|----------|-----------|
| Docker Engine | native | Infrastructure | systemd: docker.service |
| Distrobox | native | Infrastructure | cmd: distrobox |
| Cockpit | native | Infrastructure | systemd: cockpit.socket |
| Tailscale | native | Networking | systemd: tailscaled.service |
| Lemonade Server | native | AI/ML | systemd: lemonade-server.service |
| FastFlowLM | native | AI/ML | cmd: flm |
| ComfyUI | native | AI/Creative | state tracking only |
| TextGen (variant group) | native | AI/ML | state tracking only |
|   → textgen-gguf | | | GGUF-only (Vulkan) |
|   → textgen-full | | | Full (ROCm) — Transformers, training, llama.cpp |
| Portainer | docker-compose | Infrastructure | container: portainer |
| Traefik | docker-compose | Networking | container: traefik |
| n8n | docker-compose | Automation | container: n8n |
| AnythingLLM | docker-compose | Knowledge & Automation | container: anythingllm |
| Open WebUI | docker-compose | Knowledge & Automation | container: open-webui |
| Netdata | docker-compose | Monitoring | container: netdata |

## Tests

- `tests/test_grub.py` — unit tests for the GRUB merge logic (`merge_kernel_params`, `parse_cmdline_tokens`, `audit_iommu_params`, `extract_cmdline_default`, `rewrite_grub_text`)
- `tests/test_config_system.py` — unit tests for the interactive config system: `_parse_config_option`, `_parse_selector`, `_build_config_items`, `_finalize_config`, `_write_toml` subtable support, `_deep_merge` dict-of-dicts, persistence round-trip, template load validation
- Run: `python -m pytest tests/` (from project root)

## Conventions

- **No third-party deps** — stdlib only, no pip/venv
- **Python 3.12+** — enforced at startup
- **Local imports** to avoid circular deps (config ↔ services)
- **State mutations save immediately** to disk
- **Backups** stored under `<tool_root>/backups/` — file backups before overwrites, volume backups (tar.gz) before compose updates at `backups/volumes/<service>/`
- **ANSI colors** auto-disabled off-TTY via `ui.configure_colors()`
- **Template substitution** uses Python str.format() — post_install_notes keys: `{port}`, `{home}`, `{user}`, `{architecture}`, `{ubuntu_codename}`, `{compose_dir}`, `{models_dir}`, `{models_dir_display}`, `{infra_root}` (deprecated), `{group}`, `{gc_threshold}`, `{backend_connections}`, `{config_<key>}`, plus `[vars]`. Compose body keys: `{port}`, `{home}`, `{compose_dir}`, `{infra_root}` (deprecated), `{secret_hex}`, `{config_<key>}`.
