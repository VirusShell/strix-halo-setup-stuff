# ComfyUI Native Install Guide — AMD Strix Halo (gfx1151)

**Target:** Ubuntu 26.04 LTS (Resolute Raccoon) on MS-S1 MAX (Ryzen AI Max+ 395, 128GB)
**Last updated:** 2026-04-25
**Goal:** Full-control ComfyUI install under `~/`, with version locking and rollback capability.

---

## Table of Contents

1. [Pre-Flight: Kernel & Firmware Verification](#1-pre-flight-kernel--firmware-verification)
2. [ROCm Stack](#2-rocm-stack)
3. [Directory Structure](#3-directory-structure)
4. [Python Environment & PyTorch](#4-python-environment--pytorch)
5. [ComfyUI Installation](#5-comfyui-installation)
6. [Environment Variables](#6-environment-variables)
7. [Launch Script](#7-launch-script)
8. [ComfyUI-Manager & Custom Nodes](#8-comfyui-manager--custom-nodes)
9. [Custom Node Migration from Windows](#9-custom-node-migration-from-windows)
10. [Version Locking & Rollback](#10-version-locking--rollback)
11. [Performance Tuning Notes](#11-performance-tuning-notes)
12. [Known Issues & Conflicts](#12-known-issues--conflicts)
13. [Sources & References](#13-sources--references)

---

## 1. Pre-Flight: Kernel & Firmware Verification

### Minimum kernel version

Kernels older than **6.18.4** have a stability bug on gfx1151 that causes crashes during GPU compute. Ubuntu 26.04 LTS ships with **7.0.0-14-generic**, which is well clear of this requirement.

```bash
uname -r
# Must be >= 6.18.4 — Ubuntu 26.04 ships with 7.0.0-14-generic
```

### Firmware blocklist

**Do NOT use `linux-firmware-20251125`.** It breaks ROCm on Strix Halo (instability/crashes). Check your installed version:

```bash
dpkg -l | grep linux-firmware
```

If you're on the bad version, hold on the previous firmware package until a fixed version is available.

### BIOS settings

- **UMA Framebuffer:** Set to the smallest available value (512MB or 1GB). This is the *static* display carve-out — it does NOT affect GPU compute memory. GPU compute uses GTT, which dynamically claims system RAM regardless of UMA size.
- **TDP mode:** The MS-S1 MAX offers preset modes (Performance/Balance/Quiet/Rack). No custom wattage input is available on this board (guides mentioning "85W TDP" are for the Framework Desktop).

### GPU group permissions

```bash
# Add your user to required GPU groups
sudo usermod -aG video,render $USER

# Ensure compute device is accessible (persists across reboots)
echo -e 'SUBSYSTEM=="kfd", KERNEL=="kfd", MODE="0666"\nSUBSYSTEM=="drm", KERNEL=="renderD*", MODE="0666"' | \
  sudo tee /etc/udev/rules.d/70-amdgpu.rules

# Reboot for group changes to take effect
```

### Verify GPU is visible

```bash
# Should show your Radeon 8060S
ls /dev/kfd /dev/dri/renderD*

# If rocminfo is installed:
rocminfo | grep -i "gfx1151"
```

---

## 2. ROCm Stack

### Option A: System ROCm via AMD's apt repo

Follow AMD's official instructions for Ubuntu: https://rocm.docs.amd.com/en/latest/deploy/linux/install.html

**Important:** For Strix Halo APUs, ROCm should be installed with the `--no-dkms` flag to use the inbox kernel driver. If `amdgpu-dkms` is installed, it may cause issues when upgrading kernels.

### Option B: TheRock nightly tarballs

The TheRock nightlies often contain newer fixes for gfx1151. They expand into a directory tree:

```bash
# Download from https://github.com/ROCm/TheRock/releases/tag/nightly-tarball
# Install the gfx110X package first, then gfx1151
# (gfx1100 kernels are currently 2-6x faster than gfx1151 kernels for some operations)
sudo tar -xf therock-nightly-gfx110X-*.tar.gz -C /
sudo tar -xf therock-nightly-gfx1151-*.tar.gz -C /

# Symlink if needed
sudo ln -sf /opt/rocm-nightly /opt/rocm
```

### Option C: No system ROCm — use pip-installed ROCm libraries

The PyTorch wheels from the gfx1151 index bundle their own ROCm libraries. You can skip system ROCm entirely if you only need PyTorch/ComfyUI and don't need `rocminfo`, `rocm-smi`, etc. The tradeoff is no system-level GPU monitoring tools.

### Verify ROCm is functional

```bash
# Quick check
python3 -c "import torch; print('HIP available:', torch.cuda.is_available()); print('Device:', torch.cuda.get_device_name(0))"
# Expected: HIP available: True / Device: AMD Radeon(TM) 8060S Graphics
```

---

## 3. Directory Structure

Everything lives under your home directory. Nothing inside containers or `/opt`.

```
~/comfyui/
├── ComfyUI/                  # Git clone of ComfyUI (pinned to commits)
│   ├── custom_nodes/         # All custom nodes live here
│   ├── models/               # Symlink → ~/comfyui/models/
│   ├── output/               # Symlink → ~/comfyui/output/
│   ├── input/                # Symlink → ~/comfyui/input/
│   └── user/                 # Workflows, settings — persists naturally
├── models/                   # Actual model storage (checkpoints, loras, vae, etc.)
├── output/                   # Generated images/video
├── input/                    # Input images
├── venvs/                    # Python virtual environments
│   ├── comfyui/              # Primary venv (AMD gfx1151 PyTorch)
│   └── nightly/              # Optional: nightly PyTorch venv for testing
├── wheels/                   # Cached .whl files for rollback
├── snapshots/                # Version lock snapshots
├── scripts/                  # Launch scripts, env setup
│   ├── start-comfyui.sh
│   ├── env-vars.sh
│   └── snapshot.sh
└── logs/                     # ComfyUI logs
```

### Create the structure

```bash
mkdir -p ~/comfyui/{models,output,input,venvs,wheels,snapshots,scripts,logs}

# Model subdirectories
mkdir -p ~/comfyui/models/{checkpoints,loras,vae,controlnet,clip,clip_vision,diffusion_models,embeddings,upscale_models,text_encoders}
```

---

## 4. Python Environment & PyTorch

### Install uv (if not already present)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### PyTorch source: Why the index matters more than "stable vs. nightly"

The single biggest performance variable for gfx1151 is whether the PyTorch wheel
includes **gfx1151-compiled hipBLASLt kernels**. Without them, BF16 GEMM drops from
~37 TFLOPS to ~5 TFLOPS — a 7x difference that makes ComfyUI borderline unusable.

Generic PyTorch wheels from `pytorch.org/whl/rocm7.2` are built for the ROCm stack
broadly, not gfx1151 specifically. ROCm 7.1 builds explicitly warn "unsupported
architecture" on gfx1151 and fall back to slow hipBLAS.

AMD maintains a **gfx1151-specific pip index** that ships native wheels with the
correct kernels. These wheels also bundle their own ROCm runtime (as pip packages
like `rocm-sdk-core` and `rocm-sdk-libraries-gfx1151`), so your system ROCm version
does not need to match the wheel's ROCm version.

**Check what's currently available:**
Browse https://repo.amd.com/rocm/whl/gfx1151/torch/ for the latest wheels.
As of 2026-04-25, the newest Linux wheel is `torch-2.10.0+rocm7.12.0` with
Python 3.13 (cp313) support. This changes — always check the index before
installing.

**Recommended: AMD's gfx1151-specific index**
```bash
# Create venv with Python 3.13 (latest version supported by AMD's wheels)
uv venv ~/comfyui/venvs/comfyui --python 3.13
source ~/comfyui/venvs/comfyui/bin/activate

# AMD's official gfx1151-specific builds — pip resolves the latest version
pip install --index-url https://repo.amd.com/rocm/whl/gfx1151/ \
  torch torchvision torchaudio

# Cache the wheels for rollback
pip download --index-url https://repo.amd.com/rocm/whl/gfx1151/ \
  torch torchvision torchaudio \
  -d ~/comfyui/wheels/amd-gfx1151-$(date +%Y%m%d)/
```

**Alternative: AMD nightlies (if the above doesn't have a recent enough build)**
```bash
uv venv ~/comfyui/venvs/nightly --python 3.13
source ~/comfyui/venvs/nightly/bin/activate

pip install --pre torch torchvision torchaudio \
  --index-url https://rocm.nightlies.amd.com/v2/gfx1151/

pip download --pre torch torchvision torchaudio \
  --index-url https://rocm.nightlies.amd.com/v2/gfx1151/ \
  -d ~/comfyui/wheels/nightly-$(date +%Y%m%d)/
```

**Fallback: Generic ROCm (last resort)**
```bash
# Only use if the gfx1151-specific indexes are unavailable or broken.
# Check https://download.pytorch.org/whl/rocm7.2/ for available versions.
pip install torch torchvision torchaudio \
  --index-url https://download.pytorch.org/whl/rocm7.2
# IMPORTANT: Run the GEMM benchmark below to verify hipBLASLt is working.
# If you see ~5 TFLOPS instead of ~25+, switch to the gfx1151-specific index.
```

### CRITICAL: Verify GPU acceleration

After installing PyTorch in either venv:

```bash
python -c "
import torch
print('PyTorch version:', torch.__version__)
print('HIP available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('Device:', torch.cuda.get_device_name(0))
    print('Architecture:', torch.cuda.get_device_properties(0).gcnArchName)
    print('Total memory:', round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 1), 'GB')
    # Quick compute test
    a = torch.randn(1024, 1024, device='cuda', dtype=torch.bfloat16)
    b = torch.randn(1024, 1024, device='cuda', dtype=torch.bfloat16)
    c = torch.mm(a, b)
    print('BF16 matmul test: PASSED')
else:
    print('ERROR: GPU not available — PyTorch may have silently fallen back to CPU')
"
```

If `torch.cuda.is_available()` returns `False`, the installed wheels are CPU-only. Do NOT proceed — revisit the PyTorch installation step.

### Python version note

Python 3.13 is the correct choice for gfx1151 as of April 2026 — AMD's index
ships cp313 wheels. Python 3.14 (Ubuntu 26.04's default) does NOT have PyTorch
wheels available. Python 3.12 also works but 3.13 is preferred since it matches
the latest AMD builds. Always check the wheel filenames at
https://repo.amd.com/rocm/whl/gfx1151/torch/ for supported Python versions
(cpXYZ in the filename = Python X.Y.Z).

---

## 5. ComfyUI Installation

```bash
# Clone ComfyUI
cd ~/comfyui
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI

# Pin to a known-good commit (update this after testing)
# git checkout <commit-hash>

# Activate your venv
source ~/comfyui/venvs/comfyui/bin/activate

# Install ComfyUI dependencies
pip install -r requirements.txt

# Symlink external directories
ln -sf ~/comfyui/models ~/comfyui/ComfyUI/models
ln -sf ~/comfyui/output ~/comfyui/ComfyUI/output
ln -sf ~/comfyui/input ~/comfyui/ComfyUI/input
```

### Alternative: extra_model_paths.yaml (instead of symlinks)

If you prefer not to symlink the models directory, create `~/comfyui/ComfyUI/extra_model_paths.yaml`:

```yaml
comfyui_external:
  base_path: ~/comfyui/models/
  checkpoints: checkpoints/
  loras: loras/
  vae: vae/
  controlnet: controlnet/
  clip: clip/
  clip_vision: clip_vision/
  diffusion_models: diffusion_models/
  embeddings: embeddings/
  upscale_models: upscale_models/
  text_encoders: text_encoders/
```

Note: `extra_model_paths.yaml` only redirects model directories. It does NOT support custom_nodes, output, input, or user directories. Those must be symlinked or left in the default location.

---

## 6. Environment Variables

These are sourced before launching ComfyUI. Save as `~/comfyui/scripts/env-vars.sh`:

```bash
#!/usr/bin/env bash
# ComfyUI environment variables for AMD Strix Halo (gfx1151)
# Last updated: 2026-04-25

# ── GPU Target ──────────────────────────────────────────────────
export HIP_VISIBLE_DEVICES=0

# ── ROCm paths ──────────────────────────────────────────────────
# The PyTorch wheels from repo.amd.com/rocm/whl/gfx1151/ bundle their
# own ROCm runtime (7.12.0 tech preview) via pip packages. System ROCm
# (7.2.1) is only used for diagnostic tools like rocminfo/rocm-smi.
# These paths point to system ROCm for those tools only.
export ROCM_PATH=/opt/rocm
export PATH=$ROCM_PATH/bin:$PATH
export LD_LIBRARY_PATH=$ROCM_PATH/lib:$LD_LIBRARY_PATH

# ── HSA_OVERRIDE_GFX_VERSION ────────────────────────────────────
# DO NOT SET. Native gfx1151 PyTorch wheels from AMD's index are
# compiled for gfx1151 directly.
# See: https://github.com/ROCm/ROCm/issues/6034 (March 2026)
# "TheROCk nightlies ship native gfx1151 kernels.
# HSA_OVERRIDE_GFX_VERSION is no longer needed."
#
# This override is only needed for builds that lack native gfx1151
# support (e.g. some ollama ROCm builds, older generic wheels).
# Setting it unnecessarily can cause silent correctness issues.

# ── SDMA Fix ────────────────────────────────────────────────────
# Prevents "checkerboard" artifacts during large VAE decodes on APUs.
# Multiple independent sources confirm this is needed on gfx1151.
export HSA_ENABLE_SDMA=0

# ── Memory Allocation ──────────────────────────────────────────
# Configures PyTorch's HIP memory allocator for unified memory.
# 0.8 threshold is conservative; 0.9 (from ROCm/TheRock discussion 655)
# trades slightly delayed cleanup for speed. Either works.
export PYTORCH_HIP_ALLOC_CONF="expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512"

# ── MIOpen Cache ────────────────────────────────────────────────
# First run of any new workflow is MUCH slower because MIOpen compiles
# GPU kernels on first use. These are cached to this directory.
# Don't panic on cold starts — they're often 3-5x the warm time.
export MIOPEN_USER_DB_PATH=~/.config/miopen/

# ── PYTORCH_TUNABLEOP_ENABLED ───────────────────────────────────
# DO NOT ENABLE. Multiple reports of it making ComfyUI slower and/or
# crashing the display server on gfx1151.
# See: https://github.com/ROCm/TheRock/issues/2987 (explicitly unsets it)
# See: https://github.com/IgnatBeresnev/comfyui-gfx1151 (removed after testing)

# ── Experimental (leave disabled, test individually later) ──────
# FLASH_ATTENTION_TRITON_AMD_ENABLE=1
#   Mixed results for ComfyUI inference specifically. One user
#   reports no rendering time improvement. Requires flash-attn
#   from the main_perf branch. Test once everything else is stable.
#
# HSA_USE_SVM=0
#   Single source (https://github.com/ROCm/TheRock/issues/2945).
#   May help stability on unified memory APUs. Insufficient data.
```

### Variables status summary

| Variable | Status | Notes |
|----------|--------|-------|
| `HIP_VISIBLE_DEVICES=0` | **Set** | Target the iGPU |
| `HSA_ENABLE_SDMA=0` | **Set** | Fixes VAE artifacts on APUs |
| `PYTORCH_HIP_ALLOC_CONF=...` | **Set** | Core approach agreed, threshold 0.8 |
| `MIOPEN_USER_DB_PATH=...` | **Set** | Cache compiled GPU kernels |
| `HSA_OVERRIDE_GFX_VERSION` | **Do not set** | Not needed with native gfx1151 wheels |
| `PYTORCH_TUNABLEOP_ENABLED` | **Do not set** | Causes slowdowns and crashes |
| `FLASH_ATTENTION_TRITON_AMD_ENABLE` | Defer | Mixed results, test later |
| `HSA_USE_SVM=0` | Defer | Insufficient data |

---

## 7. Launch Script

Save as `~/comfyui/scripts/start-comfyui.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

COMFY_ROOT="$HOME/comfyui"
COMFY_DIR="$COMFY_ROOT/ComfyUI"
LOG_DIR="$COMFY_ROOT/logs"

# ── Select venv ────────────────────────────────────────────────
# Default to comfyui; override with: ./start-comfyui.sh nightly
VENV_NAME="${1:-comfyui}"
VENV_PATH="$COMFY_ROOT/venvs/$VENV_NAME"

if [ ! -d "$VENV_PATH" ]; then
    echo "ERROR: venv '$VENV_NAME' not found at $VENV_PATH"
    echo "Available venvs:"
    ls "$COMFY_ROOT/venvs/"
    exit 1
fi

source "$VENV_PATH/bin/activate"
echo "Using venv: $VENV_NAME ($(python --version), torch $(python -c 'import torch; print(torch.__version__)'))"

# ── Source environment variables ───────────────────────────────
source "$COMFY_ROOT/scripts/env-vars.sh"

# ── ComfyUI launch flags ──────────────────────────────────────
#
# Resolved defaults (confirmed via community research, April 2026):
#
#   --disable-mmap     Critical for gfx1151. Memory mapping above 64GB
#                      is very slow due to a ROCm issue.
#   --use-pytorch-cross-attention
#                      Uses PyTorch's native attention. xformers does
#                      not exist for AMD.
#   --fp32-vae         bf16 has documented bugs on gfx1151 (see
#                      ROCm/ROCm issue 6034). With 128GB unified
#                      memory, fp32's extra cost is irrelevant.
#   --highvram         Keeps models in GPU memory. On unified memory
#                      there's nowhere useful to offload to. Multiple
#                      128GB system configs use this.
#   --disable-smart-memory
#                      Prevents ComfyUI from trying to offload models
#                      to system RAM — counterproductive on unified
#                      memory where "GPU" and "system" RAM are the same.
#
COMFY_FLAGS=(
    --listen 0.0.0.0
    --disable-mmap
    --use-pytorch-cross-attention
    --fp32-vae
    --highvram
    --disable-smart-memory
)

# ── Experimental — test individually ──────────────────────────
# COMFY_FLAGS+=(--fast)               # One source uses it, no data either way
# COMFY_FLAGS+=(--disable-cuda-malloc) # Some unified memory configs use it
# COMFY_FLAGS+=(--mmap-torch-files)   # Different from --disable-mmap; controls
#                                     # PyTorch's safetensors loading path

# ── Launch ─────────────────────────────────────────────────────
cd "$COMFY_DIR"
echo "Starting ComfyUI with flags: ${COMFY_FLAGS[*]}"
echo "Log: $LOG_DIR/comfyui-$(date +%Y%m%d-%H%M%S).log"

python main.py "${COMFY_FLAGS[@]}" 2>&1 | tee "$LOG_DIR/comfyui-$(date +%Y%m%d-%H%M%S).log"
```

```bash
chmod +x ~/comfyui/scripts/start-comfyui.sh
```

### Usage

```bash
# Launch with default venv (comfyui)
~/comfyui/scripts/start-comfyui.sh

# Launch with a different venv (e.g. nightly, if testing)
~/comfyui/scripts/start-comfyui.sh nightly
```

---

## 8. ComfyUI-Manager & Custom Nodes

### Install Manager

```bash
source ~/comfyui/venvs/comfyui/bin/activate
cd ~/comfyui/ComfyUI/custom_nodes

# Manager moved to Comfy-Org as of V4.0 (also installable via pip)
git clone https://github.com/Comfy-Org/ComfyUI-Manager.git
cd ComfyUI-Manager
pip install -r requirements.txt
```

Restart ComfyUI — Manager should appear in the UI menu.

### Important: pip inside the correct venv

Whenever you install custom node dependencies, make sure you're in the correct venv.

```bash
# Check which Python you're using
which python
# Should point to ~/comfyui/venvs/<name>/bin/python
```

---

## 9. Custom Node Migration from Windows

### What to copy via USB

1. **Migration analyzer output** — run `comfyui_migration_analyzer.py` on your
   Windows machine first (see companion script). This scans your install and
   generates a report identifying NVIDIA-specific deps, dependency conflicts,
   install order, and cm-cli commands. Bring `comfyui_migration_report.txt`
   and `comfyui_migration_data.json` on the USB.

2. **Manager snapshot** — In ComfyUI Manager menu → Save Snapshot. Copy the
   JSON file from `<user_dir>/default/ComfyUI-Manager/snapshots/`. This records
   every installed node's git URL and commit hash.

3. **Your personal/custom nodes** (ResolutionMaster, cxSlider, anything you wrote):
   Copy the entire folder. These are pure Python — they'll work without changes.

4. **Your workflows** (`.json` files from the ComfyUI user directory):
   Copy into `~/comfyui/ComfyUI/user/default/workflows/` (check the `user/`
   directory structure after first launch).

5. **Your `extra_model_paths.yaml`** (if you had one on Windows):
   This will need path adjustments for Linux but the structure is the same.

### What NOT to copy

- **Standard custom nodes** — restore via Manager snapshot + cm-cli instead.
  Their Windows dependencies (CUDA-specific packages) won't work on AMD.
  Manager will pull the correct deps for your platform.

- **The `venv`/`python_embedded` directory**: Completely platform-specific.

- **Any `.dll` files or Windows-compiled binaries**.

### Restoring nodes via cm-cli (on Linux)

After Manager is installed on the new system:

```bash
source ~/comfyui/venvs/comfyui/bin/activate
cd ~/comfyui/ComfyUI

# Restore from the Windows snapshot (clones all nodes + attempts pip deps)
python custom_nodes/ComfyUI-Manager/cm-cli.py restore-snapshot \
  /path/to/usb/snapshot.json --pip-non-url

# Safety net: reinstall any deps that the snapshot missed
python custom_nodes/ComfyUI-Manager/cm-cli.py restore-dependencies

# Copy your personal nodes manually
cp -r /media/usb/ResolutionMaster custom_nodes/
cp -r /media/usb/cxSlider custom_nodes/
```

Note: `restore-snapshot` re-clones nodes at the exact commit hashes recorded
in the snapshot. `--pip-non-url` also restores PyPI packages. The separate
`restore-dependencies` call scans all nodes' `requirements.txt` and `install.py`
as a catch-all for anything the snapshot missed (there is a known bug where
snapshot pip restoration doesn't always fire). Cross-node dependency conflicts
may still occur and need to be resolved individually.

### Reviewing the migration report

Upload or paste `comfyui_migration_report.txt` into Claude. The report flags
NVIDIA-specific deps by severity so you can address issues systematically
rather than discovering them one crash at a time.

### Node compatibility on AMD (from your actual install)

**BROKEN — will not work on AMD:**

| Node | Blocker | Notes |
|------|---------|-------|
| ComfyUI-nunchaku | `nunchaku` is CUDA-only | SVDQuant has no ROCm support. No workaround. |
| ComfyUI-GIMM-VFI | `cupy-cuda12x` | CuPy has no AMD pip package. Dead on arrival unless ported. |

**NEEDS PACKAGE SWAP:**

| Node | Package | Action |
|------|---------|--------|
| comfyui-rmbg | `onnxruntime-gpu` | Swap with `onnxruntime-rocm`. After Manager installs the node, run: `pip uninstall onnxruntime-gpu && pip install onnxruntime-rocm` |

**NEEDS INVESTIGATION:**

| Node | Package | Notes |
|------|---------|-------|
| ComfyUI-JoyCaption | `bitsandbytes` | Experimental ROCm support exists. May need source build for gfx1151. Test after install. |
| Boyonodes | `bitsandbytes` | Same as above. |

**FALSE POSITIVES — flagged but actually fine:**

11 nodes list `torch`, `torchvision`, or `triton` in their requirements.txt. These are just
declaring a minimum version dependency, not forcing a CUDA build. PyTorch gets installed
at the venv level with the correct ROCm build; nodes inherit it automatically. `triton` is
bundled with the ROCm PyTorch wheels as `triton-rocm`.

**DEPENDENCY CONFLICTS TO WATCH:**

| Package | Conflict | Risk |
|---------|----------|------|
| `ollama` | comfyui-ollama-describer wants `>=0.4.8`, comfyui-ollama hard-pins `==0.6.0` | Low — pin to `0.6.0` satisfies both unless describer needs a newer API. |
| `numpy` | comfyui-sam2 wants `<2`, RES4LYF wants `>=1.26.4` | Medium — solvable now (`1.26.x`) but will break when numpy 1.x is EOL'd. |
| `diffusers` | ComfyUI-Omini-Kontext installs from git HEAD, others pin `>=0.33.0` | High — git HEAD can silently break other nodes. Consider pinning Omini-Kontext to a stable diffusers release after install. |

**Everything else (78 of 84 nodes):** Expected to work without modification. The remaining
nodes are either pure Python, have no GPU-specific dependencies, or use standard
libraries that work cross-platform.

### The audio tensor bug

ComfyUI has a bug where audio tensors don't get moved to CPU memory before saving. On NVIDIA this works by accident. On AMD it crashes. If you generate video with audio (LTX-2, Hunyuan Video with audio, etc.), you'll need to apply a one-line patch. Check the bkpaine guide (linked in Sources) for the `sed` command.

---

## 10. Version Locking & Rollback

### The core problem

ComfyUI-Manager installs custom node dependencies individually, in a specific order,
with later nodes sometimes overwriting earlier nodes' pinned versions. A `pip freeze`
captures the *final state* but not the *installation sequence* that produced it.
Reinstalling from a frozen requirements file (batch install) often fails because pip
resolves dependencies differently than the sequential Manager approach.

See: https://github.com/comfyanonymous/ComfyUI/discussions/1959

### Recommended approach: tar snapshots

The only reliable way to capture a working state is to archive the actual binary
contents of the venv and custom_nodes together. This is large (5-15GB) but
guarantees an exact restoration.

### Snapshot script

Save as `~/comfyui/scripts/snapshot.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

COMFY_ROOT="$HOME/comfyui"
SNAPSHOT_NAME="${1:-$(date +%Y%m%d-%H%M%S)}"
SNAPSHOT_DIR="$COMFY_ROOT/snapshots/$SNAPSHOT_NAME"

mkdir -p "$SNAPSHOT_DIR"

echo "Creating snapshot: $SNAPSHOT_NAME"

# 1. Record metadata (for reference — not used for restore)
cd "$COMFY_ROOT/ComfyUI"
git rev-parse HEAD > "$SNAPSHOT_DIR/comfyui-commit.txt"
git log --oneline -1 >> "$SNAPSHOT_DIR/comfyui-commit.txt"

echo "# Custom node commits" > "$SNAPSHOT_DIR/custom-nodes.txt"
for dir in custom_nodes/*/; do
    if [ -d "$dir/.git" ]; then
        node_name=$(basename "$dir")
        commit=$(cd "$dir" && git rev-parse HEAD 2>/dev/null || echo "unknown")
        echo "$node_name $commit" >> "$SNAPSHOT_DIR/custom-nodes.txt"
    fi
done

source "$COMFY_ROOT/venvs/comfyui/bin/activate"
pip freeze > "$SNAPSHOT_DIR/requirements-frozen.txt"

python -c "
import torch
print('torch:', torch.__version__)
print('hip:', torch.version.hip if hasattr(torch.version, 'hip') else 'N/A')
print('cuda_available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('device:', torch.cuda.get_device_name(0))
" > "$SNAPSHOT_DIR/pytorch-info.txt"

# 2. Copy scripts and config
cp "$COMFY_ROOT/scripts/env-vars.sh" "$SNAPSHOT_DIR/"
cp "$COMFY_ROOT/scripts/start-comfyui.sh" "$SNAPSHOT_DIR/"
[ -f "$COMFY_ROOT/ComfyUI/extra_model_paths.yaml" ] && \
    cp "$COMFY_ROOT/ComfyUI/extra_model_paths.yaml" "$SNAPSHOT_DIR/"

# 3. Tar the venv + custom_nodes (the actual snapshot)
echo "Archiving venv..."
tar -cf "$SNAPSHOT_DIR/venv.tar" -C "$COMFY_ROOT/venvs" comfyui/

echo "Archiving custom_nodes..."
tar -cf "$SNAPSHOT_DIR/custom_nodes.tar" -C "$COMFY_ROOT/ComfyUI" custom_nodes/

echo ""
echo "Snapshot saved to: $SNAPSHOT_DIR"
du -sh "$SNAPSHOT_DIR"/*
echo ""
echo "Total:"
du -sh "$SNAPSHOT_DIR"
```

```bash
chmod +x ~/comfyui/scripts/snapshot.sh
```

### Taking a snapshot

```bash
# After confirming everything works:
~/comfyui/scripts/snapshot.sh working-2026-04-25
```

### Restoring from a snapshot

```bash
SNAPSHOT_DIR=~/comfyui/snapshots/working-2026-04-25

# 1. Restore venv
rm -rf ~/comfyui/venvs/comfyui
tar -xf "$SNAPSHOT_DIR/venv.tar" -C ~/comfyui/venvs/

# 2. Restore custom_nodes
rm -rf ~/comfyui/ComfyUI/custom_nodes
tar -xf "$SNAPSHOT_DIR/custom_nodes.tar" -C ~/comfyui/ComfyUI/

# 3. Optionally reset ComfyUI core to the recorded commit
cd ~/comfyui/ComfyUI
git checkout $(head -1 "$SNAPSHOT_DIR/comfyui-commit.txt")

# 4. Restore scripts
cp "$SNAPSHOT_DIR/env-vars.sh" ~/comfyui/scripts/
cp "$SNAPSHOT_DIR/start-comfyui.sh" ~/comfyui/scripts/
```

### Future improvement: filesystem-level snapshots

If disk I/O performance from tar archives becomes an issue, or if you want
instant snapshots without the multi-GB cost, a loopback btrfs filesystem
mounted at `~/comfyui/` would provide copy-on-write snapshots. This can
be set up on top of your existing ext4 root without repartitioning.
See Section 12 notes for details.

---

## 11. Performance Tuning Notes

### First-run penalty

The first run of any new workflow is significantly slower (3-5x) because MIOpen compiles GPU kernels on first use and caches them to `~/.config/miopen/`. Subsequent runs use the cached kernels. Don't panic on cold starts.

### Realistic performance expectations vs. RTX 4090

Community-validated ballpark numbers (properly tuned):

| Workflow | Strix Halo (128GB) | RTX 4090 (24GB) |
|----------|-------------------|-----------------|
| SDXL 1024×1024, 20 steps | ~25-45s | ~4-8s |
| Flux.1-dev FP16, 20 steps | 2-4 min | ~20-30s |
| Flux.1-dev FP8 + Lightning 4-step | ~30-60s | ~5-10s |
| WAN 2.2 14B I2V, short clip | 8-15 min | OOM or heavy offload |

The Strix Halo's advantage is memory capacity, not speed. You can run models at full precision that simply don't fit on a 24GB card.

### GPU power management

The APU's power management can leave the chip throttled without intervention. Install CoreCtrl for manual control:

```bash
sudo apt install corectrl
```

Set the GPU to performance mode when running ComfyUI.

### hipBLASLt performance

hipBLASLt is critical for BF16 performance on gfx1151. Without it, compute throughput collapses from ~37 TFLOPS to ~5 TFLOPS. The AMD gfx1151-specific PyTorch wheels from `repo.amd.com/rocm/whl/gfx1151/` should include it. Verify:

```bash
python -c "
import torch
# Quick GEMM test
a = torch.randn(4096, 4096, device='cuda', dtype=torch.bfloat16)
b = torch.randn(4096, 4096, device='cuda', dtype=torch.bfloat16)
import time
# Warmup
for _ in range(5): torch.mm(a, b)
torch.cuda.synchronize()
start = time.time()
for _ in range(20): torch.mm(a, b)
torch.cuda.synchronize()
elapsed = (time.time() - start) / 20
tflops = 2 * 4096**3 / elapsed / 1e12
print(f'BF16 GEMM: {elapsed*1000:.1f}ms, {tflops:.1f} TFLOPS')
print('(Expect ~25-37 TFLOPS with hipBLASLt, ~5 TFLOPS without)')
"
```

### ROCm compiler regression workaround

A compiler regression ([llvm/llvm-project issue 147700](https://github.com/llvm/llvm-project/issues/147700)) affected loop unrolling on gfx1151, causing performance drops in ROCm 7+ builds vs. ROCm 6.4.4. The kyuz0 toolboxes apply a workaround (`-mllvm --amdgpu-unroll-threshold-local=600`). If you experience unexpectedly slow performance, this may be relevant — see [kyuz0's llama.cpp fix](https://github.com/ggml-org/llama.cpp/issues/19984) for details.

---

## 12. Known Issues & Conflicts

### The 64GB single-allocation ceiling

ROCm on gfx1151 has a known issue where memory mapping above 64GB is very slow. The `--disable-mmap` flag mitigates this for ComfyUI. This affects any application that attempts large contiguous memory allocations, not just ComfyUI.

### Official PyTorch wheels silently fall back to CPU

Standard PyTorch wheels from `download.pytorch.org/whl/` (without the ROCm or gfx1151 specifier) will install, detect the GPU, but fail on actual compute — producing "HIP error: invalid device function". Always use the gfx1151-specific index.

### ComfyUI breaks custom nodes frequently

ComfyUI's development pace means custom nodes that haven't been updated in >3 months may have issues. This is not AMD-specific — it's a ComfyUI ecosystem problem. Manager helps, but expect breakage when updating ComfyUI. This is exactly why the version-locking strategy matters.

### flash-attention on AMD

Flash attention can be enabled through Triton's backend on AMD using `FLASH_ATTENTION_TRITON_AMD_ENABLE=1`. The flash-attn package must be installed from the `main_perf` branch. This is not fully equivalent to NVIDIA's native flash attention. Community testing for ComfyUI specifically shows mixed results — one user in the ComfyUI discussions reported no rendering time improvement, while [ROCm/ROCm issue 6034](https://github.com/ROCm/ROCm/issues/6034) documents a 19x speedup for attention in ML training workloads. The benefit may depend on the specific workflow.

### HSA_OVERRIDE_GFX_VERSION — resolved

This variable tells the ROCm runtime to treat the GPU as a different architecture.
Many older guides set it to `11.5.1` or `11.0.0` as a workaround for ROCm builds
that lacked native gfx1151 support. **Do not set it with native gfx1151 PyTorch
wheels** (from `repo.amd.com/rocm/whl/gfx1151/`). This is confirmed in
https://github.com/ROCm/ROCm/issues/6034 (March 2026), which explicitly states
the override is no longer needed and recommends this be documented prominently. Setting it unnecessarily can cause silent correctness
issues. The override is still needed for some non-PyTorch tools (e.g., certain
ollama builds) that don't ship native gfx1151 kernels.

---

## 13. Sources & References

All information in this guide was compiled from the following sources (verified as of 2026-04-25):

### Primary references

- **kyuz0 ComfyUI toolboxes:** https://github.com/kyuz0/amd-strix-halo-comfyui-toolboxes
- **kyuz0 Strix Halo toolboxes (llama.cpp):** https://github.com/kyuz0/amd-strix-halo-toolboxes
- **llm-tracker.info Strix Halo page (lhl):** https://llm-tracker.info/_TOORG/Strix-Halo
  Community reference for Strix Halo performance data, ROCm setup, and environment variables.
- **AMD official Strix Halo optimization guide:** https://rocm.docs.amd.com/en/latest/how-to/system-optimization/strixhalo.html
- **AMD official PyTorch + ComfyUI install:** https://rocm.docs.amd.com/en/7.9.0-preview/install/pytorch-comfyui.html
- **ComfyUI official repo:** https://github.com/comfy-org/ComfyUI

### Docker/container approaches (useful for env var and flag reference)

- **hec-ovi/comfyui-strix-docker:** https://github.com/hec-ovi/comfyui-strix-docker
  Docker Compose approach with ROCm 7.10 TheRock. Good reference for volume mounts and env vars.
- **IgnatBeresnev/comfyui-gfx1151:** https://github.com/IgnatBeresnev/comfyui-gfx1151
  Docker approach using AMD's rocm/pytorch base image. Flash attention via Triton documented here. Tested and removed `PYTORCH_TUNABLEOP_ENABLED` after finding it degraded performance and crashed the display server.

### Issue trackers and discussions

- **ROCm/ROCm issue 6034 (bkpaine, March 2026):** 93 ML experiments on gfx1151 — documents 5 critical bf16 bugs, confirms HSA_OVERRIDE_GFX_VERSION no longer needed with native wheels, 19x AOTriton attention speedup.
  https://github.com/ROCm/ROCm/issues/6034
- **ROCm/TheRock discussion 655:** Self-contained gfx1151 PyTorch wheels — includes working launch scripts with env vars. User config uses `--fp32-vae --fast --disable-cuda-malloc --normalvram`.
  https://github.com/ROCm/TheRock/discussions/655
- **ROCm/TheRock issue 2945:** bitsandbytes + precision issues on gfx1151 — documents env vars, uses `--highvram`. Traces bf16 audio tensor crash root cause.
  https://github.com/ROCm/TheRock/issues/2945
- **ROCm/TheRock issue 2987:** Memory management creep on gfx1151 — user explicitly unsets `PYTORCH_TUNABLEOP_ENABLED`, uses `--gpu-only --disable-smart-memory`.
  https://github.com/ROCm/TheRock/issues/2987
- **pytorch/pytorch issue 171687:** LLM decode dominated by hipMemcpyWithStream on gfx1151 — documents memory residency/paging issue on unified memory.
  https://github.com/pytorch/pytorch/issues/171687
- **ROCm/ROCm issue 4748 (lhl):** gfx1100 kernels 2-6x faster than gfx1151 — performance regression tracking.
  https://github.com/ROCm/ROCm/issues/4748
- **Comfy-Org/ComfyUI discussion 12761:** AMD GPU migration from Windows to Linux — documents flash attention test results ("don't bother" for ComfyUI rendering).
  https://github.com/Comfy-Org/ComfyUI/discussions/12761

### Community guides

- **cdbb_writes — From bare metal to AI powerhouse (Medium, Dec 2025):** https://medium.com/@cdbb_writes/from-bare-metal-to-ai-powerhouse-setting-up-amds-strix-halo-a58a1f3bc675
  No-containers, no-venv native install. Documents UMA=512MB BIOS setting rationale.
- **tinycomputers.io ROCm 7.0→7.2 upgrade guide:** https://tinycomputers.io/posts/upgrading-rocm-7.0-to-7.2-on-amd-strix-halo-gfx1151.html
- **Blog: First impressions with ROCm and Strix Halo (2026-04-18):** https://blog.marcoinacio.com/posts/my-first-impressions-rocm-strix-halo/
  Demonstrates uv + pyproject.toml based setup with pinned torch versions.
- **Smithery strix-halo-setup skill:** https://smithery.ai/skills/ianbarber/strix-halo-setup
  Documents Python version recommendations and PyTorch installation sources.

### Hardware-specific

- **Framework Community — ROCm stable configurations (2026-01):** https://community.frame.work/t/linux-rocm-january-2026-stable-configurations-update/79876
- **bkpaine AMD Strix Halo AI Guide:** https://github.com/bkpaine1/AMD-Strix-Halo-AI-Guide
  Daily-driver reference. Contains the audio tensor bug fix.

---

*This guide will need updates as ROCm, PyTorch, and ComfyUI evolve. Take a snapshot after every confirmed-working state.*
