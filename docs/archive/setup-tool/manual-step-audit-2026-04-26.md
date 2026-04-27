> **SUPERSEDED** — 7/9 findings shipped in v0.10.0, headless removed, n8n hostname dropped. Retained for audit history.

# Manual Step Audit — 2026-04-26

Audit of all 12 service templates and core modules for the "tell don't do"
anti-pattern: places where the tool tells the user to do something manually
that it could automate.

## High Priority

### 1. Lemonade: doesn't auto-start the service
- **File:** `ms-s1-max-setup/templates/native/lemonade.toml`
- **Problem:** Template installs the package but post_install_notes say
  "Start the server: `sudo systemctl enable --now lemonade-server`".
- **Fix:** Add native step: `["sudo", "systemctl", "enable", "--now", "lemonade-server"]`
  with `skip_if = ["systemctl", "is-active", "--quiet", "lemonade-server.service"]`.
  Update post_install_notes to reflect auto-start.

### 2. Lemonade: doesn't auto-configure model directory
- **File:** `ms-s1-max-setup/templates/native/lemonade.toml`
- **Problem:** Notes say to manually run
  `sudo -u lemonade lemonade config set extra_models_dir {infra_root}/models`.
- **Fix:** Add optional native step for the config set command. Add a
  non-optional restart step after it (harmless if config wasn't changed).
  Update post_install_notes to remove manual instructions.

### 3. Docker install doesn't add render/video groups
- **File:** `ms-s1-max-setup/lib/compose.py` (ensure_docker, ~line 63-67)
- **Problem:** Only tries `usermod -aG docker`. The `render` and `video`
  groups (needed for GPU) are only reachable via Host -> User Groups menu.
  `host.add_user_groups()` handles all three but is never called from the
  Docker install flow.
- **Fix:** Replace the single usermod call in compose.py with a loop over
  `["docker", "render", "video"]`, using `detect.user_in_group()` to skip
  groups the user already has.

### 4. Docker install doesn't warn about logout
- **File:** `ms-s1-max-setup/lib/compose.py` (ensure_docker, ~line 70)
- **Problem:** After adding docker group, no message about needing to
  log out/in. Compare `host.py:681` which does warn.
- **Fix:** Add logout warning after group additions. Only show if at least
  one group was actually added.

### 5. FastFlowLM: Lemonade restart doesn't check if Lemonade is installed
- **File:** `ms-s1-max-setup/templates/native/fastflowlm.toml` (line 79-81)
- **Problem:** Optional step says "(Skip if Lemonade is not installed)" —
  puts the burden on the user to know. If they say yes and Lemonade isn't
  there, systemctl errors.
- **Fix:** Add `skip_if = ["bash", "-c", "! systemctl cat lemonade-server.service >/dev/null 2>&1"]`
  so the prompt only appears when Lemonade is actually installed.

### 6. Headless mode refuses instead of offering inline switch
- **Files:** `ms-s1-max-setup/lib/host.py` (~line 488-490), `ms-s1-max-setup/setup.py` (~line 91)
- **Problem:** When mode is "desktop", headless setup says "change mode in
  Settings" and exits. Should offer to switch inline.
- **Fix:** Replace the refusal with `prompt_yes_no("Switch to headless mode
  and proceed?")`. Requires adding `tool_root` parameter to
  `configure_headless()` signature (currently only takes `cfg`).

## Medium Priority

### 7. Traefik: no port 80/443 availability check
- **Files:** `ms-s1-max-setup/lib/services.py`, `ms-s1-max-setup/templates/docker-compose/traefik.toml`
- **Problem:** Compose blindly binds 80/443. If occupied, docker compose
  fails with a cryptic error. Tool already has `detect.port_in_use()`.
- **Fix:** Add `required_ports` field to template schema. Check before
  install; block with clear message if occupied.

### 8. n8n: hard-coded localhost hostname
- **Files:** `ms-s1-max-setup/lib/compose.py`, `ms-s1-max-setup/templates/docker-compose/n8n.toml`
- **Problem:** `N8N_HOST=localhost` and `WEBHOOK_URL=http://localhost:{port}/`
  are baked in. Remote access (e.g., Tailscale) requires manual editing.
- **Fix:** Extend compose body substitution to use full `_template_ctx()`
  (currently uses a hardcoded subset). Add `[vars]` to n8n.toml with
  defaults. Interactive hostname prompt can come later.

### 9. ComfyUI: hard-coded garbage_collection_threshold
- **Files:** `ms-s1-max-setup/lib/services.py`, `ms-s1-max-setup/templates/native/comfyui.toml`
- **Problem:** env-vars.sh hard-codes `garbage_collection_threshold:0.8`.
  On 128GB+ systems, 0.9 is better. Tool has `detect.total_memory_gb()`.
- **Fix:** Add `gc_threshold` to `_template_ctx()` (computed from memory).
  Use `{gc_threshold}` in the env-vars.sh content.

## Also Found (lower priority)

- **Netdata:** hard-coded `hostname: ms-s1-max` in compose body; port 19999
  not configurable via template (network_mode: host).
- **Traefik:** `--api.insecure=true` hard-coded with no production warning
  prompt.
- **compose.py:41** — if docker template is missing, tells user to install
  manually instead of offering alternatives.
- **setup.py:264** — infra_root migration says "mv manually" (deferred to
  FHS overhaul).
- **setup.py:279** — distrobox redeploy after root change says "go to
  Services menu" (deferred to FHS overhaul).

## Docker template: already fixed
- `docker.toml` now has `["sudo", "usermod", "-aG", "docker", "{user}"]`
  step and `{user}` template variable added to `_template_ctx()`.
  Committed in `6a2920c`. The compose.py group handling (finding 3/4)
  is a separate issue for the ensure_docker() fallback path.
