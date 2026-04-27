> **SUPERSEDED** — Docker/distrobox approach abandoned in favor of native install. Retained for architectural insights.

# kyuz0 ComfyUI Toolbox — Analysis

> **Analyzed**: 2026-04-22
> **Repo**: `kyuz0/amd-strix-halo-comfyui-toolboxes` (cloned to `kyuz0-comfyui-toolboxes/`)
> **Image**: `docker.io/kyuz0/amd-strix-halo-comfyui:latest`
> **Last commit**: `0f37daa` (rename old benchmarks)

---

## 1. What It Is

A pre-built Fedora container image targeting the AMD Ryzen AI Max "Strix Halo"
(gfx1151) iGPU. It bundles ComfyUI + ROCm nightly PyTorch + helper scripts for
downloading models and running image/video generation workflows.

Designed for use with Fedora's `toolbox` (Podman-based), not Docker or
distrobox. The container mounts the user's home directory, so models persist
across container rebuilds.

**Included workflows** (all pre-validated on Strix Halo):

| Model             | Type          | Notes                             |
|-------------------|---------------|-----------------------------------|
| HunyuanVideo 1.5  | I2V / T2V     | 4-step LoRA, 720p, FP16          |
| Qwen Image 2512   | T2I           | 20B, BF16 or FP8                 |
| Qwen Image Edit   | Image editing | BF16 or FP8, 4 or 20 steps       |
| Wan 2.2 (14B)     | I2V / T2V     | 4-step Lightning LoRA, FP16/FP8  |
| LTX-2 (19B)       | T2V / I2V     | BF16 or FP8 checkpoint            |

---

## 2. Container Architecture (Dockerfile)

### Base

Fedora Rawhide (rolling). Not Ubuntu, not a ROCm official image. This means:
- No system-level ROCm packages. ROCm comes entirely through PyTorch pip wheels
  from AMD's nightly staging index.
- `dnf` instead of `apt`. Keeps compilers/headers in the image for Triton JIT
  at runtime.

### Build layers (in order)

1. **System packages**: `libdrm-devel`, Python 3.13, git, ffmpeg-free, gcc/g++,
   `dialog` (for TUI model manager), vim
2. **Python venv at `/opt/venv`**: Isolated from system Python. Activated via
   `/etc/profile.d/venv.sh` on every login shell.
3. **Helper scripts copied to `/opt/`**: Model downloaders, benchmark runner,
   path setup, model manager TUI
4. **ROCm + PyTorch** (the big layer): Installed from
   `https://rocm.nightlies.amd.com/v2-staging/gfx1151` — these are **nightly
   pre-release wheels** specifically targeting gfx1151. Includes torch,
   torchaudio, torchvision.
5. **`transformers==4.56.2`** + `gguf`: Pinned transformers version.
6. **ComfyUI**: Shallow-cloned from `comfyanonymous/ComfyUI` into
   `/opt/ComfyUI`, then `requirements.txt` installed plus additional deps
   (pillow, opencv, imageio, scipy, huggingface_hub with hf_transfer, etc.)
7. **ComfyUI custom nodes**:
   - `ComfyUI_essentials` (cubiq) — general utility nodes
   - `ComfyUI-AMDGPUMonitor` (kyuz0) — AMD GPU monitoring widget
   - `ComfyUI-GGUF` (city96) — GGUF quantized model support
8. **Qwen Image Studio** (kyuz0): Separate repo cloned to `/opt/qwen-image-studio`
   with its own requirements.
9. **Wan Video Studio** (kyuz0): Cloned to `/opt/wan-video-studio` with
   diffusers, accelerate, decord, etc.
10. **Cleanup**: Strips `.so` files, purges pip cache, removes `__pycache__`

### Profile scripts (loaded on shell login)

| Script                        | Purpose                                              |
|-------------------------------|------------------------------------------------------|
| `venv.sh`                     | `source /opt/venv/bin/activate`                      |
| `01-rocm-envs.sh`            | Sets `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1` and `TORCH_BLAS_PREFER_HIPBLASLT=1` |
| `90-nocoredump.sh`           | `ulimit -S -c 0` — disables core dumps (faster ROCm crash recovery) |
| `99-toolbox-banner.sh`       | ASCII banner + machine/GPU/ROCm info + defines the `start_comfy_ui` alias |
| `zz-venv-last.sh`            | Forces `/opt/venv/bin` to front of PATH after user dotfiles |

---

## 3. Runtime Configuration

### The `start_comfy_ui` alias

Defined in `99-toolbox-banner.sh`:

```bash
alias start_comfy_ui='cd /opt/ComfyUI && python main.py \
  --port 8000 \
  --output-directory $HOME/comfy-outputs \
  --disable-mmap \
  --gpu-only \
  --disable-smart-memory \
  --cache-none \
  --bf16-vae'
```

**Critical flags explained:**

| Flag                    | Why                                                          |
|-------------------------|--------------------------------------------------------------|
| `--disable-mmap`        | **Critical for Strix Halo.** Memory-mapping above 64 GB is very slow due to a ROCm issue; causes hangs and performance degradation. |
| `--bf16-vae`            | Prevents OOM during VAE decoding.                            |
| `--gpu-only`            | Forces all computation to GPU (unified memory).              |
| `--disable-smart-memory`| Disables ComfyUI's automatic model offloading logic.         |
| `--cache-none`          | Disables model caching to manage GTT vs RAM more aggressively. |
| `--port 8000`           | Non-default port (ComfyUI default is 8188).                  |

### ROCm environment variables

| Variable                                  | Value | Purpose                                      |
|-------------------------------------------|-------|----------------------------------------------|
| `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL`| `1`   | Enables experimental AOTriton for torch       |
| `TORCH_BLAS_PREFER_HIPBLASLT`            | `1`   | Uses hipBLASLt for better gfx1151 BLAS perf (refs: ROCm/rocm-libraries#3913, #3879) |

---

## 4. Model Management

### Storage strategy

Models live in `~/comfy-models/` on the **host** (mounted into the container
via toolbox's home-directory sharing). This survives container rebuilds.

`/opt/set_extra_paths.sh` writes ComfyUI's `extra_model_paths.yaml` to point
at `~/comfy-models/` with subdirectories:
- `text_encoders/`, `vae/`, `diffusion_models/`, `loras/`, `checkpoints/`,
  `unet/`, `latent_upscale_models/`, `clip_vision/`

### Download scripts

Four bash scripts, one per model family. All share the same pattern:
- Use `huggingface_hub` CLI (`hf download`) with `HF_HUB_ENABLE_HF_TRANSFER=1`
  for fast parallel downloads
- Stage files in `~/comfy-models/.hf_stage_<model>/` then `mv` to final
  location (resume-friendly: if the final file exists, skip)
- Each script takes a `<target>` arg (e.g. `common`, `14b-t2v`, `lora`) and
  an optional precision arg (`fp16`, `bf16`, `fp8`)

| Script              | Models                              | Repos                                                 |
|---------------------|-------------------------------------|-------------------------------------------------------|
| `get_wan22.sh`      | Wan 2.2 (14B I2V/T2V)              | `Comfy-Org/Wan_2.2_ComfyUI_Repackaged`, `lightx2v/Wan2.2-Lightning` |
| `get_qwen_image.sh` | Qwen Image + Qwen Image Edit       | `Comfy-Org/Qwen-Image_ComfyUI`, `Comfy-Org/Qwen-Image-Edit_ComfyUI`, `lightx2v/Qwen-Image-*-Lightning` |
| `get_hunyuan15.sh`  | HunyuanVideo 1.5 (T2V/I2V/upscale) | `Comfy-Org/HunyuanVideo_1.5_repackaged`, `Comfy-Org/sigclip_vision_384` |
| `get_ltx2.sh`       | LTX-2 (19B video)                   | `Comfy-Org/ltx-2`, `Lightricks/LTX-2`, `Lightricks/LTX-2-19b-LoRA-Camera-Control-Dolly-Left` |

### Model Manager TUI (`model_manager.py`)

A `dialog`-based TUI that wraps the download scripts. It:
1. Scans `/opt/comfy-workflows/` for workflow JSON files
2. Matches them against a hardcoded `MODEL_FAMILIES` config using keyword
   matching on filenames
3. Presents a menu of available model families
4. For each family, offers precision variants (BF16/FP16 vs FP8)
5. Calls the appropriate `get_*.sh` script with the right args

---

## 5. Benchmark & Log Collection

### `benchmark_workflows.py`

Automated benchmark runner:
- For each workflow JSON in `/opt/comfy-workflows/`:
  1. Cleans `~/.miopen` (MIOpen kernel cache) for cold-start consistency
  2. Starts a fresh ComfyUI server process
  3. Connects via WebSocket, submits the workflow, measures wall-clock time
  4. Optionally runs a second "warm start" pass
  5. Kills the server, saves results to JSON
- Uses the same flags as `start_comfy_ui` (`--disable-mmap --bf16-vae
  --gpu-only --disable-smart-memory --cache-none`)
- Results cached incrementally — re-running skips already-benchmarked workflows

### `collect_perf_logs.py`

For AMD kernel debugging (tied to `ROCm/TheRock#2591`):
- Runs each workflow with `MIOPEN_ENABLE_LOGGING=1`,
  `HIPBLASLT_LOG_MASK=32`, etc.
- Captures hipBLASLt and MIOpen logs per workflow
- Sorts/deduplicates hipBLASLt logs for analysis
- Output goes to `perf_logs/` for submission to AMD developers

---

## 6. Workflow Files

Two copies of each workflow exist:
- `workflows/*.json` — **GUI format** (for drag-and-drop into ComfyUI browser UI)
- `workflows/API/*.json` — **API format** (for programmatic execution via
  benchmark scripts)

Also includes sample input images in `workflows/input/` for image-to-video
workflows.

---

## 7. Update Mechanism

`refresh-toolbox.sh` handles container updates:
1. Compares local vs remote image digest (via `skopeo inspect`)
2. If different: `podman pull`, `toolbox rm -f`, `toolbox create` (recreates
   the container with GPU device passthrough)
3. Prunes old images from the same repo
4. Models in `~/comfy-models/` survive since they're on the host filesystem

---

## 8. Key Design Decisions & Quirks

### Fedora-specific, not Ubuntu

The toolbox pattern (`toolbox`/`distrobox`) is Fedora-native. The Dockerfile
uses `registry.fedoraproject.org/fedora:rawhide` (rolling release). This means
newer system libraries but potentially less stable base.

### No system ROCm — PyTorch nightlies only

ROCm comes entirely from `rocm.nightlies.amd.com/v2-staging/gfx1151` pip
wheels. There's no `/opt/rocm` installation. This is a deliberate choice —
gfx1151 support is bleeding-edge and not in stable ROCm releases yet.

### Compilers kept in image

GCC/G++/make/binutils stay in the final image (not removed in cleanup). This
is for Triton JIT compilation at runtime — Triton compiles GPU kernels on
first use.

### `--disable-mmap` is critical, not optional

The README calls this out explicitly: memory mapping above 64 GB is "currently
very slow due to a ROCm issue." Without this flag, ComfyUI hangs or performs
terribly on Strix Halo. This is the single most important runtime flag.

### `--cache-none` for memory management

On Strix Halo, GPU and system RAM are unified. ComfyUI's model caching
(keeping loaded models in VRAM between runs) competes with the system for the
same physical memory. `--cache-none` forces aggressive unloading.

### `--disable-smart-memory`

ComfyUI's "smart memory" tries to automatically manage model loading/offloading
based on available VRAM. On unified memory architectures where VRAM = RAM,
this heuristic gets confused. Disabling it gives more predictable behavior.

### Kernel parameters in README differ from our setup tool

The README recommends `amd_iommu=off amdgpu.gttsize=126976
ttm.pages_limit=32505856`. Our setup tool intentionally:
- **Removes `amd_iommu=off`** (breaks AMDXDNA NPU needed for Lemonade)
- **Removes `amdgpu.gttsize`** (deprecated on kernel 6.17+)
- **Keeps only `ttm.pages_limit=32505856`**

kyuz0 targets Fedora 42/43 with kernel 6.18.x; our tool targets Ubuntu. The
`amdgpu.gttsize` deprecation and AMDXDNA concern are real — kyuz0's README
is stale on this point.

### Port 8000, not 8188

ComfyUI's default is 8188. The toolbox uses 8000. Our distrobox template in
`ms-s1-max-setup` uses 8188. This would be a discrepancy if mixing approaches.

---

## 9. What's Strix Halo-Specific vs Generic ComfyUI

**Strix Halo-specific (would not apply to a discrete GPU setup):**
- `--disable-mmap` (ROCm mmap bug on unified memory >64 GB)
- `--cache-none` (unified memory contention)
- `--disable-smart-memory` (VRAM heuristics break on unified arch)
- `--bf16-vae` (OOM prevention specific to iGPU memory limits)
- `--gpu-only` (forces unified memory GPU path)
- ROCm nightlies from gfx1151-specific pip index
- `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1`
- `TORCH_BLAS_PREFER_HIPBLASLT=1`
- Kernel parameter recommendations
- Core dump suppression (ROCm crash recovery)

**Generic ComfyUI (same on any install):**
- ComfyUI itself (git clone from upstream)
- Custom nodes (essentials, GGUF)
- Model download scripts (HuggingFace repos are hardware-agnostic)
- Workflow JSON files (portable, though tuned for 128 GB unified memory)
- Model Manager TUI
- Benchmark runner

---

## 10. Summary for Comparison with Standard ComfyUI

A standard ComfyUI portable install would have:
- ComfyUI source code (identical)
- A Python venv with PyTorch (but stable ROCm or CUDA, not nightlies)
- No pre-configured workflows or model download scripts
- No ROCm environment tuning
- Default flags (mmap enabled, smart memory on, caching on)
- No container isolation

The kyuz0 toolbox adds:
- Container isolation via Fedora toolbox
- Pre-built ROCm nightly environment for gfx1151
- Critical runtime flags for unified memory architecture
- Curated workflow collection with API-format copies for automation
- Model download + management tooling
- Benchmark and AMD debugging infrastructure
- Auto-update mechanism via digest comparison
