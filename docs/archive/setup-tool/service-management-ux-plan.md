> **SUPERSEDED** — Shipped in v0.7.0. Retained for design rationale.

# Plan: Better UX for Already-Installed Services

## Context

When a user selects an already-installed service from the Services menu, the tool shows a dead-end message ("Re-installing via this tool is not currently supported") with no actionable options. This forces the user to leave the tool and figure out removal commands on their own. The fix replaces this with an in-line action menu (redeploy / update / uninstall / back) and adds a bulk "Update All" option to the Services menu.

## Changes

### 1. `lib/config.py` — Add `unmark_installed()`

Add after `mark_installed()` (line 137):

```python
def unmark_installed(tool_root: Path, state: dict, service_name: str) -> dict:
    installed = state.get("installed", {})
    installed.pop(service_name, None)
    save_state(tool_root, state)
    return state
```

Mirrors `mark_installed()`. Called after successful uninstall or before redeploy reinstall.

---

### 2. `lib/compose.py` — Add `update_compose_service()` and `uninstall_compose_service()`

**`update_compose_service(svc, tool_root, cfg)`** — Locates existing compose file at `{infra_root}/core/{name}/docker-compose.yml`, runs `docker compose pull` then `docker compose up -d`. No YAML rewrite — just image refresh + restart. Returns `bool`.

**`uninstall_compose_service(svc, tool_root, cfg, *, remove_data=False)`** — Locates compose file, runs `docker compose down` (with `-v` if `remove_data`). Returns `bool`. Does NOT delete the compose directory from disk (the YAML stays for potential redeploy).

Both functions reuse the same path logic as `install_compose_service()`: `infra_root / "core" / svc.name / filename`.

---

### 3. `lib/services.py` — Add `update_service()`, `uninstall_service()`, modify `install_service()`

#### 3a. `update_service(svc, tool_root, cfg, state) -> bool`

Dispatch by `svc.install_method`:
- **docker-compose**: Call `compose.update_compose_service()`
- **native**: Run `sudo apt-get update && sudo apt-get install --only-upgrade -y <packages>` using packages from `svc.native.get("uninstall", {}).get("packages", [])`. If no packages listed, fall back to a general `sudo apt-get upgrade -y` with a note.
- **distrobox**: Run `distrobox upgrade <container_name>`

#### 3b. `uninstall_service(svc, tool_root, cfg, state) -> bool`

Dispatch by `svc.install_method`:
- **docker-compose**: Prompt "Also remove data volumes? [y/N]", then call `compose.uninstall_compose_service(remove_data=answer)`.
- **native**: Read `svc.native.get("uninstall", {})`. If it has `packages`, run `sudo apt-get remove -y <packages>`. If it has a `warn` string, show it first and require confirmation. If no uninstall section, print "Automated removal not available" with a pointer to the template file.
- **distrobox**: Run `distrobox stop <name> --yes` then `distrobox rm <name> --force`.

#### 3c. Modify `install_service()` — Replace dead-end guard (lines 234-241)

Three distinct paths based on service state:

**Path A — Not installed**: Existing install flow (unchanged).

**Path B — Tracked (in state.toml)**: Show the action menu:

```
[i] Portainer: installed 2026-04-21; running (docker)

Action (update / redeploy / uninstall / back) [back]:
```

Using existing `ui.prompt_choice()`. Then dispatch:
- **back**: Return immediately (covers accidental selection).
- **update**: Call `update_service()`. Show result. Return.
- **uninstall**: Confirm with `prompt_yes_no()`. Call `uninstall_service()`. On success, call `config_mod.unmark_installed()`. Return.
- **redeploy**: Confirm with `prompt_yes_no("This will remove and reinstall. Continue?")`. Call `uninstall_service(remove_data=False)`. On failure, abort. On success, `unmark_installed()`, then fall through to the existing install flow (port resolution -> confirm -> dispatch to installer).

**Path C — Untracked (detected via live probes but not in state.toml)**: Show an adopt prompt instead of the action menu:

```
[i] Tailscale: active (tailscaled.service) (untracked -- installed outside this tool)

This service was detected but is not managed by this tool.
Track it? This enables update, redeploy, and uninstall. [y/N]
```

If yes, call `config_mod.mark_installed()` and return to the Services menu. The service now shows as tracked, and selecting it again will show the Path B action menu. If no, return to menu — no dead end, just a clean opt-out.

This keeps the action menu limited to services the tool is confident it can manage, and gives the user an explicit opt-in step. The adopt action is just a `mark_installed()` call — no new infrastructure.

**`DetectedStatus` change**: Add a `tracked` field (bool) to distinguish Path B from Path C. Currently `is_installed` is True for both. The new field is `True` when the service has a `state.toml` entry, `False` when only live probes detected it.

**Docker dependency guard**: Before uninstalling or redeploying the `docker` service, check if any docker-compose services are tracked in state. If so, warn and require explicit confirmation ("Docker Engine is required by N compose-based services: Portainer, n8n, ..."). This applies to both individual uninstall and bulk operations.

---

### 4. `setup.py` — Add "Update All" to Services menu

In `run_services_menu()`, add `("u", "Update All Installed", ...)` before the `("b", "Back")` entry.

New function `run_bulk_update(tool_root, cfg, state, templates)`:
1. Collect all templates where `detect_status()` is both installed and tracked. Untracked services are excluded — adopt them first via the individual service flow.
2. If none, show info and return.
3. Show numbered list of what will be updated.
4. Prompt "Update N services? [y/N]".
5. Iterate, calling `services_mod.update_service()` for each. Print `[1/N] Updating Portainer...` progress.
6. For native services, run one `sudo apt-get update` before the batch rather than per-service.
7. Show summary: N succeeded, M failed (list failures).

---

### 5. Native templates — Add `[native.uninstall]` sections

Each template gets an optional `[native.uninstall]` table with `packages` (list of apt package names).

| Template | `packages` | `warn` |
|---|---|---|
| `cockpit.toml` | `["cockpit"]` | -- |
| `tailscale.toml` | `["tailscale"]` | -- |
| `lemonade.toml` | `["lemonade-server"]` | -- |
| `distrobox.toml` | `["distrobox", "podman"]` | "Removing podman will break any running distrobox containers." |
| `docker.toml` | `["docker-ce", "docker-ce-cli", "containerd.io", "docker-buildx-plugin", "docker-compose-plugin"]` | (handled by Docker dependency guard in code, not template warn) |

The `ServiceTemplate` dataclass doesn't need changes -- `native` is already a `dict` that stores the full `[native.*]` tree from TOML. The uninstall section is accessed as `svc.native.get("uninstall", {})`.

---

### 6. Version bump

Bump `TOOL_VERSION` in `lib/config.py` and update `CHANGELOG.md` -- this is a minor feature addition.

---

## Files to modify

| File | Changes |
|---|---|
| `lib/config.py` | Add `unmark_installed()` |
| `lib/compose.py` | Add `update_compose_service()`, `uninstall_compose_service()` |
| `lib/services.py` | Add `update_service()`, `uninstall_service()`, rework `install_service()` guard, add `tracked` field to `DetectedStatus` |
| `setup.py` | Add "u" option to services menu, add `run_bulk_update()` |
| `templates/native/docker.toml` | Add `[native.uninstall]` |
| `templates/native/cockpit.toml` | Add `[native.uninstall]` |
| `templates/native/tailscale.toml` | Add `[native.uninstall]` |
| `templates/native/lemonade.toml` | Add `[native.uninstall]` |
| `templates/native/distrobox.toml` | Add `[native.uninstall]` |
| `CHANGELOG.md` | Document the feature |
| `lib/config.py` | Bump `TOOL_VERSION` |

## Verification

1. **Unit-level**: Existing `tests/test_grub.py` should still pass (unrelated code). No new test files needed for this change -- this is a UI/orchestration layer that runs shell commands requiring Docker/systemd, not unit-testable logic.
2. **Manual smoke test** (on target machine):
   - Select a tracked docker-compose service -> verify action menu appears with all 4 options.
   - Choose "back" -> verify clean return to services menu.
   - Choose "update" on a compose service -> verify `docker compose pull && up -d` runs.
   - Choose "uninstall" on a compose service -> verify volume prompt, `docker compose down` runs, state.toml updated.
   - Choose "redeploy" -> verify teardown then fresh install, data preserved.
   - Select an untracked service -> verify adopt prompt appears (not the action menu).
   - Adopt an untracked service -> verify state.toml updated, re-selecting shows action menu.
   - Select "u. Update All" -> verify only tracked services are included.
   - Try to uninstall Docker with compose services installed -> verify dependency warning.
