---
title: ComfyUI Model Directory Architecture & External Path Integration
domain: comfyui
created: 2026-04-25
last-verified: 2026-04-25
verified-against: "ComfyUI master (2026-04-25), ComfyUI-Manager main (2026-04-25)"
sources:
  - type: source-code
    target: "ComfyUI/folder_paths.py — model type registrations, path resolution, symlink handling"
  - type: source-code
    target: "ComfyUI/utils/extra_config.py — YAML loading logic, path resolution for extra configs"
  - type: source-code
    target: "ComfyUI/extra_model_paths.yaml.example — example config format"
  - type: source-code
    target: "ComfyUI/comfy/cli_args.py — --base-directory, --extra-model-paths-config definitions"
  - type: source-code
    target: "ComfyUI-Manager/glob/manager_server.py — get_model_dir(), download path resolution"
  - type: source-code
    target: "ComfyUI-Manager/model-list.json — model registry schema (save_path field)"
confidence: [source-code]
volatility: moderate
applicability: >
  Applies when placing ComfyUI models in a shared external directory (e.g.,
  /srv/ai-stack/models/). The is_default flag in extra_model_paths.yaml controls
  where ComfyUI-Manager downloads land — without it, Manager downloads to the
  internal models/ dir, not the external one. Symlinks alone are insufficient if
  you want Manager downloads to target the external directory by default.
keywords:
  - "ident:folder_paths"
  - "ident:extra_model_paths.yaml"
  - "ident:folder_names_and_paths"
  - "ident:get_model_dir"
  - "ident:is_default"
  - "ident:--base-directory"
  - "topic:model directory"
  - "topic:external models"
  - "topic:symlinks"
  - "topic:ComfyUI-Manager"
  - "domain:comfyui"
lifecycle: active
revalidation-triggers:
  - "ComfyUI major version release"
  - "ComfyUI-Manager restructure"
  - "folder_paths.py API changes"
---

# ComfyUI Model Directory Architecture & External Path Integration

## How ComfyUI Discovers Models

All model discovery is governed by `folder_paths.py`. It maintains a global
`folder_names_and_paths` dict mapping model type names to `([directory_list],
{extensions})` tuples. When ComfyUI needs to find a model, `get_full_path()`
iterates directories in order, returning the first file match.

### Base path resolution

```python
if args.base_directory:
    base_path = os.path.abspath(args.base_directory)
else:
    base_path = os.path.dirname(os.path.realpath(__file__))

models_dir = os.path.join(base_path, "models")
```

All 22+ model subdirectories are registered relative to `models_dir`.

### Registered model types (from source)

| Type key | Path(s) under models/ | Notes |
|---|---|---|
| `checkpoints` | `checkpoints/` | |
| `configs` | `configs/` | `.yaml` only |
| `loras` | `loras/` | |
| `vae` | `vae/` | |
| `text_encoders` | `text_encoders/`, `clip/` | Two dirs for backward compat |
| `diffusion_models` | `unet/`, `diffusion_models/` | Two dirs for backward compat |
| `clip_vision` | `clip_vision/` | |
| `style_models` | `style_models/` | |
| `embeddings` | `embeddings/` | |
| `diffusers` | `diffusers/` | Special: folder-based |
| `vae_approx` | `vae_approx/` | |
| `controlnet` | `controlnet/`, `t2i_adapter/` | Two dirs for backward compat |
| `gligen` | `gligen/` | |
| `upscale_models` | `upscale_models/` | |
| `latent_upscale_models` | `latent_upscale_models/` | |
| `hypernetworks` | `hypernetworks/` | |
| `photomaker` | `photomaker/` | |
| `classifiers` | `classifiers/` | Any extension |
| `model_patches` | `model_patches/` | |
| `audio_encoders` | `audio_encoders/` | |
| `frame_interpolation` | `frame_interpolation/` | |

Legacy names are transparently mapped: `"unet"` -> `"diffusion_models"`,
`"clip"` -> `"text_encoders"`.

---

## Three Approaches for External Model Storage

### Approach A: `extra_model_paths.yaml` (recommended)

Place in ComfyUI install root or pass via `--extra-model-paths-config`:

```yaml
ai_stack:
  base_path: /srv/ai-stack/models/
  is_default: true
  checkpoints: checkpoints/
  loras: loras/
  vae: vae/
  text_encoders: text_encoders/
  diffusion_models: diffusion_models/
  clip_vision: clip_vision/
  embeddings: embeddings/
  controlnet: controlnet/
  upscale_models: upscale_models/
```

**`is_default: true` is critical.** Without it, paths are appended (come after
the built-in `models/` dir). With it, paths are prepended — becoming the first
search location AND the default download target for ComfyUI-Manager.

`base_path` supports `~` expansion and env vars via `os.path.expandvars()` +
`os.path.expanduser()`. Relative paths resolve from the YAML file's directory.

Multi-path per type uses YAML multiline:
```yaml
  text_encoders: |
       text_encoders/
       clip/
```

**Limitation:** Only affects model directories. Does NOT handle `output/`,
`input/`, `user/`, `temp/`, or `custom_nodes/`. Those require symlinks or
`--base-directory`.

### Approach B: `--base-directory` flag

```bash
python main.py --base-directory /srv/ai-stack/comfyui/
```

Redirects ALL directory categories: `models/`, `custom_nodes/`, `output/`,
`input/`, `temp/`, `user/`. The target must have the expected subdirectory
structure. This is the heaviest option — separates code from all data.

### Approach C: Symlinks

```bash
ln -sf /srv/ai-stack/models ~/comfyui/ComfyUI/models
```

ComfyUI's `recursive_search()` uses `os.walk(followlinks=True)` — working
symlinks are fully supported. Broken symlinks are detected and skipped with a
warning in `get_full_path()`.

---

## ComfyUI-Manager Download Integration

Manager does NOT have its own model path config. It delegates to `folder_paths`:

```python
def get_model_dir(data, show_log=False):
    if 'download_model_base' in folder_paths.folder_names_and_paths:
        models_base = folder_paths.folder_names_and_paths['download_model_base'][0][0]
    else:
        models_base = folder_paths.models_dir
    # ...
```

**When `save_path == "default"`:** Uses `folder_paths.folder_names_and_paths[mapped_type][0][0]`
— the first registered path for that type. If `is_default: true` is set in your
external config, that external path IS `[0][0]`.

**When `save_path` is a custom path:** Concatenates it with `models_base`.

**Manager's type mapping:**
```python
model_dir_name_map = {
    "checkpoints": "checkpoints", "lora": "loras",
    "vae": "vae", "text_encoders": "text_encoders",
    "controlnet": "controlnet", "clip_vision": "clip_vision",
    "upscale": "upscale_models", "embedding": "embeddings",
    "unet": "diffusion_models",
}
```

---

## Recommended Setup for /srv/ai-stack/

Given: models shared at `/srv/ai-stack/models/`, ComfyUI installed at
`~/comfyui/ComfyUI/`.

### Model directory structure at /srv/ai-stack/models/

```
/srv/ai-stack/models/
├── checkpoints/
├── loras/
├── vae/
├── text_encoders/
├── clip/                      # legacy compat (text_encoders searches both)
├── diffusion_models/
├── unet/                      # legacy compat
├── clip_vision/
├── embeddings/
├── controlnet/
├── upscale_models/
├── style_models/
├── vae_approx/
├── hypernetworks/
├── gligen/
└── photomaker/
```

### extra_model_paths.yaml

```yaml
ai_stack:
  base_path: /srv/ai-stack/models/
  is_default: true
  checkpoints: checkpoints/
  loras: loras/
  vae: vae/
  text_encoders: |
       text_encoders/
       clip/
  diffusion_models: |
       diffusion_models/
       unet/
  clip_vision: clip_vision/
  embeddings: embeddings/
  controlnet: controlnet/
  upscale_models: upscale_models/
  style_models: style_models/
  vae_approx: vae_approx/
  hypernetworks: hypernetworks/
  gligen: gligen/
  photomaker: photomaker/
```

### Non-model directories (symlinks)

```bash
ln -sf /srv/ai-stack/comfyui/output ~/comfyui/ComfyUI/output
ln -sf /srv/ai-stack/comfyui/input  ~/comfyui/ComfyUI/input
```

`custom_nodes/` stays inside the ComfyUI clone (version-coupled to the codebase).
`user/` stays inside the clone (workflows, settings — part of the install).

---

## Open Questions

1. **`download_model_base` key:** Manager checks for this in
   `folder_names_and_paths` as a download override. Not documented in ComfyUI
   core. May be a Manager extension point. Worth testing.

2. **Multiple YAML files:** `--extra-model-paths-config` accepts multiple files.
   Auto-loaded `extra_model_paths.yaml` is processed first, then CLI-specified
   ones. Order affects `is_default` precedence.

3. **Lemonade's `extra_models_dir`:** Lemonade Server has its own model path
   config at `/etc/lemonade/server_config.yaml`. If both Lemonade and ComfyUI
   need access to the same models, both configs must point to
   `/srv/ai-stack/models/` (or a shared subset).
