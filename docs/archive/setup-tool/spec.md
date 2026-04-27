> **SUPERSEDED** — This was the original implementation spec. The codebase has
> diverged significantly (headless removed, infra_root replaced with [paths],
> menu structure changed, config shape changed). The code and `CODEBASE_MAP.md`
> are now authoritative. Retained for design rationale.

# MS-S1 MAX Setup Tool — Specification for Implementation

> Created: 2026-04-20
>
> This document is the authoritative spec for building the setup tool. It captures
> decisions made during an extensive design conversation. If anything here
> contradicts previous research, requirements, or design documents, this document
> wins — those were written before several key decisions were revised.

---

## 1. What This Tool Is

A setup assistant for the Minisforum MS-S1 MAX running Ubuntu 24.04+. It helps
new users get up and running quickly, and helps existing users verify and correct
their configuration. It automates what can be automated, informs about what
can't, and never makes decisions for the user.

**It is not:**
- A configuration management system (no Ansible, no desired-state enforcement)
- A maintenance tool for third-party services (not our problem if Portainer
  changes their Docker image tags)
- An opinionated framework that forces "the right way" — it offers choices

**Core principles:**
- Assist, don't enforce
- Detect, inform, confirm — in that order, always
- Every service is optional, independently installable
- Non-destructive by default — move, don't delete; back up before changing
- The tool is self-contained — delete the directory and it's gone
- Service definitions are data (templates), not code — adding or updating a
  service doesn't mean rewriting the tool

---

## 2. Target Environment

- **Hardware**: Minisforum MS-S1 MAX (AMD Ryzen AI Max+ 395 "Strix Halo")
- **OS**: Ubuntu 24.04+ (developed and tested on Ubuntu 26.04 LTS)
- **Kernel**: 6.18.4+ required for gfx1151 stability; 7.0+ for in-tree
  AMDXDNA NPU support (ships with 26.04)
- **Usage**: Headless AI server OR desktop workstation (tool adapts to both)
- **Users**: Single user runs the tool. Multi-user group management is out
  of scope — the user handles that separately.

---

## 3. Language and Dependencies

**Python 3.12+ stdlib only.** No external packages. No pip, no uv, no venv
at runtime.

Why: The tool runs on potentially fresh machines. Any dependency that isn't
already there creates a bootstrapping problem. A setup tool that needs setup
to run is circular. Python ships with Ubuntu. `subprocess`, `pathlib`, `json`,
`tomllib`, `argparse`, `textwrap`, and basic ANSI escape codes handle
everything this tool needs.

Dev-time tooling (linting, testing) may use external packages, but the tool
itself must run with `python3 tool.py` and nothing else.

---

## 4. Tool Structure

The tool is a self-contained directory. Download/clone it, run it, delete it
when done. Nothing is installed system-wide. Nothing is placed in `~/.config/`
or `~/.local/`.

```
ms-s1-max-setup/
├── setup.py                    # Main entry point: python3 setup.py
├── config.toml                 # Tool configuration (created on first run)
├── state.toml                  # Tracks what the tool has done (created on first run)
├── docs/                       # User-facing reference documentation
│   ├── README.md
│   ├── host-setup.md
│   ├── infrastructure.md
│   ├── ai-services.md
│   ├── applications.md
│   ├── operations.md
│   └── references.md
├── templates/                  # Service definition templates
│   ├── docker-compose/         # One .yml snippet per compose-based service
│   └── distrobox/              # Distrobox create commands per service
├── lib/                        # Internal modules (not a Python package — just files)
│   ├── detect.py               # Detection primitives
│   ├── config.py               # Config/state loading and saving
│   ├── services.py             # Service definition loader
│   ├── host.py                 # Host setup operations (GRUB, headless, dirs, groups)
│   ├── compose.py              # Compose file generation and port handling
│   ├── ui.py                   # Menu rendering, prompts, status display
│   └── utils.py                # Shared helpers (backup, subprocess wrappers)
└── tests/
    └── test_grub.py            # GRUB parsing — the one area that must have tests
```

### config.toml

Created on first run. Stores user preferences:

```toml
[tool]
version = "0.1.0"

[host]
mode = "headless"  # or "desktop"
infra_root = "~/ai-stack"

[ports]
# Override default ports for any service. Only populated if user changes one.
# portainer = 9443
# netdata = 19999
```

### state.toml

Created on first run. Tracks what the tool has done:

```toml
[installed]
# service_name = "YYYY-MM-DD"
docker = "2026-04-20"
lemonade = "2026-04-20"

[host]
kernel_params = "2026-04-20"
headless = "2026-04-20"
directories = "2026-04-20"
```

This prevents the tool from re-doing work. On re-run, services marked as
installed show `[✓]` and selecting them shows info instead of re-installing.
State can be manually edited or reset if the user wants a clean slate.

---

## 5. Menu Flow

### First Run

No `state.toml` exists. The tool writes `config.toml` and `state.toml` with
defaults (`infra_root = ~/ai-stack`, `mode = headless`) and shows a one-
screen welcome naming those defaults and pointing at the menus that
change them (Host → Mode, Settings → Change infra root). No prompts are
asked at startup — the user hasn't seen the menus yet, so any "context"
for answering them is fabricated. Better to show the menus first and let
the user change defaults once they have that context.

### Return Runs

Straight to main menu. Reads state to show current status.

### Main Menu

```
MS-S1 MAX Setup Tool · v0.5.0
──────────────────────────────
Ubuntu 26.04 · Kernel 7.0.3 · Headless

 1. Host            Kernel params, headless, directories, groups, mode
 2. Services        Install and configure individual tools
 3. Status          What's installed and current system state
 4. Settings        Tool configuration

 q. Quit
```

### Host (Option 1)

```
Host Configuration
──────────────────
 1. Kernel Parameters   TTM memory, IOMMU check, GPU/firmware readings  [✓]
 2. Headless Setup      Disable GUI — reduces attack surface           [✓]
 3. Directory Structure Create infrastructure directories              [ ]
 4. User Groups         Docker, render, video group membership         [✓]
 5. Mode                Currently: headless. Toggle headless/desktop.

 b. Back
```

Each option shows 1-2 lines about what it does and what will change.
Confirms before doing anything. Options already completed show `[✓]`.

BIOS recommendations (UMA framebuffer, IOMMU, Resizable BAR, Power Mode)
are **not** a menu item — the tool cannot modify BIOS, so exposing a
"BIOS Check" option mostly amounts to reading out a static list. Those
recommendations live in the docs as reference material. The live readings
that *are* useful (kernel version, linux-firmware version, total visible
RAM) are surfaced at the top of the Kernel Parameters flow, where they
directly inform whether the user should proceed with kernel-param changes.

#### Kernel Parameters details

Before the GRUB diff, the tool prints three system readings:
- **Total visible RAM** (from `/proc/meminfo`) — a proxy for whether the
  BIOS UMA framebuffer is set too high.
- **Kernel version** — flagged when below 6.18.4 (gfx1151 stability minimum).
- **linux-firmware version** — flagged when the known-bad release that
  breaks ROCm on Strix Halo is installed (must NOT be 20251125).

Detects current GRUB cmdline. Two-phase flow:

**Phase 1 — Deterministic merge** (no prompts, always safe):

Target state for TTM:

```
ttm.pages_limit=32505856
```

Merge rules:
- If `ttm.pages_limit` is present with a value >= 32505856 → preserve
- If `amdgpu.gttsize=*` found → flag as deprecated on kernel 6.17+,
  propose removal
- If `ttm.page_pool_size=*` found → flag as redundant, propose removal
- All IOMMU params (`iommu=*`, `amd_iommu=*`) are **preserved** by the
  merge — they are handled separately in Phase 2
- All other existing kernel params are preserved untouched

**Phase 2 — IOMMU audit** (interactive, context-aware):

Runs after the merge. Validates IOMMU-related params against kernel
documentation and prompts per finding.

Valid `iommu=` values (from kernel docs): `off`, `force`, `noforce`,
`biomerge`, `merge`, `nomerge`, `panic`, `nopanic`, `forcesac`, `soft`,
`pt`, `nopt`.

Valid `amd_iommu=` values (from kernel docs): `off`, `force_isolation`,
`force_enable`, `fullflush`, `pgtbl_v1`, `pgtbl_v2`, `irtcachedis`,
`nohugepages`.

Finding severities:
- **critical** — `amd_iommu=off` or `iommu=off` disables IOMMU entirely,
  which prevents the AMDXDNA NPU driver from functioning. This breaks
  Lemonade hybrid inference and FastFlowLM.
- **invalid** — a value not in the kernel-documented set. Likely a typo
  or stale config from an older kernel.

Prompt defaults are context-aware:
- If Lemonade is installed (checked via `state["installed"]`) → default
  to removing critical IOMMU-off params (the user actively depends on
  the NPU)
- If Lemonade is not installed → default to keeping them (the user may
  have set them intentionally and doesn't currently use the NPU)

Each finding is presented individually with an explanation and a y/n
prompt.

**Common to both phases:**
- Before any edit: create timestamped backup of `/etc/default/grub`
- After edit: run `sudo update-grub`
- Inform user that a reboot is required for changes to take effect

**This is the one area that requires automated tests.** Corrupting GRUB
can make the machine unbootable. Feed the parser a set of known GRUB
files and verify the output is correct.

#### Headless Setup details

Only shown/relevant if user selected "headless" mode. RAM savings are under
1 GB on a 128 GB system — the primary value is reducing attack surface, not
performance. Steps:

1. `sudo systemctl set-default multi-user.target`
2. `sudo systemctl disable gdm`
3. Optionally remove snap packages and GNOME desktop (prompted separately,
   defaults to no)
4. Optionally disable unnecessary services (cups, bluetooth — prompted,
   defaults to no)

Inform the user how to reverse this if needed (`systemctl set-default
graphical.target`).

**Important**: Warn that SSH access must be working before disabling the
desktop. The tool should verify `sshd` is running before offering this
option.

#### Directory Structure details

Creates the user-configured infrastructure root with subdirectories.
Default layout:

```
~/ai-stack/
├── core/           # Core infrastructure compose files
├── models/         # Shared model storage
├── data/           # Persistent service data
└── README.md       # Brief explanation of the layout
```

Directory names are taken from `config.toml`. The tool creates what's
missing without touching what's already there.

Models directory is under the infra root — no `/srv/` paths, no sudo
needed. Docker services mount from here. Distrobox accesses it natively
via home directory sharing.

#### User Groups details

Checks if the current user is in `docker`, `render`, and `video` groups.
Adds what's missing via `sudo usermod -aG`. Informs that a logout/login
is needed for changes to take effect.

Does NOT handle other users. That's left to the user to do manually.

### Services (Option 3)

```
Services
────────
 Infrastructure
  1. Docker Engine       Container runtime                            [ ]
  2. Tailscale           Mesh VPN for secure remote access            [ ]
  3. Traefik             Reverse proxy (useful with multiple services) [ ]
  4. Portainer           Web UI for managing containers               [ ]

 AI / Inference
  5. Lemonade Server     Local LLM server with built-in web UI        [ ]
  6. ComfyUI             Image/video generation (via distrobox)       [ ]

 Knowledge & Automation
  7. AnythingLLM         Document chat and RAG                        [ ]
  8. n8n                 Workflow automation                          [ ]

 Monitoring & Management
  9. Netdata             System monitoring dashboard                  [ ]
 10. Cockpit             Host OS web management                      [ ]

 b. Back
```

Selecting a service shows:
- Brief description (1-2 lines, what it is and why you'd want it)
- What the tool will do (install method, where files go)
- Default port (with live collision check — if port is in use, inform and
  ask for alternative)
- Any relevant notes (e.g., Traefik: "Most useful when running 3+
  web-facing services")
- Confirm prompt before proceeding

If a service is already installed (tracked in `state.toml` or detected
via `docker ps` / `distrobox list` / `systemctl`), selecting it shows
current status info instead of offering to reinstall.

#### Service installation methods

Each service falls into one of three categories:

**Docker Compose services** (Docker, Portainer, Traefik, Lemonade, AnythingLLM,
n8n, Netdata): The tool writes a compose file snippet into the appropriate
subdirectory under the infra root, runs `docker compose pull` and
`docker compose up -d`. Each service gets its own compose file in its own
subdirectory — no bundled multi-service compose files.

Wait — Lemonade. Lemonade is a native install, not Docker. It has its own
Linux installer. The tool should use Lemonade's official install method, not
containerize it. Lemonade needs direct GPU and NPU access for its hybrid
inference mode — containerizing it would add friction for no benefit.

Revised categories:

**Docker Compose services**: Portainer, Traefik, AnythingLLM, n8n, Netdata.
Each gets its own compose file in `<infra_root>/<service>/docker-compose.yml`.

**Native installs via official methods**: Docker Engine (apt repo), Tailscale
(official install script), Lemonade Server (official Linux installer), Cockpit
(`apt install cockpit`).

**Distrobox**: ComfyUI (kyuz0 pre-built toolbox image).

#### Port collision handling

Before writing any compose file or starting any service, check if the
default port is in use:

```python
# Check if port is listening
subprocess.run(["ss", "-tlnp", f"sport = :{port}"], capture_output=True)
```

If in use:
1. Inform the user which port is taken and by what (if detectable)
2. Ask for an alternative port
3. Validate the alternative isn't also in use
4. Save the override to `config.toml` so future runs use it

The tool must be able to change the port in its own compose templates. For
native installs where the port is configured differently (Lemonade's
`--port` flag, Cockpit's socket config), the tool handles it per-service.

#### Service templates

Service definitions are data, not code. Each template is a file that
contains:
- The compose snippet (for Docker services) or the install commands
  (for native/distrobox)
- Default port
- Brief description
- Any post-install notes to display to the user

Adding a new service means adding a template file. Updating a service when
upstream changes means updating the template. The tool's core logic doesn't
change.

### Status (Option 4)

Read-only dashboard. Shows:
- Host configuration state (kernel params, headless, directory structure)
- Each service the tool knows about: installed or not, how (Docker /
  native / distrobox), port, running or stopped
- Any issues detected (deprecated kernel params, bad firmware version, etc.)

No mutations. Just a quick health check.

### Settings (Option 5)

- View current `config.toml`
- Change infrastructure root path
- Change headless/desktop mode
- View/clear `state.toml`
- Reset tool state (remove config.toml and state.toml — prompts for
  confirmation)

---

## 6. Reboot Handling

Kernel parameter changes and some headless conversion steps require a reboot.

When any change requires a reboot:
1. Inform the user at the time they select the option ("This change requires
   a reboot to take effect")
2. Offer to skip/cancel if they're not ready
3. After all selected changes are applied, offer to reboot now or later
4. Never force a reboot

Track in state whether a reboot is pending. On next run, if pending, show
a note: "Pending reboot — kernel parameter changes from last run haven't
taken effect yet."

---

## 7. Non-Destructive Principles

- **Before editing any system file** (GRUB, systemd targets, etc.): create
  a timestamped backup inside the tool directory at
  `<tool_root>/backups/<relative-source-path>.bak.YYYYMMDDTHHMMSS`. Placing
  backups alongside the source (e.g. `/etc/default/grub.bak.…`) would leak
  artifacts outside the tool directory and require sudo just to copy —
  both of which contradict the self-contained principle in §1.
- **Never delete user data** without explicit per-item confirmation that
  defaults to "no"
- **When moving files**: move, don't copy-then-delete. Inform the user of
  the new location.
- **Services the tool didn't install**: detect and report, but don't touch.
  If Docker was installed by the user before this tool existed, the tool
  sees it as `[✓]` and moves on.
- **state.toml is advisory, not authoritative**: if the user manually
  installs something the tool tracks, the tool shouldn't fight reality.
  Detection (docker ps, systemctl, etc.) supplements state.toml — if
  detection says it's there but state.toml doesn't, treat it as installed.

---

## 8. What the Tool Does NOT Do

- Modify BIOS settings (can only advise)
- Maintain third-party services after installation (updates, config changes,
  migrations — that's between the user and the upstream project)
- Enforce a specific directory layout if the user already has one
- Handle multi-user management (adding users, SSH keys, sudo config)
- Install or configure ROCm, compile llama.cpp, or manage GPU drivers
- Provide full rollback/undo with journal entries (backups are enough —
  the user can restore manually if needed)
- Run as a daemon or background service
- Require internet access after initial package/image downloads

---

## 9. Testing

**Minimal and focused.** Only test what has catastrophic failure modes.

**Must test: GRUB parsing.** If the tool corrupts `/etc/default/grub`, the
machine may not boot. Tests should cover:
- Clean GRUB file (no AI-related params)
- Legacy state (iommu=pt, ttm.page_pool_size, amdgpu.gttsize)
- Already-correct state (amd_iommu=off, ttm.pages_limit with good value)
- User-customized GRUB with extra params the tool doesn't know about
- Edge cases: quoted values, multiple spaces, empty GRUB_CMDLINE_LINUX_DEFAULT

**Everything else**: manual testing on the actual machine. If Docker
installs correctly when you run it, it works. No need to mock `apt` in a
test suite.

---

## 10. Relationship to Docs

The `docs/` directory in the tool's folder is the user-facing reference.
It explains what each tool is, why you'd want it, verified configuration
values, and links to upstream projects.

The tool references docs in two ways:
1. When presenting service descriptions, it may mention "see docs/ for more
   detail"
2. The docs serve as the verified source for configuration values (kernel
   params, BIOS settings, port defaults, etc.)

The docs and the tool are complementary — the docs explain, the tool
executes. Neither replaces the other.

---

## 11. Future Expansion

The tool is designed so that adding new services is trivial — drop a
template file, done. Services that don't exist as templates today but
could be added later:

- Open WebUI (optional richer frontend for LLM chat)
- LiteLLM (API gateway for multiple LLM backends)
- Dify (AI app platform — dropped from v1 to reduce overlap with n8n)
- Dozzle (Docker log viewer — dropped from v1 as unnecessary)
- Screenpipe (screen memory — runs on the workstation, not the server)
- FileBrowser (web file manager)
- code-server (VS Code in browser)

None of these require changes to the tool's core logic to add.
