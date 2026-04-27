---
title: Service Filesystem Maps — Full Path Inventory
domain: linux/filesystem/services
created: 2026-04-26
last-verified: 2026-04-26
verified-against: Ubuntu 26.04, ms-s1-max-setup v0.9.0
sources:
  - url: https://docs.docker.com/config/daemon/
    date: 2026
  - url: https://cockpit-project.org/guide/latest/
    date: 2026
  - url: https://tailscale.com/kb/1278/tailscaled
    date: 2026
  - url: https://lemonade-server.ai/docs/server/configuration/
    date: 2026
  - url: https://lemonade-server.ai/docs/server/custom-models/
    date: 2026
  - url: https://fastflowlm.com/docs/instructions/cli/
    date: 2026
  - url: https://wiki.archlinux.org/title/Distrobox
    date: 2026
  - url: https://github.com/comfyanonymous/ComfyUI
    date: 2026
  - url: https://github.com/Comfy-Org/ComfyUI-Manager
    date: 2026
  - url: https://deepwiki.com/lemonade-sdk/lemonade/
    date: 2026
confidence: empirical + official-docs
volatility: medium
applicability: ms-s1-max-setup FHS overhaul
keywords: [fhs, filesystem, paths, service-maps]
lifecycle: active
---

# Service Filesystem Maps

Complete path inventory for all 12 services in ms-s1-max-setup. For each
service: every directory it creates, every file it writes, every path it
reads from. Focused on what a user would want to find, edit, or link to.

---

## Native Services

---

### 1. Lemonade Server

**Install:** `sudo apt install lemonade-server` from `ppa:lemonade-team/stable`
**Runs as:** `lemonade` system user via systemd
**Sandbox:** `ProtectHome=yes` (cannot see /home/)

#### Binaries

| Path | Purpose |
|------|---------|
| `/usr/bin/lemonade` | CLI (912 KB ELF binary, not a symlink) |
| `/usr/bin/lemonade-server` | Server entry point |
| `/usr/bin/lemond` | Daemon binary |

No `/opt/bin/` involvement. No `/etc/profile.d/lemonade.sh`.

#### Config files

| Path | Purpose | How to edit |
|------|---------|-------------|
| `/var/lib/lemonade/.cache/lemonade/config.json` | Main config (models_dir, extra_models_dir, flm.args, etc.) — 988 bytes | `sudo -u lemonade lemonade config set <key> <value>` |
| `/var/lib/lemonade/.cache/lemonade/recipe_options.json` | Recipe/backend options — 252 bytes | Auto-managed |
| `/etc/lemonade/conf.d/zz-secrets.conf` | Env var overrides (API keys, etc.) — only file in conf.d/ | `sudo` edit |
| `/usr/share/lemonade/defaults.json` | Default config shipped by package | Don't edit — overwritten on update |
| `/usr/share/lemonade-server/resources/defaults.json` | Server resource defaults | Don't edit — overwritten on update |
| `/usr/share/lemonade-server/resources/server_models.json` | Built-in model catalog (read-only package resource) | Don't edit — overwritten on update |
| `/usr/share/lemonade-server/resources/backend_versions.json` | Backend version pinning | Don't edit — overwritten on update |

No base `/etc/lemonade/lemonade.conf` exists — only the `conf.d/` drop-in directory.
No `user_models.json` exists anywhere on the filesystem.

#### Data directories

| Path | Contents | Created by |
|------|----------|------------|
| `/var/lib/lemonade/` | Service state root | Package install (postinst) |
| `/var/lib/lemonade/.cache/` | All cached data | Service first run |
| `/var/lib/lemonade/.cache/lemonade/` | Config JSON, recipe_options.json | Service first run |
| `/var/lib/lemonade/.cache/lemonade/bin/` | Backend binary directories | Backend first use / update |
| `/var/lib/lemonade/.cache/lemonade/bin/llamacpp/` | llama.cpp server binary | Auto-downloaded |
| `/var/lib/lemonade/.cache/lemonade/bin/whispercpp/` | whisper.cpp binary | Auto-downloaded |
| `/var/lib/lemonade/.cache/lemonade/bin/sd-cpp/` | Stable Diffusion C++ binary | Auto-downloaded |
| `/var/lib/lemonade/.cache/lemonade/bin/kokoro/` | Kokoro TTS binary | Auto-downloaded |
| `/var/lib/lemonade/.cache/huggingface/hub/` | Downloaded HuggingFace models | Model download |
| `/var/lib/lemonade/.cache/mesa_shader_cache/` | GPU shader cache (AMD) | Runtime — auto-managed |
| `/var/lib/lemonade/.cache/radv_builtin_shaders/` | Radeon Vulkan built-in shaders (50 partitions) | Runtime — auto-managed |
| `/var/lib/lemonade/.cache/comgr/` | AMD compiler cache (LLVM cache) | Runtime — auto-managed |
| `{extra_models_dir}` (user-configured) | Additional GGUF files (recursive scan) | User |

#### Model storage (2 confirmed sources)

1. **`models_dir`** — HuggingFace cache. Default `"auto"` resolves to
   `/var/lib/lemonade/.cache/huggingface/hub/` under systemd. Configurable.
   At time of verification (minimal use) contained: Qwen3-8B-GGUF,
   FLUX.2-klein-9B-GGUF, whisper.cpp, vae-text-encoder-for-flux, kokoro-onnx.
2. **`extra_models_dir`** — Recursive GGUF scan of a single directory.
   Models appear with `extra.` prefix. Must be outside `/home/` due to
   ProtectHome. Configurable via `lemonade config set`.

`user_models.json` does not exist on the filesystem. Manual model registration
may be in-memory only or stored within `config.json`.

#### Systemd

| Path | Purpose |
|------|---------|
| `/usr/lib/systemd/system/lemonade-server.service` | Unit file (DO NOT edit — overwritten on update) |
| `/etc/systemd/system/lemonade-server.service.d/` | Drop-in overrides (survives updates) |

#### Environment variables (set in `/etc/lemonade/conf.d/zz-secrets.conf` or additional drop-ins)

| Variable | Purpose |
|----------|---------|
| `HF_HOME` | HuggingFace hub root |
| `HF_HUB_CACHE` | HF model cache override |
| `FLM_MODEL_PATH` | FastFlowLM model directory |
| `LEMONADE_API_KEY` | Optional auth token |
| `LEMONADE_LOG_LEVEL` | Log verbosity |

#### Backend discovery

Lemonade spawns backends as subprocesses. Backend binaries are auto-downloaded
and cached at `/var/lib/lemonade/.cache/lemonade/bin/`:

| Backend dir | Purpose |
|-------------|---------|
| `llamacpp/` | llama.cpp server — GGUF model inference |
| `whispercpp/` | whisper.cpp — audio transcription |
| `sd-cpp/` | Stable Diffusion C++ — image generation |
| `kokoro/` | Kokoro — text-to-speech |

**FastFlowLM** is NOT cached here — discovered via `which flm` on PATH
(installed at `/usr/bin/flm` -> `/opt/fastflowlm/bin/flm`).

Backend version pinning: `/usr/share/lemonade-server/resources/backend_versions.json`

Each backend binds to an OS-assigned localhost port. Lemonade health-checks
at `http://localhost:<port>/health`.

#### Logs

Journald only: `journalctl -u lemonade-server`
CLI shortcut: `lemonade logs` (reads from journald — no `/var/log/lemonade/`)

#### Web UI

Assets at `/usr/share/lemonade-server/resources/web-app/` (HTML, JS bundle,
fonts, favicon). NOT compiled into the binary.

#### Package resources (`/usr/share/`)

| Path | Contents |
|------|----------|
| `/usr/share/lemonade/defaults.json` | CLI defaults |
| `/usr/share/lemonade-server/resources/` | Server resources (models, defaults, backend versions) |
| `/usr/share/lemonade-server/resources/web-app/` | Web UI (index.html, renderer.bundle.js, fonts) |
| `/usr/share/lemonade-server/resources/static/` | Legacy static assets (favicon, index.html) |
| `/usr/share/lemonade-server/examples/` | Example scripts (Python, HTML, migration) |
| `/usr/share/doc/lemonade-server/` | Debian docs, changelog, copyright |
| `/usr/share/man/man1/lemonade.1.gz` | Man pages (lemonade, lemonade-server, lemond) |

#### What's worth linking to `~/ai-stack/`

| What | Path | Why |
|------|------|-----|
| Main config | `/var/lib/lemonade/.cache/lemonade/config.json` | Edit models_dir, extra_models_dir, flm.args |
| Secrets/env overrides | `/etc/lemonade/conf.d/` | API keys, env vars |
| Systemd drop-in | `/etc/systemd/system/lemonade-server.service.d/` | ProtectHome overrides, resource limits |
| HuggingFace models | `/var/lib/lemonade/.cache/huggingface/hub/` | Browse downloaded models |
| Extra models dir | `{extra_models_dir}` (user-configured) | Place GGUF files for Lemonade to scan |

---

### 2. Docker Engine

**Install:** Official Docker apt repo (docker-ce, docker-ce-cli, containerd.io,
docker-buildx-plugin, docker-compose-plugin)

#### Config files

| Path | Purpose | How to edit |
|------|---------|-------------|
| `/etc/docker/daemon.json` | Daemon settings (data-root, log driver, registries, etc.) | `sudo` edit, then `systemctl restart docker` |
| `/etc/containerd/config.toml` | Containerd config (runtime, storage, plugins) | `sudo` edit |
| `~/.docker/config.json` | CLI auth, credential stores, plugin config | User edit |
| `~/.docker/cli-plugins/` | User-installed CLI plugins | User |

#### Data directories

| Path | Contents |
|------|----------|
| `/var/lib/docker/` | All Docker state (images, containers, volumes, networks) |
| `/var/lib/docker/overlay2/` | Image layers (overlay2 storage driver) |
| `/var/lib/docker/containers/` | Per-container config + JSON logs |
| `/var/lib/docker/volumes/` | Named volumes (`<name>/_data/`) |
| `/var/lib/docker/buildkit/` | BuildKit build cache |
| `/var/lib/containerd/` | Containerd content store, snapshots |

#### Runtime

| Path | Purpose |
|------|---------|
| `/run/docker.sock` | Docker API socket (mode 660, docker group) |
| `/run/containerd/containerd.sock` | Containerd API socket |

#### Logs

Container logs default to `/var/lib/docker/containers/<id>/<id>-json.log`.
Daemon logs via journald: `journalctl -u docker`.

#### What's worth linking to `~/ai-stack/`

| What | Path | Why |
|------|------|-----|
| Daemon config | `/etc/docker/daemon.json` | Change data-root, log rotation, registries |

---

### 3. Cockpit

**Install:** `apt install cockpit`
**Runs as:** socket-activated via systemd (cockpit.socket)

#### Config files

| Path | Purpose |
|------|---------|
| `/etc/cockpit/cockpit.conf` | Server settings (auth, branding, SSL) |
| `/etc/cockpit/ws-certs.d/` | TLS certificates (auto-generated self-signed on first run) |
| `/etc/cockpit/disallowed-users` | Login blocklist |
| `/etc/cockpit/machines.d/*.json` | Remote machine definitions |
| `/etc/pam.d/cockpit` | PAM auth chain |
| `/etc/systemd/system/cockpit.socket.d/` | Socket override (port changes) |

#### Data directories

Mostly stateless — UI assets at `/usr/share/cockpit/`.
User plugins at `~/.local/share/cockpit/`.

#### Logs

Journald: `journalctl -u cockpit.service`

#### What's worth linking to `~/ai-stack/`

| What | Path | Why |
|------|------|-----|
| Server config | `/etc/cockpit/cockpit.conf` | Auth, branding, SSL settings |
| TLS certs | `/etc/cockpit/ws-certs.d/` | Custom cert installation |

---

### 4. Tailscale

**Install:** Official Tailscale apt repo

#### Config files

| Path | Purpose |
|------|---------|
| `/etc/default/tailscaled` | Daemon flags (port, networking mode, debug) |

#### Data directories

| Path | Contents |
|------|----------|
| `/var/lib/tailscale/tailscaled.state` | Node identity, keys, tailnet info (encrypted) |
| `/var/lib/tailscale/Taildrop/` | Files received via Taildrop |
| `/var/lib/tailscale/<node>.ts.net.crt` | HTTPS cert (auto-issued by Tailscale) |
| `/var/lib/tailscale/<node>.ts.net.key` | HTTPS private key |
| `/var/lib/tailscale/log1.txt` | Current log file |
| `/var/lib/tailscale/log2.txt` | Previous log file (rotated) |

#### Runtime

| Path | Purpose |
|------|---------|
| `/run/tailscale/tailscaled.sock` | LocalAPI socket (CLI <-> daemon) |

#### What's worth linking to `~/ai-stack/`

| What | Path | Why |
|------|------|-----|
| Daemon config | `/etc/default/tailscaled` | Change flags, networking mode |
| Taildrop files | `/var/lib/tailscale/Taildrop/` | Retrieve received files |

---

### 5. FastFlowLM

**Install:** `.deb` from GitHub releases

#### Binaries

| Path | Purpose |
|------|---------|
| `/opt/fastflowlm/bin/flm` | NPU runtime binary (82 MB ELF) |
| `/usr/bin/flm` -> `/opt/fastflowlm/bin/flm` | PATH symlink |

#### Shared libraries

`/opt/fastflowlm/lib/` — 20+ model-specific `.so` files:
`libllama_npu.so`, `libqwen3_npu.so`, `libgemma_npu.so`, `libwhisper_npu.so`,
`libphi4_npu.so`, `liblfm2_npu.so`, `libgemma4e_npu.so`, etc.
Plus utility libs: `libdequant.so`, `libgemm.so`, `libmha.so`, `liblm_head.so`,
`libq4_npu_eXpress.so`.
CMake config: `/opt/fastflowlm/lib/cmake/msgpack-cxx/`

#### Config files

None — stateless CLI. All config via environment variables or Lemonade's
`flm.args` config key.

#### Data directories

| Path | Contents |
|------|----------|
| `/opt/fastflowlm/share/flm/model_list.json` | Supported model catalog (39 KB, read-only) |
| `/opt/fastflowlm/share/flm/xclbins/` | 39 model-specific dirs with precompiled NPU bitstreams (.xclbin) |

**Per-user model cache:** `~/.config/flm/`, `~/.cache/flm/`, `~/.local/share/flm/`
were all checked — **none exist yet** (FastFlowLM has been installed but not
used standalone). `FLM_MODEL_PATH` is not set. When FastFlowLM runs as a
Lemonade backend, models are downloaded to the `lemonade` user's HuggingFace
cache at `/var/lib/lemonade/.cache/huggingface/hub/`. A per-user cache may
appear once `flm` is invoked directly — standalone model storage path is
still unknown.

Configurable via `FLM_MODEL_PATH` env var.

#### Dependencies

| Path | Package |
|------|---------|
| `/opt/xilinx/xrt/` | libxrt-npu2 (XRT runtime for NPU) |

#### Device access (runtime)

- `/dev/accel/accel0` — NPU device
- `/sys/bus/pci/drivers/amdxdna/*/fw_version` — Firmware version query

#### What's worth linking to `~/ai-stack/`

Nothing yet — no per-user state exists after install (not used standalone).
When run via Lemonade, models go to the lemonade user's HuggingFace cache
(already covered under Lemonade). Revisit if standalone usage creates a
per-user cache. Xclbins and model libs are read-only package data in
`/opt/fastflowlm/`.

---

### 6. Distrobox

**Install:** `apt install distrobox podman`
**Not a service** — CLI tool only.

#### Config files

| Path | Purpose |
|------|---------|
| `~/.config/distrobox/distrobox.conf` | Container defaults (home prefix, manager) |
| `~/.distroboxrc` | Alternative config location |
| `/etc/distrobox/distrobox.conf` | System-wide defaults |
| `~/.config/containers/storage.conf` | Podman storage config (rootless) |
| `/etc/containers/storage.conf` | Podman storage config (rootful) |

#### Data directories

| Path | Contents |
|------|----------|
| `~/.local/share/containers/storage/` | Podman container images and layers (rootless) |
| `~/.local/share/containers/libpod/` | Container metadata |
| `~/dbx/<container_name>/` | Container home dirs (if DBX_CONTAINER_HOME_PREFIX set) |

#### What's worth linking to `~/ai-stack/`

Nothing — already lives in home, managed via CLI.

---

## Docker Compose Services

For compose services, the tool writes the compose file to
`{compose_dir}/{service_name}/docker-compose.yml`. All persistent data is
in named Docker volumes unless switched to bind mounts.

**Named volume host path:** `/var/lib/docker/volumes/<name>/_data/`
(requires root to browse)

---

### 7. Portainer

#### Volumes

| Volume | Container path | Contents |
|--------|---------------|----------|
| `portainer_data` | `/data` | SQLite DB, all app state, credentials |

#### Bind mounts

| Host path | Container path | Mode |
|-----------|---------------|------|
| `/var/run/docker.sock` | `/var/run/docker.sock` | rw |

#### User interaction: Web UI only. No filesystem access needed.

---

### 8. Traefik

#### Volumes: None (stateless)

#### Bind mounts

| Host path | Container path | Mode |
|-----------|---------------|------|
| `/var/run/docker.sock` | `/var/run/docker.sock` | ro |

Config is entirely CLI flags. Routes discovered from Docker labels on
other containers.

**If TLS certs are added later:** will need persistent storage for
`/letsencrypt/acme.json`.

#### User interaction: Dashboard web UI. No filesystem access needed.

---

### 9. n8n

#### Volumes

| Volume | Container path | Contents |
|--------|---------------|----------|
| `n8n_data` | `/home/node/.n8n` | SQLite DB, workflows, credentials |

#### User interaction: Web UI only. Workflows managed in browser.

---

### 10. AnythingLLM

#### Volumes

| Volume | Container path | Contents | User interaction? |
|--------|---------------|----------|-------------------|
| `anythingllm_storage` | `/app/server/storage` | DB, embeddings, workspace data | No — internal |
| `anythingllm_hotdir` | `/app/collector/hotdir` | Documents staged for import | **Yes — user drops files here** |
| `anythingllm_outputs` | `/app/collector/outputs` | Generated output files | **Yes — user retrieves files** |

**Problem:** hotdir and outputs are in named volumes (opaque to the user).
These need bind mounts to be usable.

#### In-container config

| Path | Contents |
|------|----------|
| `/app/server/storage/.env` | LLM provider configuration (set via web UI) |

#### User interaction: Web UI + filesystem (hotdir input, output retrieval).

---

### 11. Netdata

#### Volumes

| Volume | Container path | Contents | User interaction? |
|--------|---------------|----------|-------------------|
| `netdataconfig` | `/etc/netdata` | netdata.conf, alert rules | Maybe — config editing |
| `netdatalib` | `/var/lib/netdata` | Metrics database (RRD) | No — viewed via web UI |
| `netdatacache` | `/var/cache/netdata` | Ephemeral cache | No |

#### Read-only host mounts (for monitoring)

`/etc/passwd`, `/etc/group`, `/etc/localtime`, `/proc`, `/sys`,
`/etc/os-release`, `/var/log`, `/var/run/docker.sock` — all `:ro`

#### Special config

- `hostname: ms-s1-max` (hard-coded in compose body)
- `network_mode: host` (port 19999 on host network, not Docker mapping)
- `pid: host` + `SYS_PTRACE` + `SYS_ADMIN` + `apparmor:unconfined`

#### User interaction: Web UI. Config editing via `docker exec` (or bind mount).

---

## ComfyUI

**See:** `docs/comfyui-gfx1151-addendum.md` and
`docs/comfyui-gfx1151-updated-brief.md` for full layout design.

**Not a system service** — user-launched via `~/.local/bin/start-comfyui`.

#### Proposed layout (from addendum)

```
~/comfyui/
├── ComfyUI/                 # DISPOSABLE — git clone
│   ├── custom_nodes -> ../data/custom_nodes/
│   ├── models -> ../data/models/
│   ├── output -> ../data/output/
│   ├── input -> ../data/input/
│   └── user -> ../data/user/
├── python/                  # DISPOSABLE — uv venv (Python 3.13)
├── data/                    # PERSISTENT
│   ├── custom_nodes/        # All nodes (Manager-tracked + personal)
│   ├── models/              # checkpoints/, loras/, vae/, etc.
│   ├── output/              # Generated images
│   ├── input/               # Reference images
│   └── user/                # Workflows, settings, Manager config
├── scripts/env-vars.sh      # Environment variables
├── snapshots/               # Tar rollback snapshots
├── logs/                    # Session logs
└── run_amd_gpu.sh           # Launch script
```

#### Runtime paths outside the tree

| Path | Contents | Created by |
|------|----------|------------|
| `~/.config/miopen/` | Compiled GPU kernels for gfx1151 (~1-2 GB) | MIOpen on first run |
| `~/.local/bin/start-comfyui` | Launch wrapper script | Setup tool |
| `~/.local/bin/uv` | Python env manager | uv installer |

#### Device access

- `/dev/kfd` — AMD KFD (GPU compute)
- `/dev/dri/renderD128` — GPU render device

#### What's worth linking to `~/ai-stack/`

Already in home — no symlinks needed. All user interaction is direct.

---

## Verification Status

Verified on-box 2026-04-26 via `scripts/verify-fhs-paths.sh`.
Full output at `scripts/script-output.md`.

**Context:** Lemonade installed and lightly used (default config, no
customization beyond main app config). FastFlowLM installed but never
used standalone. Findings reflect post-install + minimal-use state —
additional directories/files may appear with heavier use.

### Resolved (from script output)

1. **`/opt/bin/lemonade-router`** — Does NOT exist. False claim removed.
2. **`/etc/profile.d/lemonade.sh`** — Does NOT exist. False claim removed.
3. **`/etc/lemonade/`** — EXISTS. Contains only `conf.d/zz-secrets.conf`. No base `lemonade.conf`.
4. **`/var/log/lemonade/`** — Does NOT exist. Journald only.
5. **`/var/lib/lemonade/.cache/` tree** — Fully mapped. See data directories table above. Includes GPU caches (mesa_shader_cache, radv_builtin_shaders, comgr).
6. **`server_models.json`** — Read-only package resource at `/usr/share/lemonade-server/resources/`. NOT a runtime file. **`user_models.json` does not exist anywhere.**
7. **FastFlowLM model cache** — None of `~/.config/flm/`, `~/.cache/flm/`, `~/.local/share/flm/` exist yet (never used standalone). `FLM_MODEL_PATH` not set. Models go to lemonade user's HF cache when run as Lemonade backend.
8. **`/opt/fastflowlm/`** — Fully mapped: `bin/flm` (82 MB), `lib/` (20+ model .so files + cmake), `share/flm/model_list.json` + `xclbins/` (39 model dirs with NPU bitstreams).
9. **Lemonade binary** — `/usr/bin/lemonade` is a real 912 KB ELF binary. Package ships THREE binaries: `lemonade`, `lemonade-server`, `lemond`.
10. **`dpkg -L lemonade-server`** — Full file list captured. Web UI is separate files at `/usr/share/lemonade-server/resources/web-app/`, not compiled into binary.

### Still Open

1. **Netdata:** Can `netdataconfig` volume be replaced with a bind mount without conflicts?
2. **AnythingLLM:** Does the container write anywhere outside its 3 volumes?
3. **FastFlowLM standalone:** What path does `flm` use for model downloads when NOT running via Lemonade? (Not yet tested — re-verify after first standalone use)
4. **Lemonade under heavier use:** Additional cache dirs, model registries, or log files may appear. Re-verify after extended use.
