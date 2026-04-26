# Lemonade ProtectHome Sandbox vs. Model Access

Researched: 2026-04-25

## The Problem

Lemonade Server's systemd unit ships with `ProtectHome=yes`, which makes
everything under `/home/`, `/root`, and `/run/user` **completely invisible**
to the service. The tool's `infra_root` defaults to `~/ai-stack`, so
`{infra_root}/models/` sits at `/home/<user>/ai-stack/models/` — a path
Lemonade literally cannot see.

From the systemd manual: "it is not possible to use `BindReadOnlyPaths` for
mount points nested underneath `/home/` and other protected directories if
`ProtectHome=yes` is specified."

This isn't a bug — it's working as designed. But it creates a fundamental
conflict with the tool's layout convention.

## Sources

| Source | URL | Date |
|--------|-----|------|
| systemd.exec(5) — freedesktop.org | https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html | current |
| systemd.exec(5) — Arch man pages | https://man.archlinux.org/man/systemd.exec.5.en | current |
| Lemonade Server Configuration | https://lemonade-server.ai/docs/server/configuration/ | current |
| Lemonade Server Integration Guide | https://lemonade-server.ai/docs/server/server_integration/ | current |
| Lemonade KB #1006 (systemd migration) | https://github.com/lemonade-sdk/lemonade/issues/1006 | current |
| DeepWiki — Lemonade Model Registry | https://deepwiki.com/lemonade-sdk/lemonade/5.1-model-registry-and-discovery | current |
| systemd #34825 (ProtectHome=tmpfs bug) | https://github.com/systemd/systemd/issues/34825 | 2024 |
| Ollama GitHub #4454 | https://github.com/ollama/ollama/issues/4454 | 2024 |
| Arch Forums — Ollama fstab workaround | https://bbs.archlinux.org/viewtopic.php?id=292487 | 2024 |
| Linux FHS 3.0 — /srv | https://refspecs.linuxfoundation.org/FHS_3.0/fhs/ch03s17.html | standard |

---

## Systemd Sandboxing Directives — Key Facts

| Directive | Effect | Interaction with BindPaths |
|-----------|--------|---------------------------|
| `ProtectHome=yes` | `/home/`, `/root`, `/run/user` become **inaccessible** | BindPaths/BindReadOnlyPaths **cannot** bind into inaccessible paths |
| `ProtectHome=tmpfs` | Empty tmpfs mounted on those dirs (read-only) | BindPaths/BindReadOnlyPaths **can** expose subdirs into the tmpfs |
| `ProtectHome=read-only` | Those dirs become read-only | ReadWritePaths can carve out exceptions |
| `ProtectHome=no` | No protection | Everything visible |

**systemd v257 bug**: `ProtectHome=tmpfs` mounted the tmpfs **read-write**
instead of read-only. Fixed in [#34834](https://github.com/systemd/systemd/pull/34834).
Verify on target system with `systemctl --version`.

---

## Lemonade Model Discovery

**Config file under systemd**: `/var/lib/lemonade/.cache/lemonade/config.json`

| Config key | Default | Purpose |
|------------|---------|---------|
| `models_dir` | `"auto"` (HF cache) | Primary model store; where `lemonade pull` saves |
| `extra_models_dir` | `""` (empty) | Secondary scan path; recursive; finds `.gguf` files; read-only access sufficient |

**Model sources** (priority): built-in catalog → user-registered (supports `local_path`) → `extra_models_dir` scan → FLM list.

**extra_models_dir only finds `.gguf` files** — HuggingFace-format (safetensors) models require `models_dir` instead.

**FastFlowLM under systemd**: FLM spawns as a subprocess of Lemonade, inheriting the same mount namespace. `FLM_MODEL_PATH` (default `~/.config/flm/`) is equally invisible under `ProtectHome=yes`.

---

## All Feasible Options

### Option A: Move models outside `/home/`

Place models at `/srv/ai-models`, `/opt/ai-models`, or similar.

| Aspect | Detail |
|--------|--------|
| Mechanism | Physically relocate models to a systemd-visible path |
| Pros | Zero systemd override; FHS-compliant (`/srv` = site-specific data); works with all hardening |
| Cons | Breaks `{infra_root}/models/` convention; ComfyUI bind-mount needs updating; manual migration |
| Automates? | Partially — tool can set `extra_models_dir` to new path, but moving data is manual |

### Option B: systemd drop-in — `ProtectHome=tmpfs` + `BindReadOnlyPaths`

Create `/etc/systemd/system/lemonade-server.service.d/models.conf`.

| Aspect | Detail |
|--------|--------|
| Mechanism | Override `ProtectHome` to `tmpfs`, bind-mount the specific model dir |
| Drop-in content | `[Service]\nProtectHome=tmpfs\nBindReadOnlyPaths={infra_root}/models:{infra_root}/models` |
| Pros | Minimal disruption; models stay where they are; rest of `/home/` still hidden; read-only is correct for scanning; survives package updates |
| Cons | Hardcodes home path in drop-in (not portable across users); needs systemd v257 bug check; tool must emit dynamically |
| Automates? | Yes — `write_file` step with `sudo=true`, then `systemctl daemon-reload` |

### Option C: Disable `ProtectHome` entirely

Drop-in with `ProtectHome=no`.

| Aspect | Detail |
|--------|--------|
| Mechanism | Remove all home directory sandboxing |
| Pros | Simplest possible change; one line |
| Cons | Security regression — service can read all of `/home/` |
| Automates? | Yes, but shouldn't — the tool shouldn't weaken security by default |

### Option D: Use Lemonade's own `/var/lib/lemonade/` paths

Symlink or copy models into `/var/lib/lemonade/.cache/huggingface/` (HF models) or a custom subdir (GGUFs).

| Aspect | Detail |
|--------|--------|
| Mechanism | Use paths the service can already see |
| Pros | No systemd override; Lemonade-recommended |
| Cons | Duplicates data (symlinks into `/home/` are blocked by ProtectHome); `/var/lib/` may be on smaller partition; models now in two places |
| Automates? | Partially — can set config, but data movement is manual |

### Option E: OS-level bind mount via `/etc/fstab`

```
/home/vir/ai-stack/models  /var/lib/lemonade/extra-models  none  bind,ro  0  0
```

| Aspect | Detail |
|--------|--------|
| Mechanism | Filesystem-level bind mount that happens before any namespace; Lemonade sees models at a non-home path |
| Pros | Robust (proven by Ollama community); no systemd override; survives reboots; works with existing sandbox |
| Cons | fstab entry is heavier than a drop-in; needs mount destination pre-created; requires `sudo` |
| Automates? | Yes — `write_file` to `/etc/fstab` (append), `cmd` to `mkdir` + `mount` |

### Option F: Change `infra_root` to a non-home path

Default `infra_root` to `/srv/ai-stack` instead of `~/ai-stack`.

| Aspect | Detail |
|--------|--------|
| Mechanism | Entire infrastructure tree sits outside `/home/` |
| Pros | Solves the problem for ALL current and future systemd-sandboxed services; FHS-compliant |
| Cons | Requires migrating all existing data; distrobox containers need redeploy; compose stacks need redeploy; permissions need a shared group or ACL for user write access to `/srv/` |
| Automates? | For new installs, yes (change default). For existing installs, migration is manual. |

### Option G: Lemonade API model registration with `local_path`

Register individual models via `user_models.json` with absolute paths, then bind-mount those specific files.

| Aspect | Detail |
|--------|--------|
| Mechanism | Per-file registration instead of directory scanning |
| Pros | Most granular exposure |
| Cons | GGUF-only; every new model needs registration; still needs systemd bind mount; high maintenance |
| Automates? | No — too manual for a tool-automated workflow |

---

## Recommendation Matrix

| Rank | Option | Best for | Disruption |
|------|--------|----------|------------|
| 1 | **B** (ProtectHome=tmpfs + bind) | Existing installs with ~/ai-stack | Low |
| 2 | **F** (Non-home infra_root) | New installs; long-term correct | High (existing), None (new) |
| 3 | **E** (fstab bind mount) | Fallback if Option B has issues | Medium |
| 4 | **A** (Move models only) | One-off fix, no tool changes | Medium |
| 5 | **D** (Copy to /var/lib/lemonade) | Following Lemonade's own recommendation | Medium |
| 6 | **C** (Disable ProtectHome) | Quick hack, not recommended | Low (but security cost) |
| 7 | **G** (API registration) | Not practical | High |

---

## Implications for the Tool

**This is bigger than Lemonade.** Any future systemd-sandboxed service will
hit the same wall with `~/ai-stack`. The correct long-term fix is likely a
combination:

1. **New installs**: Default `infra_root` to `/srv/ai-stack` (Option F).
   The tool needs to handle creating this dir with appropriate permissions
   (user ownership or group ACL).

2. **Existing installs**: Offer the systemd drop-in (Option B) as part of
   the Lemonade install flow, and include it in the infra_root migration
   warning when the user changes their root.

3. **First-run onboarding**: Surface this trade-off — `~/ai-stack` is
   convenient but breaks systemd-sandboxed services; `/srv/ai-stack` is
   FHS-correct and avoids the problem.

### Open Questions

1. Does Ubuntu 26.04's systemd include the fix for #34825 (tmpfs mounted
   read-write)? Check with `systemctl --version` on target.
2. Does `BindReadOnlyPaths` auto-create intermediate dirs under tmpfs?
   The man page says "the destination directory must exist or systemd must
   be able to create it" — needs testing.
3. Does `extra_models_dir` work for non-GGUF models? Docs say it scans
   for `.gguf` only.
4. Does `lemonade config set` write to the systemd service's config or
   the invoking user's config? May need `sudo -u lemonade lemonade config set`.
5. What permissions does `/srv/ai-stack` need? The `lemonade` user needs
   read access; the interactive user needs write access. A shared group
   (e.g., `ai-stack`) or POSIX ACL would work.
