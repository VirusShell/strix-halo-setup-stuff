---
title: FHS-Aligned Service Paths Research
domain: linux/filesystem/services
created: 2026-04-26
last-verified: 2026-04-26
verified-against: Ubuntu 26.04 (Plucky Puffin)
sources:
  - url: https://docs.docker.com/config/daemon/
    date: 2026
    note: Docker daemon config, data-root
  - url: https://cockpit-project.org/guide/latest/listen
    date: 2026
    note: Cockpit port, config, certs
  - url: https://tailscale.com/kb/1278/tailscaled
    date: 2026
    note: Tailscale state dir, flags
  - url: https://lemonade-server.ai/docs/server/configuration/
    date: 2026
    note: Lemonade config.json, models
  - url: https://fastflowlm.com/docs/instructions/cli/
    date: 2026
    note: FastFlowLM FLM_MODEL_PATH
  - url: https://wiki.archlinux.org/title/Distrobox
    date: 2026
    note: Distrobox config, Podman storage
confidence: empirical + official-docs
volatility: medium
applicability: ms-s1-max-setup FHS overhaul
keywords: [fhs, filesystem, paths, docker, cockpit, tailscale, lemonade, fastflowlm, distrobox, comfyui, portainer, traefik, n8n, anythingllm, netdata]
lifecycle: active
---

# FHS-Aligned Service Paths

Research into where each of the 12 services in ms-s1-max-setup stores its
files, what's configurable, and where things should go under FHS.

## FHS Quick Reference

| FHS Path   | Purpose                                   | Our Use                              |
|------------|-------------------------------------------|--------------------------------------|
| `/opt/`    | Self-contained third-party packages       | ComfyUI code+venv                    |
| `/srv/`    | Site-specific data served by the system   | Shared models, user-facing I/O       |
| `/var/lib/`| Persistent state data for services        | Service databases, caches            |
| `/etc/`    | Configuration files                       | Service configs, overrides           |
| `~/`       | User home — personal files                | Convenience symlinks, personal tools |

---

## Native Services

### Docker Engine

| Category     | Path                                  | Configurable?                     |
|--------------|---------------------------------------|-----------------------------------|
| Binaries     | `/usr/bin/docker`, `/usr/bin/dockerd` | No                                |
| Config       | `/etc/docker/daemon.json`             | Yes (this IS the config)          |
| Data         | `/var/lib/docker/`                    | Yes — `data-root` in daemon.json  |
| Volumes      | `/var/lib/docker/volumes/`            | Follows data-root                 |
| Containerd   | `/var/lib/containerd/`                | Yes — containerd config.toml      |
| Logs         | journald                              | Yes — `log-driver` in daemon.json |
| Systemd unit | `/lib/systemd/system/docker.service`  | Override via drop-in              |

**What users edit:** `/etc/docker/daemon.json` (data-root, log driver, runtime).
Systemd drop-in at `/etc/systemd/system/docker.service.d/`.

**Symlink candidates:** None — Docker paths are standard and well-known.

### Cockpit

| Category     | Path                                   | Configurable?                  |
|--------------|----------------------------------------|--------------------------------|
| Binaries     | `/usr/lib/cockpit/cockpit-ws`          | No                             |
| Config       | `/etc/cockpit/cockpit.conf`            | Yes                            |
| TLS certs    | `/etc/cockpit/ws-certs.d/`             | Yes                            |
| Port         | 9090 (systemd socket)                  | Yes — socket drop-in           |
| Plugins      | `/usr/share/cockpit/` (system)         | User: `~/.local/share/cockpit/`|
| Data         | None (stateless UI)                    | N/A                            |
| Logs         | journald                               | No                             |

**What users edit:** `/etc/cockpit/cockpit.conf` (auth, branding, SSL).
Port via systemd socket drop-in.

**Symlink candidates:** None — minimal config, rarely touched.

### Tailscale

| Category     | Path                                    | Configurable?                   |
|--------------|-----------------------------------------|---------------------------------|
| Binaries     | `/usr/bin/tailscale`, `/usr/sbin/tailscaled` | No                         |
| Config       | `/etc/default/tailscaled`               | Yes (env vars for daemon)       |
| State        | `/var/lib/tailscale/`                   | Yes — `--state`/`--statedir`    |
| Certs        | `/var/lib/tailscale/certs/`             | Follows statedir                |
| Taildrop     | `/var/lib/tailscale/files/`             | Follows statedir                |
| Socket       | `/run/tailscale/tailscaled.sock`        | No                              |
| Logs         | journald                                | Systemd override                |

**What users edit:** `/etc/default/tailscaled` (port, flags).
Systemd unit override for log level.

**Symlink candidates:** None — rarely touched after initial `tailscale up`.

### Lemonade Server

| Category     | Path                                              | Configurable?                    |
|--------------|---------------------------------------------------|----------------------------------|
| Binaries     | `/usr/bin/lemonade`, `lemonade-server`, `lemond`   | No                               |
| Config       | `/var/lib/lemonade/.cache/lemonade/config.json`    | Yes — `lemonade config set`      |
| Secrets/env  | `/etc/lemonade/conf.d/zz-secrets.conf`             | Yes — sudo edit                  |
| Models (HF)  | `/var/lib/lemonade/.cache/huggingface/hub/`        | Limited (HF cache path)          |
| Extra models | User-configured via `extra_models_dir`             | Yes — key config option          |
| Backends     | `/var/lib/lemonade/.cache/lemonade/bin/`           | No — auto-downloaded             |
| Package data | `/usr/share/lemonade-server/resources/`            | No — overwritten on update       |
| Systemd unit | `/usr/lib/systemd/system/lemonade-server.service`  | Override via drop-in             |
| Service user | `lemonade` (system user)                           | No                               |
| Logs         | journald (`lemonade logs` shortcut)                | No                               |

**ProtectHome constraint:** The systemd unit runs with `ProtectHome=yes`,
meaning `/home/` is invisible to the service. Models MUST be outside `~`.

**What users edit:**
- Config: `sudo -u lemonade lemonade config set <key> <value>`
  (writes to `/var/lib/lemonade/.cache/lemonade/config.json`)
- Secrets: `/etc/lemonade/conf.d/zz-secrets.conf` (API keys, env overrides)
- Systemd drop-in: `/etc/systemd/system/lemonade-server.service.d/`
- `extra_models_dir`: Points to wherever shared models live

**Symlink candidates:**
- `~/ai-stack/lemonade/config.json` -> `/var/lib/lemonade/.cache/lemonade/config.json`
- `~/ai-stack/lemonade/conf.d/` -> `/etc/lemonade/conf.d/`

### FastFlowLM

| Category     | Path                                         | Configurable?                    |
|--------------|----------------------------------------------|----------------------------------|
| Binaries     | `/opt/fastflowlm/bin/flm` -> `/usr/bin/flm` | No                               |
| Libraries    | `/opt/fastflowlm/lib/` (20+ model .so files) | No                              |
| NPU bitstreams | `/opt/fastflowlm/share/flm/xclbins/` (39 models) | No                        |
| Model catalog | `/opt/fastflowlm/share/flm/model_list.json` | No                              |
| Config       | None (stateless CLI)                          | N/A                             |
| Models       | Via Lemonade's HF cache when run as backend   | `FLM_MODEL_PATH` env var        |
| Memlock      | `/etc/security/limits.conf`                   | Yes (system-wide)               |
| Logs         | stdout/stderr (captured by Lemonade)          | No                              |

**Integration:** Lemonade discovers `flm` on PATH and spawns it as a
subprocess. No separate service or state to manage. No per-user model
cache directory exists yet (never used standalone) — when run as a
Lemonade backend, models go through Lemonade's HuggingFace cache.

**What users edit:** `FLM_MODEL_PATH` env var (if models stored elsewhere).
`/etc/security/limits.conf` for memlock (standalone usage).

**Symlink candidates:** None currently — revisit if standalone usage
creates a per-user cache.

### Distrobox

| Category      | Path                                         | Configurable?                 |
|---------------|----------------------------------------------|-------------------------------|
| Binaries      | `/usr/bin/distrobox`                          | No                            |
| Config        | `~/.config/distrobox/distrobox.conf`          | Yes                           |
| System config | `/etc/distrobox/distrobox.conf`               | Yes                           |
| Containers    | `~/.local/share/containers/storage` (rootless)| Yes — Podman `storage.conf`   |
| Container home| `~/dbx/$name/` (if DBX_CONTAINER_HOME_PREFIX) | Yes — distrobox.conf          |

**What users edit:** `~/.config/distrobox/distrobox.conf` (home prefix,
container manager). Podman `~/.config/containers/storage.conf` (storage loc).

**Symlink candidates:** None — already lives in user home.

---

## Docker Compose Services

Named Docker volumes store data inside `/var/lib/docker/volumes/<name>/_data/`.
This is opaque — you can't browse it without root, can't drop files in, can't
back it up without `docker cp` or `docker run --volumes-from`. Bind mounts
expose data at known host paths instead.

**Whether this matters depends on if you interact with the data via the
filesystem.** Most compose services are web-UI-only — the data being hidden
in Docker volumes is fine.

### Portainer

| Category     | Container Path             | Current Mount          | Filesystem interaction? |
|--------------|----------------------------|------------------------|------------------------|
| State/DB     | `/data`                    | `portainer_data` (vol) | No — web UI only       |
| Docker socket| `/var/run/docker.sock`     | bind mount             | N/A                    |

**Verdict: Fine as-is.** All config is database-driven via web UI.

### Traefik

| Category     | Container Path             | Current Mount          | Filesystem interaction? |
|--------------|----------------------------|------------------------|------------------------|
| Docker socket| `/var/run/docker.sock`     | bind mount (ro)        | N/A                    |
| TLS certs    | `/letsencrypt/`            | (not configured)       | Only if TLS added      |
| Static config| (CLI flags)                | (none)                 | No                     |

**Verdict: Fine as-is.** Currently stateless. If TLS certs are added later,
they'd need persistent storage — a bind mount to a host path at that point.

### n8n

| Category     | Container Path             | Current Mount          | Filesystem interaction? |
|--------------|----------------------------|------------------------|------------------------|
| DB + state   | `/home/node/.n8n`          | `n8n_data` (vol)       | No — web UI only       |

**Verdict: Fine as-is.** Workflows managed in-browser. Backup via
`docker volume` commands if needed.

### AnythingLLM

| Category     | Container Path              | Current Mount              | Filesystem interaction?   |
|--------------|-----------------------------|----------------------------|--------------------------|
| Storage/DB   | `/app/server/storage`       | `anythingllm_storage` (vol)| No — internal DB          |
| Hotdir input | `/app/collector/hotdir`     | `anythingllm_hotdir` (vol) | **Yes — user drops docs** |
| Outputs      | `/app/collector/outputs`    | `anythingllm_outputs` (vol)| **Yes — user retrieves**  |

**Verdict: Needs bind mounts for hotdir and outputs.** Users need to drop
documents into hotdir and retrieve generated files from outputs. These are
currently buried in Docker volumes. The storage/DB volume can stay as-is
(internal state, web-UI-managed).

### Netdata

| Category     | Container Path       | Current Mount           | Filesystem interaction?       |
|--------------|----------------------|-------------------------|-------------------------------|
| Config       | `/etc/netdata`       | `netdataconfig` (vol)   | Maybe — port/alert config     |
| Metrics DB   | `/var/lib/netdata`   | `netdatalib` (vol)      | No — viewed via web UI        |
| Cache        | `/var/cache/netdata` | `netdatacache` (vol)    | No — ephemeral                |

**Verdict: Mostly fine.** Config could benefit from a bind mount if the user
wants to edit `netdata.conf` without `docker exec`. Metrics DB and cache
are fine hidden. This is a convenience question, not a necessity.

---

## ComfyUI (Native — Special Case)

See `docs/comfyui-gfx1151-addendum.md` and `docs/comfyui-gfx1151-updated-brief.md`
for the full layout design and rationale.

ComfyUI is a self-contained third-party app (not from apt) with heavy user
interaction. It has a clear **disposable/persistent** split:

**Disposable (nuke and rebuild):** ComfyUI git clone, Python venv
**Persistent (must survive reinstall):** custom_nodes, models, output, input,
user settings/workflows

The proposed layout (from addendum) uses a `data/` subdirectory for all
persistent state, with symlinks from the clone into `data/`:

```
~/comfyui/                          # Root
├── ComfyUI/                        # DISPOSABLE — git clone
│   ├── custom_nodes -> ../data/custom_nodes/
│   ├── models -> ../data/models/
│   ├── output -> ../data/output/
│   ├── input -> ../data/input/
│   └── user -> ../data/user/
├── python/                         # DISPOSABLE — uv venv
├── data/                           # PERSISTENT
│   ├── custom_nodes/
│   ├── models/ (checkpoints/, loras/, vae/, etc.)
│   ├── output/
│   ├── input/
│   └── user/
├── snapshots/
└── run_amd_gpu.sh
```

**Current template** (`comfyui.toml`) uses a different layout (`venvs/comfyui/`,
`scripts/env-vars.sh`, flat symlinks). The template needs updating to match the
addendum layout — but that's a separate task from FHS.

**FHS considerations:**
- The whole tree lives in `~/comfyui/` currently. ComfyUI is run as the user
  (not a system service), so `~` is correct — no system service needs to read it.
- `/opt/` would be FHS-correct for the code, but since it's user-launched and
  user-modified (custom_nodes, env vars, launch flags), `~` avoids permission
  complexity. This is fine per FHS — it's personal tooling, not a system service.
- `extra_model_paths.yaml` has been **rejected** (see addendum section 6).
  Symlinks from clone into persistent storage are the approach.
- GPU kernel cache at `~/.config/miopen/` is auto-managed, stays in home.
- Launch script at `~/.local/bin/start-comfyui` is the standard user-binary path.

**Model sharing between ComfyUI and Lemonade:** Not practical — different
formats (safetensors vs. GGUF). Each manages its own models.

**Open question (from brief):** Whether `data/models/` should live locally
or be symlinked to a shared path. Layout decision, not a technical constraint.

---

## Models

### Where each service stores models by default

| Service    | Supported Formats                    | Default Location                             | Configurable?                    |
|------------|--------------------------------------|----------------------------------------------|----------------------------------|
| Lemonade   | GGUF, HuggingFace                    | `/var/lib/lemonade/.cache/huggingface/hub/`  | Yes — `extra_models_dir`         |
| ComfyUI    | safetensors, .ckpt, GGUF (via nodes) | `~/comfyui/data/models/` (per addendum)      | Yes — symlinks, extra_model_paths|
| FastFlowLM | HuggingFace (via flm)                | Via Lemonade's HF cache (standalone not yet tested) | Yes — `FLM_MODEL_PATH` env var   |
| AnythingLLM| None local (LLM client)              | N/A — connects to external API endpoints     | N/A                              |

### Notes

- **ComfyUI can use GGUF** via custom nodes — there is potential format
  overlap with Lemonade's model library.
- **AnythingLLM** is an LLM client, not a model host. It connects to any
  OpenAI-compatible endpoint (Lemonade, Ollama, OpenAI, etc.).
- **Lemonade** functions as both a web UI and an API endpoint that other
  tools can connect to.
- **Shared model storage** may make sense once usage patterns are clear —
  both Lemonade and ComfyUI can read GGUF, and both support configurable
  model paths. To be decided based on actual use, not upfront assumptions.

---

## Convenience Symlink Candidates

Based on what actually requires filesystem interaction:

| Symlink                              | Target                                              | Why                          |
|--------------------------------------|------------------------------------------------------|------------------------------|
| `~/ai-stack/lemonade/config.json`    | `/var/lib/lemonade/.cache/lemonade/config.json`      | Edit model config            |
| `~/ai-stack/anythingllm/hotdir/`     | (bind mount path, TBD)                               | Drop documents for import    |
| `~/ai-stack/anythingllm/outputs/`    | (bind mount path, TBD)                               | Retrieve generated files     |

ComfyUI already lives in `~/comfyui/` — no symlink needed, it's already home.

Things NOT worth symlinking:
- Docker, Cockpit, Tailscale, FastFlowLM, Distrobox — standard system paths, rarely touched
- Portainer, Traefik, n8n — interact via web UI, not filesystem
- Service state in `/var/lib/` — managed by the service, not the user
