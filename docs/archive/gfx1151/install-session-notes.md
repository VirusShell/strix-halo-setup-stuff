> **SUPERSEDED** — Distrobox prereq fix shipped in v0.3.1, native install shipped in v0.9.0. Retained for session context.

# ComfyUI install — session handoff

**Date:** 2026-04-21
**Original trigger:** `docs/comfyui install fail Install.txt` — unhandled
`FileNotFoundError: 'distrobox'` aborted the whole setup tool when a user
without distrobox installed tried to install ComfyUI.

## What's already committed (in tree, not done)

**`ms-s1-max-setup/setup.py`**
- Version bumped `0.3.0` → `0.3.1`.

**`ms-s1-max-setup/CHANGELOG.md`**
- New `[0.3.1] — 2026-04-21` entry under Added + Fixed.
  Wording will need a small update once the remaining work lands (the
  "post_create_files" bit we end up removing; and the final models-dir
  approach).

**`ms-s1-max-setup/templates/native/distrobox.toml`** (new file)
- Standalone installable service. Two apt steps:
  `apt-get update` → `apt-get install -y distrobox podman`.
- Appears in Services → Infrastructure alongside Docker.

**`ms-s1-max-setup/lib/services.py`**
- `_install_distrobox` signature widened to `(svc, tool_root, cfg)`.
- New `_ensure_distrobox_prereqs(tool_root, cfg)` helper: on missing
  `distrobox` or container runtime (podman/docker), prompts
  `"Install distrobox + podman now via apt (sudo required)?"` and on
  yes, loads the new `native/distrobox.toml` template and runs its
  native steps. Reuses `_install_native` so the apt logic lives in
  exactly one place.
- New `_template_ctx(cfg, port)` helper — shared placeholder dict.
  `_install_native` now uses it. `_install_distrobox` now uses it too
  (replacing an ad-hoc local dict).
- `install_service` now `.format(**ctx)` post-install notes. All
  existing templates checked — every `{...}` in notes is a known key
  (`{port}`, `{infra_root}`, etc.), so this is safe. Fixes a latent bug
  that affected every docker-compose template's notes too (they said
  `http://localhost:{port}/` literally).
- Added `post_create_files` handling in `_install_distrobox`
  **(this should be REMOVED — see pending work below).** It iterates a
  `[[distrobox.post_create_files]]` list and writes files to the host
  after `distrobox create` succeeds. We designed this to drop
  `extra_model_paths.yaml` into the container's `$HOME`, then research
  proved that was the wrong path (see research findings).

**`ms-s1-max-setup/templates/distrobox/comfyui.toml`**
- Currently has `--volume {infra_root}/models:{infra_root}/models` in
  `create_args` (defensive full-tree mount).
- Currently has a `[[distrobox.post_create_files]]` section writing
  `extra_model_paths.yaml` to `{infra_root}/data/comfyui/`.
  **BOTH OF THESE NEED TO CHANGE** — see pending work.
- `post_install_notes` rewritten to describe shared `{infra_root}/models/`
  layout. Needs another rewrite for the final per-service approach.

## Pending work (what we agreed to do but hadn't executed when we stopped)

Change `ComfyUI` to use a per-service model subdir mounted over ComfyUI's
own default models path. Rationale: ComfyUI expects `/opt/ComfyUI/models/`
by default; bind-mounting a host directory onto that location means zero
yaml and no `extra_model_paths.yaml` gymnastics. Per-service subdir
(`{infra_root}/models/comfyui/`) avoids directory-layout fights with
future services (Automatic1111 etc. have different conventions).

1. **Edit `templates/distrobox/comfyui.toml`:**
   - Replace current volume with: `--volume {infra_root}/models/comfyui:/opt/ComfyUI/models`
   - Remove the `[[distrobox.post_create_files]]` block entirely.
   - Rewrite `post_install_notes` one more time:
     - Keep: enter container, `start_comfy_ui`, browser URL.
     - Models: "Drop checkpoints at `{infra_root}/models/comfyui/checkpoints/`,
       LoRAs at `{infra_root}/models/comfyui/loras/`, etc."
     - Drop the container-creation flag explanations entirely.
     - Drop references to `set_extra_paths.sh` and extra_model_paths.yaml.

2. **Edit `lib/services.py`:**
   - **Remove** the `post_create_files` handling block from
     `_install_distrobox` (the dozen-line loop after `utils.run(cmd, ...)`).
     Leave the rest of `_install_distrobox` intact.
   - **Add** a pre-create step: after resolving `create_args`, scan for
     `--volume HOST:CONTAINER` entries (argv pairs where the previous
     element is `--volume` or `-v`) and do
     `Path(host).mkdir(parents=True, exist_ok=True)` for each.
     Ensures host-side source dirs exist and are owned by the current
     user (not root, which is what podman would do if it auto-created
     them on mount).

3. **Edit `CHANGELOG.md` [0.3.1] entry:**
   - Drop the "post_create_files" mention (feature is reverted).
   - Add mention of the `/opt/ComfyUI/models/` bind-mount approach
     for ComfyUI + per-service model subdir convention.

4. **Validate:** syntax-check services.py, tomllib-parse comfyui.toml,
   grep to confirm `post_create_files` is gone from both files.

## Key research findings (so we don't re-derive)

**Distrobox** (per @89luca89/distrobox docs):
- `--volume HOST:CONTAINER` is a first-class `distrobox create` flag.
  Does NOT need to go through `--additional-flags`.
- `--home X` creates X on the host if missing (`mkdir -p` semantics).
- With `--home X`, distrobox still mounts the host's real `/home/$USER`
  at its original path AND mounts host root at `/run/host/`. So sibling
  host paths outside X ARE reachable by absolute path without an
  explicit `--volume`. (We're using `--volume` anyway because it's
  cheap and unambiguous.)

**ComfyUI:**
- Reads `extra_model_paths.yaml` from the ComfyUI install directory
  (next to `main.py`). NOT from `$HOME`, NOT from CWD.
- Supports `--extra-model-paths-config <path>` CLI flag as override.
- Canonical schema key is `comfyui:` (not `shared:`). Supports
  `is_default: true`. Model-type keys: `checkpoints`, `loras`, `vae`,
  `text_encoders`, `diffusion_models`, `unet`, `clip_vision`,
  `controlnet`, `embeddings`, `upscale_models`,
  `latent_upscale_models`, etc.

**kyuz0 image `docker.io/kyuz0/amd-strix-halo-comfyui:latest`:**
- ComfyUI installed at `/opt/ComfyUI` (per Dockerfile).
- Ships `/opt/set_extra_paths.sh`. Full source:
  https://raw.githubusercontent.com/kyuz0/amd-strix-halo-comfyui-toolboxes/main/scripts/set_extra_paths.sh
- The script hardcodes `MODEL_DIR="$HOME/comfy-models"`. No args, no
  env overrides. Writes `/opt/ComfyUI/extra_model_paths.yaml` with
  `base_path: $HOME/comfy-models`. Idempotent, non-interactive.
- Why we're NOT running it: in our setup `$HOME` inside the container
  is `{infra_root}/data/comfyui` (from `--home`), so the script would
  make ComfyUI look at `{infra_root}/data/comfyui/comfy-models/` — a
  per-service dir fragmented from the shared `{infra_root}/models/`
  tree. No way to redirect it short of patching the script.
- The `start_comfy_ui` alias contents are baked into the image, not in
  the public repo. Assumed to read the default
  `/opt/ComfyUI/extra_model_paths.yaml` (or no yaml, in which case
  ComfyUI falls back to `/opt/ComfyUI/models/` — which is exactly what
  we want with the bind-mount approach).

**Project convention** (from `lib/host.py:451`, generated `{infra_root}/README.md`):
- `{infra_root}/models/` documented as "shared model storage (mounted
  into services)". With this change we reinterpret "shared" as
  "central parent dir" — each AI service gets its own subdir
  (`{infra_root}/models/comfyui/`, `{infra_root}/models/automatic1111/`,
  etc.).

## Decisions log

| # | Question | Decision | Why |
|---|----------|----------|-----|
| 1 | Script install distrobox, or just warn? | Auto-install with prompt | User feedback ("that's dumb") — consistent with Docker's native template. |
| 2 | Write our own yaml or call `set_extra_paths.sh`? | Neither — bind-mount instead | User challenge ("why bother at all with the ComfyUI yaml") — indirection unnecessary when we can mount onto ComfyUI's default path. |
| 3 | One shared models tree or per-service subdir? | Per-service (`models/comfyui/`) | User direction — avoids future directory-convention fights with other UIs (Automatic1111 etc.). |
| 4 | Mkdir host-side volume sources inline or via schema key? | Inline in `_install_distrobox` | Simpler, reusable for any future distrobox template with `--volume`, no schema churn. |

## Open items after this lands

- Look at whether the generated `{infra_root}/README.md` text from
  `lib/host.py:443-455` should be updated to reflect the per-service
  subdir convention. Currently says "shared model storage (mounted
  into services)" — still accurate but could be clearer about subdirs.
- If/when a second AI-service template is added (sdnext, automatic1111),
  repeat the per-service-subdir pattern: `{infra_root}/models/<service>/`
  mounted onto wherever that service expects models.
