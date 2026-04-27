> **SUPERSEDED** — Findings baked into service templates. Retained for sourcing notes.

# Service Research — Install Methods & Default Ports

> Research date: **2026-04-20**
>
> This document captures the install methods, default ports, and compose/config
> values used by the `ms-s1-max-setup` tool's service templates. It is
> development artifact, not a user-facing doc.
>
> **Sourcing note.** Web access (WebFetch/WebSearch) was unavailable during the
> research phase. Values below are drawn from two inputs:
>
> 1. **User-supplied verified port table** (April 2026) — the authoritative
>    source for default ports. Reproduced below.
> 2. **Well-known stable upstream install methods** — apt repo commands,
>    official install scripts, and Docker Hub image names that have been stable
>    across multiple upstream versions. These are the values baked into the
>    templates.
>
> Anything that could not be confirmed from those two inputs is flagged
> `NEEDS ON-DEVICE VERIFICATION` — intended to be validated the first time
> the tool runs against a real MS-S1 MAX.

---

## Summary Table

| # | Service | Template Category | Default Port | Install Basis |
|---|---|---|---|---|
| 1 | Docker Engine | native | — | Official apt repo per docs.docker.com (stable pattern) |
| 2 | Tailscale | native | — | Official install.sh from tailscale.com (stable pattern) |
| 3 | Traefik | docker-compose | 80 / 443 / 8080 | `traefik:v3.1` image; minimal local reverse-proxy config |
| 4 | Portainer | docker-compose | 9443 | `portainer/portainer-ce:latest` |
| 5 | Lemonade Server | native | 13305 | **NEEDS ON-DEVICE VERIFICATION** — installer URL |
| 6 | ComfyUI (kyuz0) | distrobox | 8188 | **NEEDS ON-DEVICE VERIFICATION** — exact image tag |
| 7 | AnythingLLM | docker-compose | 3001 | `mintplexlabs/anythingllm` |
| 8 | n8n | docker-compose | 5678 | `docker.n8n.io/n8nio/n8n` |
| 9 | Netdata | docker-compose | 19999 | `netdata/netdata` |
| 10 | Cockpit | native | 9090 | `apt install cockpit` (universe) |

---

## User-Supplied Verified Port Table

From 2026-04-20:

> | Service | Default Port | Verified Source | Notes |
> |---|---|---|---|
> | **Lemonade Server** | **13305** | Lemonade v10.1 release notes, server config docs | Changed from 8000 in v10.1 (April 2026). Old port still referenced in some third-party guides. |
> | **ComfyUI** | **8188** | ComfyUI server config docs, community standard | Desktop version uses 8000, but the web/portable/server version (which is what distrobox runs) uses 8188. |
> | **Portainer CE** | **9443** | Well-established upstream default | HTTPS. Changed from 9000 (HTTP) in Portainer v2.x. Don't use 9000. |
> | **Traefik** | **80 / 443 / 8080** | Traefik docs | 80=HTTP entrypoint, 443=HTTPS entrypoint, 8080=dashboard API. |
> | **AnythingLLM** | **3001** | AnythingLLM Docker docs | Confirmed across official docs, docker-compose examples, and community guides. |
> | **n8n** | **5678** | n8n standard | Long-established default. |
> | **Netdata** | **19999** | Netdata standard | Long-established default. |
> | **Cockpit** | **9090** | Cockpit standard | Long-established default. Serves HTTPS by default. |
> | **Tailscale** | N/A | — | VPN daemon, not a web service. No port to configure. |
> | **Docker Engine** | N/A | — | Daemon, not a web service. No port to configure. |

---

## 1. Docker Engine

**Install basis.** Official Docker Inc. apt repository for Ubuntu. This
pattern has been stable across Ubuntu releases from 20.04 onward.

**Install steps (as used in `templates/native/docker.toml`):**

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y \
  docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
```

**Post-install notes.**
- User must be in the `docker` group to run `docker` without `sudo`
  (handled by Host → User Groups menu item).
- `docker compose` is the v2 plugin; `docker-compose` (v1) is deprecated.
- On fresh systems, logout/login is required for group changes to apply.

---

## 2. Tailscale

**Install basis.** Official one-liner install script from
`https://tailscale.com/install.sh`. Stable URL, stable behavior.

**Install steps:**

```bash
curl -fsSL https://tailscale.com/install.sh | sh
```

**Post-install notes.**
- The tool does **not** run `tailscale up`. That step is interactive
  (opens a browser or prints an auth URL) and is left to the user.
- Inform user after install: run `sudo tailscale up` when ready to connect.

---

## 3. Traefik (Docker Compose)

**Install basis.** `traefik:v3.1` — the v3 major has been stable for over a
year and is the current recommended production version.

**Default ports.** 80 (HTTP entrypoint), 443 (HTTPS entrypoint), 8080
(dashboard API, insecure mode — acceptable for a local private network only).

**Compose template.** Minimal self-discovery reverse-proxy for other Docker
services. Dashboard is in insecure mode for simplicity; production use should
replace with a basic-auth middleware.

```yaml
services:
  traefik:
    image: traefik:v3.1
    container_name: traefik
    restart: unless-stopped
    command:
      - "--api.insecure=true"
      - "--providers.docker=true"
      - "--providers.docker.exposedbydefault=false"
      - "--entrypoints.web.address=:80"
      - "--entrypoints.websecure.address=:443"
    ports:
      - "80:80"
      - "443:443"
      - "{port}:8080"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
```

Primary tool-managed port: the dashboard (8080). HTTP/HTTPS ports 80/443
are standard and not overridden via the template's `{port}` substitution.

---

## 4. Portainer CE (Docker Compose)

**Install basis.** `portainer/portainer-ce:latest`. The CE (Community
Edition) tag is the canonical free-tier image.

**Default port.** 9443 (HTTPS only since v2.x — do not expose 9000).

**Compose template:**

```yaml
services:
  portainer:
    image: portainer/portainer-ce:latest
    container_name: portainer
    restart: unless-stopped
    ports:
      - "{port}:9443"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - portainer_data:/data

volumes:
  portainer_data:
```

---

## 5. Lemonade Server (Native)

**Default port.** 13305 (per v10.1 release notes, April 2026).

**Install basis.** `NEEDS ON-DEVICE VERIFICATION.` The Lemonade Server
project is under active development by AMD. The install method (likely a
bash script from `lemonade-server.ai` or a release artifact from the GitHub
repo) has evolved. The template uses a placeholder install command and the
tool prints instructions for the user to run the correct installer manually.

**Template strategy.** Rather than hard-code an unverified URL, the template's
`native.steps` is a single `echo` that tells the user to visit
`https://lemonade-server.ai/` for the current installer, then the tool's
post-install check verifies `lemonade` is on PATH before marking it
installed. This is honest and avoids a broken automated install.

**Port-change flag.** Once installed, Lemonade accepts `--port N` on its
start command line. Users are informed in post-install notes.

---

## 6. ComfyUI via kyuz0 distrobox toolbox

**Default port.** 8188 (web/server variant).

**Install basis.** `NEEDS ON-DEVICE VERIFICATION.` kyuz0 maintains a family
of AMD ROCm-ready toolbox images under
`ghcr.io/kyuz0/amd-strix-halo-toolboxes`. The exact tag for ComfyUI
(e.g. `:comfyui`, `:comfyui-rocm`, or a date-stamped release) needs to be
confirmed against the repository on first use.

**Template strategy.** The template uses `ghcr.io/kyuz0/amd-strix-halo-toolboxes:comfyui`
as the assumed tag with a post-install note asking the user to verify on
first run. If the tag is wrong, `distrobox create` fails visibly — no silent
corruption possible.

---

## 7. AnythingLLM (Docker Compose)

**Install basis.** `mintplexlabs/anythingllm` — the official Mintplex Labs image.

**Default port.** 3001 (HTTP).

**Compose template.** Minimal single-container setup with a named volume
for storage, per the upstream compose example.

```yaml
services:
  anythingllm:
    image: mintplexlabs/anythingllm:latest
    container_name: anythingllm
    restart: unless-stopped
    environment:
      - STORAGE_DIR=/app/server/storage
    ports:
      - "{port}:3001"
    volumes:
      - anythingllm_storage:/app/server/storage
      - anythingllm_hotdir:/app/collector/hotdir
      - anythingllm_outputs:/app/collector/outputs
    cap_add:
      - SYS_ADMIN

volumes:
  anythingllm_storage:
  anythingllm_hotdir:
  anythingllm_outputs:
```

---

## 8. n8n (Docker Compose)

**Install basis.** `docker.n8n.io/n8nio/n8n` — the current official registry
as of the 1.x line. (`n8nio/n8n` on Docker Hub is still mirrored but the
official registry is preferred.)

**Default port.** 5678.

**Compose template:**

```yaml
services:
  n8n:
    image: docker.n8n.io/n8nio/n8n:latest
    container_name: n8n
    restart: unless-stopped
    ports:
      - "{port}:5678"
    environment:
      - N8N_HOST=localhost
      - N8N_PORT=5678
      - N8N_PROTOCOL=http
      - WEBHOOK_URL=http://localhost:{port}/
      - GENERIC_TIMEZONE=UTC
    volumes:
      - n8n_data:/home/node/.n8n

volumes:
  n8n_data:
```

Users running behind Tailscale or Traefik should adjust `N8N_HOST`,
`WEBHOOK_URL`, and `N8N_PROTOCOL` post-install.

---

## 9. Netdata (Docker Compose)

**Install basis.** `netdata/netdata` — the official Netdata agent image.
The host-mount set below is lifted from Netdata's own docker-compose
example for Linux hosts.

**Default port.** 19999.

**Compose template:**

```yaml
services:
  netdata:
    image: netdata/netdata:latest
    container_name: netdata
    hostname: ms-s1-max
    restart: unless-stopped
    pid: host
    network_mode: host
    cap_add:
      - SYS_PTRACE
      - SYS_ADMIN
    security_opt:
      - apparmor:unconfined
    volumes:
      - netdataconfig:/etc/netdata
      - netdatalib:/var/lib/netdata
      - netdatacache:/var/cache/netdata
      - /etc/passwd:/host/etc/passwd:ro
      - /etc/group:/host/etc/group:ro
      - /etc/localtime:/etc/localtime:ro
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
      - /etc/os-release:/host/etc/os-release:ro
      - /var/log:/host/var/log:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro

volumes:
  netdataconfig:
  netdatalib:
  netdatacache:
```

Because Netdata uses `network_mode: host`, the template's `{port}` value
is informational only — the port is controlled by Netdata's own config
(default 19999, changed in `/etc/netdata/netdata.conf`).

---

## 10. Cockpit (Native)

**Install basis.** `apt install cockpit` — in the `universe` repo on
Ubuntu 24.04+ (enabled by default).

**Default port.** 9090 (HTTPS, via `cockpit.socket`).

**Install steps:**

```bash
sudo apt-get install -y cockpit
sudo systemctl enable --now cockpit.socket
```

**Port-change recipe (for templates to emit if port is overridden):**

```bash
sudo mkdir -p /etc/systemd/system/cockpit.socket.d
sudo tee /etc/systemd/system/cockpit.socket.d/listen.conf > /dev/null <<EOF
[Socket]
ListenStream=
ListenStream={port}
EOF
sudo systemctl daemon-reload
sudo systemctl restart cockpit.socket
```

---

## Known Unknowns / On-Device Verification Needed

- **Lemonade Server installer URL.** The template prints instructions to
  visit `https://lemonade-server.ai/` and install manually, rather than
  running an unverified download. First person to run the tool on a real
  MS-S1 MAX should confirm the correct automated install command and
  update `templates/native/lemonade.toml`.
- **kyuz0 distrobox image tag.** The template assumes
  `ghcr.io/kyuz0/amd-strix-halo-toolboxes:comfyui`. If the tag differs
  (e.g. the repo uses dated tags), `distrobox create` will fail loudly and
  the operator can correct the template.

Both are recorded with `NEEDS ON-DEVICE VERIFICATION` comments in their
template files so the fix path is obvious.
