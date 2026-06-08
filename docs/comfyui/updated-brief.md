# ComfyUI on AMD gfx1151 — Complete Setup Brief

**Purpose:** Standalone reference capturing all research and decisions from
prior conversations. A new chat should be able to pick this up and continue
without re-researching anything.
**Date:** 2026-04-27 (rev 2)
**Status:** Pre-install. Directory layout finalized. Next step is updating
the install template (`comfyui.toml`) and running the install.

---

## Hardware & OS — Confirmed

- **Machine:** MS-S1 MAX
- **CPU/GPU:** AMD Ryzen AI Max+ 395, Radeon 8060S (gfx1151), 128GB unified memory
- **OS:** Ubuntu 26.04 LTS (Resolute Raccoon) — clean install, already done
- **Kernel:** 7.0.0-14-generic (minimum required: 6.18.4)
- **Firmware:** linux-firmware 20260319 (blocklisted version is 20251125 — we're clear)
- **System ROCm:** 7.2.1 (production release, no amdgpu-dkms)
- **Filesystem:** ext4 (no btrfs/zfs — relevant for snapshot strategy)
- **GPU verified:** `rocminfo` shows gfx1151, Marketing Name: AMD Radeon 8060S
- **Devices:** `/dev/kfd` and `/dev/dri/renderD128` accessible
- **User groups:** video, render — already configured
- **System Python:** 3.14.4 — too new for PyTorch, NOT used for ComfyUI
- **uv:** Not yet installed, needed for venv creation
- **kyuz0 toolbox:** Removed (was limiting — everything under /opt, wiped on refresh)

### BIOS settings

- **UMA Framebuffer:** Set to smallest available (512MB or 1GB). This is static
  display carve-out only — does NOT affect GPU compute memory. GPU compute
  uses GTT which dynamically claims system RAM.
- **TDP mode:** MS-S1 MAX has preset modes (Performance/Balance/Quiet/Rack).
  No custom wattage input on this board.

---

## Python & PyTorch — Decided

### Python version: 3.13

AMD's gfx1151 pip index ships cp313 wheels. System Python 3.14 has no PyTorch
wheels available. This matches what ComfyUI-portable ships (Python 3.13).
Use `uv` to create a Python 3.13 venv without touching system Python.

### Venv creation: `uv venv --seed`

`uv venv` creates a minimal venv without pip by default. The `--seed` flag
is **required** — it installs real pip into the venv. Without it,
ComfyUI-Manager crashes on startup because it calls `pip list` and
`pip freeze` in its security scan prestartup script, regardless of whether
`use_uv` is enabled in Manager's config.
Source: https://github.com/Comfy-Org/ComfyUI-Manager/issues/1828

The venv created by `uv venv --seed` is structurally identical to one from
`python -m venv` (standard PEP 405). The only differences are cosmetic
metadata fields in `pyvenv.cfg` (`uv = <version>`, `implementation = CPython`)
that nothing reads. ComfyUI core performs zero venv inspection — it uses
whatever Python it's invoked with. Manager's only venv-relevant check is
whether pip exists.
Source: https://docs.astral.sh/uv/pip/environments/

### PyTorch source: AMD's gfx1151-specific index

**Index URL:** `https://repo.amd.com/rocm/whl/gfx1151/`
**Browse available wheels:** `https://repo.amd.com/rocm/whl/gfx1151/torch/`

As of 2026-04-25, the newest Linux wheel is:
`torch-2.10.0+rocm7.12.0-cp313-cp313-linux_x86_64.whl`

**This will change.** Always check the index for the latest before installing.
Do NOT pin a specific version in docs — let pip resolve the latest from the index.

### `--extra-index-url` is required

AMD's gfx1151 index only hosts torch, torchvision, torchaudio, and ROCm SDK
packages. Torch's transitive dependencies (`filelock`, `networkx`, `sympy`,
torchvision's `pillow`, etc.) are NOT on the AMD index. Using `--index-url`
alone replaces PyPI entirely, so pip can't resolve those deps and the install
fails with "no matching distribution."

**Always pair with PyPI fallback:**
```bash
pip install torch torchvision torchaudio \
  --index-url https://repo.amd.com/rocm/whl/gfx1151/ \
  --extra-index-url https://pypi.org/simple/
```

This applies to all install commands that use the AMD index (stable, nightly,
and any custom node that needs AMD-specific wheels).

### Why this index, not others

The critical performance variable is whether the wheel includes
**gfx1151-compiled hipBLASLt kernels**. Without them, BF16 GEMM drops from
~37 TFLOPS to ~5 TFLOPS — a 7x difference.

- **`repo.amd.com/rocm/whl/gfx1151/`** — AMD's official, architecture-specific
  builds. Includes hipBLASLt. **Use this.**
- **`rocm.nightlies.amd.com/v2/gfx1151/`** — Also gfx1151-specific but bleeding
  edge. Fallback if the above doesn't have a recent enough build.
- **`download.pytorch.org/whl/rocm7.2`** — Generic ROCm wheels. NOT confirmed
  to include gfx1151 hipBLASLt kernels. Last resort only.

### ROCm version mismatch is fine

The wheels bundle their own ROCm runtime (currently 7.12.0 tech preview) via
pip packages (`rocm-sdk-core`, `rocm-sdk-libraries-gfx1151`). System ROCm 7.2.1
is independent and only used for diagnostic tools (`rocminfo`, `rocm-smi`).

### GEMM benchmark to verify hipBLASLt

Run after installing PyTorch — must show ~25-37 TFLOPS, not ~5:

```python
import torch, time
a = torch.randn(4096, 4096, device='cuda', dtype=torch.bfloat16)
b = torch.randn(4096, 4096, device='cuda', dtype=torch.bfloat16)
for _ in range(5): torch.mm(a, b)  # warmup
torch.cuda.synchronize()
start = time.time()
for _ in range(20): torch.mm(a, b)
torch.cuda.synchronize()
elapsed = (time.time() - start) / 20
tflops = 2 * 4096**3 / elapsed / 1e12
print(f'BF16 GEMM: {elapsed*1000:.1f}ms, {tflops:.1f} TFLOPS')
print('(Expect ~25-37 TFLOPS with hipBLASLt, ~5 TFLOPS without)')
```

---

## Environment Variables — Resolved

### Set these (strong consensus, multiple sources):

| Variable | Value | Rationale |
|----------|-------|-----------|
| `HIP_VISIBLE_DEVICES` | `0` | Target the iGPU |
| `HSA_ENABLE_SDMA` | `0` | Fixes checkerboard artifacts during VAE decode on APUs |
| `PYTORCH_HIP_ALLOC_CONF` | `backend:native,expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512` | Memory allocator tuning for unified memory. `backend:native` selects PyTorch's native allocator (some ROCm shell profiles set `backend:malloc` which [crashes PyTorch](https://github.com/ROCm/ROCm/issues/6034)). 0.8 threshold is conservative; 0.9 also works (used in [ROCm/TheRock discussion 655](https://github.com/ROCm/TheRock/discussions/655)). |
| `MIOPEN_USER_DB_PATH` | `~/.config/miopen/` | Cache for compiled GPU kernels. First-run is 3-5x slower without warm cache. |
| `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL` | `1` | Enables experimental AOTriton SDPA kernels for gfx1151. [ROCm/ROCm issue 6034](https://github.com/ROCm/ROCm/issues/6034) documents SDPA going from 44ms to 2.3ms per call (19x). Used in [ROCm/TheRock issue 3128](https://github.com/ROCm/TheRock/issues/3128) for SD3 inference and [kyuz0's vLLM toolboxes](https://deepwiki.com/kyuz0/amd-strix-halo-vllm-toolboxes/5.2-software-stack). ROCm PyTorch docs confirm [experimental AOTriton support for gfx1151](https://rocm.docs.amd.com/en/latest/compatibility/ml-compatibility/pytorch-compatibility.html). **Note:** This is a DIFFERENT variable from `FLASH_ATTENTION_TRITON_AMD_ENABLE` — AOTriton operates at the PyTorch SDPA level, not the flash-attn package level. |

### Do NOT set (confirmed harmful or unnecessary):

| Variable | Why not |
|----------|---------|
| `HSA_OVERRIDE_GFX_VERSION` | NOT needed with native gfx1151 wheels. https://github.com/ROCm/ROCm/issues/6034 explicitly confirms. Setting it can cause silent correctness issues. Only needed for non-native builds (e.g. some ollama ROCm builds). |
| `PYTORCH_TUNABLEOP_ENABLED` | Causes slowdowns and display server crashes on gfx1151. https://github.com/ROCm/TheRock/issues/2987 explicitly unsets it. IgnatBeresnev's Docker repo removed it after testing. |

### Deferred (test individually later):

| Variable | Status |
|----------|--------|
| `FLASH_ATTENTION_TRITON_AMD_ENABLE=1` | Mixed results for ComfyUI inference. One user reports no rendering time improvement. 19x speedup was for ML training, not inference. Requires flash-attn from main_perf branch. |
| `HSA_USE_SVM=0` | Single source (https://github.com/ROCm/TheRock/issues/2945). Insufficient data. |

---

## Launch Flags — Resolved

### Use these (confirmed via research):

| Flag | Rationale |
|------|-----------|
| `--disable-mmap` | Critical. Memory mapping above 64GB is very slow on gfx1151 due to a known ROCm memory residency issue (see [pytorch/pytorch issue 171687](https://github.com/pytorch/pytorch/issues/171687)). |
| `--use-pytorch-cross-attention` | xformers does not exist for AMD. Uses PyTorch's native attention. |
| `--fp32-vae` | bf16 has documented bugs on gfx1151 (https://github.com/ROCm/ROCm/issues/6034). With 128GB unified memory, fp32's extra cost is irrelevant. |
| `--highvram` | Keeps models in GPU memory. On unified memory there's nowhere useful to offload to. Multiple 128GB configs use this. |
| `--disable-smart-memory` | Prevents ComfyUI from offloading models — counterproductive on unified memory. Used in [ROCm/TheRock discussion 655](https://github.com/ROCm/TheRock/discussions/655) and [ROCm/TheRock issue 2987](https://github.com/ROCm/TheRock/issues/2987). |
| `--listen 0.0.0.0` | Remote access from LAN (MS-S1 MAX is accessed via RDP). |

### Test individually (insufficient data to default):

| Flag | Notes |
|------|-------|
| `--fast` | One source uses it. No data either way. |
| `--disable-cuda-malloc` | Some unified memory configs use it. |
| `--mmap-torch-files` | Different from --disable-mmap. Controls PyTorch's safetensors loading path. |

### Not needed:

| Flag | Why |
|------|-----|
| `--windows-standalone-build` | Just auto-launches browser. Linux equivalent is `--auto-launch`. Source: `comfy/cli_args.py` |

---

## Directory Architecture — Finalized

### Design: Mirror ComfyUI-portable

The layout follows the Windows ComfyUI-portable structure as closely as
possible. This makes the install familiar to anyone who's used portable, and
means ComfyUI + Manager operate in the same relative-path environment they
were designed for. No symlinks, no `data/` indirection — models, output,
input, custom_nodes all stay in their default locations inside `ComfyUI/`.

The Windows portable build downloads an embedded Python distribution
(`python-3.13.x-embed-amd64.zip`) into `python_embeded/`, then bootstraps
pip via `get-pip.py`. Our Linux equivalent uses `uv venv --seed` to create
a standard venv at the same relative path. A venv is a superset of the
embedded distribution — it has everything the embedded one has plus
activation scripts and `pyvenv.cfg`. ComfyUI and Manager don't care about
the difference.
Source: https://github.com/Comfy-Org/ComfyUI/blob/master/.github/workflows/stable-release.yml

**Default location:** `~/ai-stack/comfyui-halo` (user-configurable via the
setup tool's `comfyui_root` setting). Keeps `~/` uncluttered.

### Layout

```
~/ai-stack/comfyui-halo/              # Root (≡ ComfyUI_windows_portable/)
├── ComfyUI/                          # git clone
│   ├── custom_nodes/                 # in-tree (no symlink)
│   │   └── ComfyUI-Manager/         # Manager lives here
│   ├── models/                       # in-tree (no symlink)
│   │   ├── checkpoints/
│   │   ├── loras/
│   │   ├── vae/
│   │   ├── controlnet/
│   │   ├── clip/
│   │   ├── clip_vision/
│   │   ├── diffusion_models/
│   │   ├── embeddings/
│   │   ├── upscale_models/
│   │   └── text_encoders/
│   ├── output/                       # in-tree (no symlink)
│   ├── input/                        # in-tree (no symlink)
│   ├── user/                         # workflows, settings — created by ComfyUI
│   └── main.py
├── python_embeded/                   # uv venv --seed, Python 3.13 (≡ python_embeded/)
│   ├── bin/python
│   ├── lib/python3.13/site-packages/
│   └── wheels/                       # cached .whl files for rollback
├── update/                           # update scripts
│   ├── update_comfyui.sh
│   └── update_comfyui_and_python_dependencies.sh
├── snapshots/                        # tar-based rollback snapshots
└── run_amd_gpu.sh                    # launch script (≡ run_nvidia_gpu.bat)
```

### What's disposable vs. persistent

Even without the `data/` separation, the principle still holds:

**Disposable (nuke and rebuild):** `ComfyUI/` (re-clone), `python_embeded/`
(re-create venv, reinstall deps). Recovery path: re-clone + `cm-cli
restore-dependencies` rebuilds deps from the nodes still in `custom_nodes/`.

**Persistent (back up before nuking):** `ComfyUI/custom_nodes/`,
`ComfyUI/models/`, `ComfyUI/output/`, `ComfyUI/input/`, `ComfyUI/user/`,
`python_embeded/wheels/`, `snapshots/`. The tar snapshot strategy archives
`python_embeded/` and `ComfyUI/custom_nodes/` together.

### Launch script

`run_amd_gpu.sh` — equivalent of the Windows `run_nvidia_gpu.bat`:

```bash
#!/bin/bash
cd "$(dirname "$0")"
HSA_ENABLE_SDMA=0 \
HIP_VISIBLE_DEVICES=0 \
PYTORCH_HIP_ALLOC_CONF="backend:native,expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512" \
TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1 \
MIOPEN_USER_DB_PATH="$HOME/.config/miopen/" \
./python_embeded/bin/python -s ComfyUI/main.py \
  --disable-mmap --use-pytorch-cross-attention --fp32-vae \
  --highvram --disable-smart-memory --listen 0.0.0.0
```

The `-s` flag prevents user site-packages from contaminating the environment,
matching the Windows portable convention.

### Why no symlinks

The earlier proposal used symlinks from `ComfyUI/` into a `data/` directory
to separate persistent from disposable state. This added complexity:
`COMFYUI_PATH` resolution through symlinks was untested, cm-cli might resolve
Manager's location through the symlink and land in the wrong directory, and
no one has documented symlinked `custom_nodes/` working with Manager.

Keeping everything in-tree matches how portable works. The tradeoff is that
nuking `ComfyUI/` requires backing up persistent dirs first, but the tar
snapshot strategy already handles this, and `cm-cli restore-dependencies`
can rebuild from surviving custom_nodes if the venv is rebuilt.

---

## ComfyUI-Manager & cm-cli — Confirmed Requirements

### Manager path

Manager must live at exactly `ComfyUI/custom_nodes/ComfyUI-Manager`.
Source: https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/README.md

### cm-cli venv requirement

"It must be run in the same Python environment as the one running ComfyUI.
If using a venv, you must run it with the venv activated."
Source: https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/docs/en/cm-cli.md

All cm-cli commands must use the venv Python (substitute your actual root):

```bash
~/ai-stack/comfyui-halo/python_embeded/bin/python -s \
  ~/ai-stack/comfyui-halo/ComfyUI/custom_nodes/ComfyUI-Manager/cm-cli.py <command>
```

Never bare `python`, never system Python 3.14.

### COMFYUI_PATH

If unset, cm-cli resolves it relative to Manager's location:
`custom_nodes/ComfyUI-Manager/../../`. With the in-tree layout (no symlinks),
this resolves correctly to `ComfyUI/`. Setting it explicitly is still good
practice for scripts:

```bash
export COMFYUI_PATH=~/ai-stack/comfyui-halo/ComfyUI
```

### Manager and uv-created venvs

Manager's `manager_util.py` has a `get_pip_cmd()` function that checks for
pip availability in this order: `python -m pip` → `python -m uv` →
`shutil.which('uv')`. Even with `use_uv = True` in config.ini, Manager
**still calls `pip list` and `pip freeze`** directly (in `get_installed_packages()`
and the security scan prestartup script). This is why `--seed` is required
when creating the venv with uv — without pip, Manager crashes at startup.
Source: https://github.com/Comfy-Org/ComfyUI-Manager/issues/1828

Manager also checks for `'python_embeded' in sys.executable` to detect
Windows portable installs and add the `-s` flag. This returns `False` for
our Linux venv path even though the directory is named `python_embeded/`,
because `sys.executable` resolves to the real Python binary path inside the
venv (e.g., `python_embeded/bin/python`), not the embedded distribution check
Manager is looking for. This is fine — we pass `-s` in the launch script
ourselves.

### restore-dependencies supports the "kept nodes, nuked venv" scenario

"This command can be used if custom nodes are installed under the
ComfyUI/custom_nodes path but their dependencies are not installed.
It can also be utilized if ComfyUI is reinstalled and only the custom_nodes
path has been backed up and restored."

This is the recovery path when `python_embeded/` is rebuilt: custom_nodes
are still in-tree, and `restore-dependencies` reinstalls their pip deps.

### pip_auto_fix.list — dependency drift protection

If you create `pip_auto_fix.list` in the Manager directory (format like
requirements.txt), Manager automatically restores the specified versions on
startup when they get overwritten by custom node installations.

Useful for AMD-specific pins (e.g., keeping onnxruntime-rocm from being
overwritten by a node that wants onnxruntime-gpu).

**Caveat (educated guess):** This likely only handles version pinning, not
package name swaps. Testing needed.

### comfy-cli — NOT recommended for gfx1151

comfy-cli manages workspaces and venvs, but installs PyTorch from default
indexes which don't include gfx1151 wheels. Manual PyTorch install is
required. Don't use comfy-cli — use cm-cli directly for node management.

---

## Custom Node Migration — Plan

### Source

84 custom nodes on Windows (NVIDIA RTX 4090, Windows portable install).
Migration analyzer script already run, report generated.

### Personal nodes (manual copy only — just these two)

- `comfyui-cx_sliders`
- `comfyui-llm-bikeshed`

Everything else — ALL other nodes — must be installed through Manager
(snapshot restore or Manager UI). Do not git clone public nodes behind
Manager's back; it won't track them for updates or dependency management.

### Node compatibility on AMD (from actual migration report)

**BROKEN (CUDA-only, no workaround):**
- ComfyUI-nunchaku (nunchaku/SVDQuant)
- ComfyUI-GIMM-VFI (cupy-cuda12x)

**NEEDS PACKAGE SWAP:**
- comfyui-rmbg: onnxruntime-gpu → onnxruntime-rocm

**NEEDS INVESTIGATION:**
- ComfyUI-JoyCaption (bitsandbytes — experimental ROCm support)
- Boyonodes (bitsandbytes — same)

**FALSE POSITIVES (11 nodes):** List torch/torchvision/triton in requirements
but these are just minimum version declarations, not CUDA-specific.

**DEPENDENCY CONFLICTS TO WATCH:**
- `ollama`: comfyui-ollama hard-pins `==0.6.0`, describer wants `>=0.4.8`
- `numpy`: comfyui-sam2 wants `<2`, RES4LYF wants `>=1.26.4`
- `diffusers`: Omini-Kontext installs from git HEAD, others pin `>=0.33.0`

**Everything else (78 of 84):** Expected to work without modification.

### Migration sequence

1. **On Windows before migrating:**
   - Save Manager snapshot (Manager menu → Save Snapshot)
   - Run migration analyzer script (for AMD dep awareness)
   - Capture git diffs for any modified nodes: `git diff > NodeName.patch`
   - Copy to USB: snapshot JSON, report, personal nodes, patches, workflows

2. **On Linux after ComfyUI + venv + Manager are set up:**
   ```bash
   HALO=~/ai-stack/comfyui-halo  # or wherever you installed
   export COMFYUI_PATH=$HALO/ComfyUI

   # Restore from snapshot
   $HALO/python_embeded/bin/python -s \
     $HALO/ComfyUI/custom_nodes/ComfyUI-Manager/cm-cli.py \
     restore-snapshot /path/to/snapshot.json --pip-non-url

   # Catch-all for missing deps
   $HALO/python_embeded/bin/python -s \
     $HALO/ComfyUI/custom_nodes/ComfyUI-Manager/cm-cli.py \
     restore-dependencies

   # Copy personal nodes
   cp -r /media/usb/comfyui-cx_sliders $HALO/ComfyUI/custom_nodes/
   cp -r /media/usb/comfyui-llm-bikeshed $HALO/ComfyUI/custom_nodes/

   # Apply patches to modified nodes
   cd $HALO/ComfyUI/custom_nodes/SomeNode && git apply /path/to/SomeNode.patch

   # Copy workflows and user settings
   cp -r /media/usb/user/* $HALO/ComfyUI/user/
   ```

3. **AMD-specific fixes:**
   - Skip nunchaku and GIMM-VFI
   - `pip uninstall onnxruntime-gpu && pip install onnxruntime-rocm` for rmbg
   - Test bitsandbytes after everything else works

4. **First launch** — expect slow MIOpen kernel compilation (3-5x normal)
5. **Take tar snapshot** after confirmed working state

### Custom node modifications

Manager has no concept of local modifications. Tracking patches to custom
nodes is a manual responsibility. Capture via `git diff` before migration,
apply via `git apply` after.

---

## Version Locking & Rollback — Decided

### Why pip freeze doesn't work

ComfyUI-Manager installs dependencies individually in a specific order.
Later nodes overwrite earlier nodes' pinned versions. `pip freeze` captures
the final state but not the installation sequence. Reinstalling from a frozen
requirements file (batch install) often fails.

Source: https://github.com/comfyanonymous/ComfyUI/discussions/1959
(ltdrdata explaining why Manager moved away from batch pip install)

### Approach: tar snapshots

Archive `python_embeded/` and `ComfyUI/custom_nodes/` as binary blobs after
a confirmed working state. Large (5-15GB) but guarantees exact restoration.

After a reinstall: re-clone ComfyUI, extract tar over `python_embeded/` and
`ComfyUI/custom_nodes/`, done.

### Future improvement

Loopback btrfs filesystem mounted at the install root would provide instant
copy-on-write snapshots on ext4 without repartitioning. Small performance
penalty from loop device, negligible vs. GPU bottleneck. Not implemented yet.

---

## Performance Notes

### Realistic expectations vs. RTX 4090

| Workflow | Strix Halo (128GB) | RTX 4090 (24GB) |
|----------|-------------------|-----------------|
| SDXL 1024×1024, 20 steps | ~25-45s | ~4-8s |
| Flux.1-dev FP16, 20 steps | 2-4 min | ~20-30s |
| WAN 2.2 14B I2V, short clip | 8-15 min | OOM or heavy offload |

Strix Halo's advantage is memory capacity, not speed. Run models at full
precision that don't fit on 24GB.

### MIOpen first-run penalty

First run of any new workflow is 3-5x slower because MIOpen compiles GPU
kernels on first use. Cached to `~/.config/miopen/`. Don't panic on cold starts.

### hipBLASLt

Critical for BF16 performance. Without it, TFLOPS collapse from ~37 to ~5.
AMD's gfx1151-specific wheels should include it. Verify with GEMM benchmark.

### 64GB single-allocation ceiling

ROCm on gfx1151 has slow memory mapping above 64GB. `--disable-mmap` mitigates.

### Audio tensor bug

ComfyUI doesn't move audio tensors to CPU before saving. Works by accident on
NVIDIA, crashes on AMD. Affects video+audio workflows (LTX-2, Hunyuan).
See bkpaine guide for one-line fix:
https://github.com/bkpaine1/AMD-Strix-Halo-AI-Guide

### Compiler regression

LLVM regression (https://github.com/llvm/llvm-project/issues/147700) affecting
loop unrolling on gfx1151. kyuz0 applies workaround
(`-mllvm --amdgpu-unroll-threshold-local=600`).
See: https://github.com/ggml-org/llama.cpp/issues/19984

### GPU power management

APU can throttle without intervention. Install CoreCtrl (`sudo apt install corectrl`)
for manual GPU performance mode control.

---

## Known Issues

### Official PyTorch wheels silently fall back to CPU

Standard wheels from `download.pytorch.org/whl/` install fine, detect the GPU,
but fail on actual compute — "HIP error: invalid device function." Always use
the gfx1151-specific index.

### ComfyUI breaks custom nodes frequently

Weekly release cycle means nodes >3 months old may have issues. Not AMD-specific.
This is why version locking matters.

### flash-attention on AMD — two separate mechanisms

**`TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1`** — Enables experimental AOTriton
kernels for PyTorch's Scaled Dot Product Attention (SDPA). This operates at the
PyTorch level and does NOT require the flash-attn package. Set by default in our
launch script based on strong community evidence (see env vars section).

**`FLASH_ATTENTION_TRITON_AMD_ENABLE=1`** — Separate variable that enables the
flash-attn *package* to use AMD's Triton backend. Requires flash-attn installed
from `main_perf` branch. Testing for ComfyUI specifically showed mixed results —
one user in [Comfy-Org/ComfyUI discussion 12761](https://github.com/Comfy-Org/ComfyUI/discussions/12761)
reported no rendering time improvement. This remains deferred — test later.

### HSA_OVERRIDE_GFX_VERSION — resolved

NOT needed with native gfx1151 wheels. Confirmed in
https://github.com/ROCm/ROCm/issues/6034 (March 2026). Only needed for
non-native builds. Setting it unnecessarily can cause silent correctness issues.

### Memory management creep

https://github.com/ROCm/TheRock/issues/2987 reports "steady creep in s/it"
during long sessions (iterations get slower over time). Known memory management
bug, not a flag issue. Monitor for this.

---

## Sources & References

All verified as of 2026-04-25.

### Primary

- **AMD gfx1151 PyTorch index:** https://repo.amd.com/rocm/whl/gfx1151/
- **ComfyUI official repo:** https://github.com/comfy-org/ComfyUI
- **ComfyUI portable build workflow:** https://github.com/Comfy-Org/ComfyUI/blob/master/.github/workflows/stable-release.yml — how `python_embeded/` is created
- **ComfyUI-Manager:** https://github.com/Comfy-Org/ComfyUI-Manager
- **ComfyUI-Manager issue 1828:** https://github.com/Comfy-Org/ComfyUI-Manager/issues/1828 — uv venv without pip crashes Manager startup
- **cm-cli docs:** https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/docs/en/cm-cli.md
- **ComfyUI cli_args.py:** https://github.com/comfyanonymous/ComfyUI/blob/master/comfy/cli_args.py
- **uv environments docs:** https://docs.astral.sh/uv/pip/environments/ — venv compatibility details
- **llm-tracker.info Strix Halo:** https://llm-tracker.info/_TOORG/Strix-Halo
- **AMD ROCm Strix Halo optimization:** https://rocm.docs.amd.com/en/latest/how-to/system-optimization/strixhalo.html
- **AMD ROCm blog — ComfyUI on Radeon 9000 (March 2026):** https://rocm.blogs.amd.com/artificial-intelligence/comfyui-radeon-9000/README.html
- **AMD ROCm docs — ComfyUI on Ryzen APUs:** https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/advanced/advancedryz/linux/comfyui/installcomfyui.html

### Docker/container approaches (for env var and volume mount reference)

- **corundex/comfyui-rocm:** https://github.com/corundex/ComfyUI-ROCm — proper volume separation for models, output, input, custom_nodes, user
- **hec-ovi/comfyui-strix-docker:** https://github.com/hec-ovi/comfyui-strix-docker
- **IgnatBeresnev/comfyui-gfx1151:** https://github.com/IgnatBeresnev/comfyui-gfx1151 — tested and removed PYTORCH_TUNABLEOP_ENABLED

### Issue trackers and discussions

- **ROCm/ROCm issue 6034 (bkpaine, March 2026):** https://github.com/ROCm/ROCm/issues/6034 — 93 ML experiments, 5 critical bf16 bugs, confirms HSA_OVERRIDE no longer needed, 19x AOTriton SDPA speedup, warns `backend:malloc` crashes PyTorch
- **ROCm/ROCm issue 5404:** https://github.com/ROCm/ROCm/issues/5404 — AOTriton not available for gfx1151 in official Docker, documents TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL
- **ROCm/TheRock discussion 655:** https://github.com/ROCm/TheRock/discussions/655 — self-contained gfx1151 wheels, launch scripts with env vars, `backend:native` in PYTORCH_HIP_ALLOC_CONF
- **ROCm/TheRock issue 2945:** https://github.com/ROCm/TheRock/issues/2945 — bitsandbytes + precision issues, bf16 audio tensor crash
- **ROCm/TheRock issue 2987:** https://github.com/ROCm/TheRock/issues/2987 — memory management creep, explicitly unsets TUNABLEOP
- **ROCm/TheRock issue 3128:** https://github.com/ROCm/TheRock/issues/3128 — gfx1151 SD3 inference benchmark using TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL
- **pytorch/pytorch issue 171687:** https://github.com/pytorch/pytorch/issues/171687 — LLM decode dominated by hipMemcpyWithStream
- **ROCm/ROCm issue 4748:** https://github.com/ROCm/ROCm/issues/4748 — gfx1151 rocBLAS/hipBLAS performance regression vs gfx1100
- **Comfy-Org/ComfyUI discussion 12761:** https://github.com/Comfy-Org/ComfyUI/discussions/12761 — flash attention "don't bother" for ComfyUI
- **ComfyUI discussions 1959:** https://github.com/comfyanonymous/ComfyUI/discussions/1959 — ltdrdata on why batch pip install fails
- **LLVM issue 147700:** https://github.com/llvm/llvm-project/issues/147700 — compiler regression affecting gfx1151 loop unrolling
- **llama.cpp issue 19984 (kyuz0):** https://github.com/ggml-org/llama.cpp/issues/19984 — workaround for LLVM regression

### Community guides

- **kyuz0 ComfyUI toolboxes:** https://github.com/kyuz0/amd-strix-halo-comfyui-toolboxes — rejected for our use (everything in /opt, wiped on refresh), but useful for flag and env var reference
- **kyuz0 vLLM toolboxes (software stack):** https://deepwiki.com/kyuz0/amd-strix-halo-vllm-toolboxes/5.2-software-stack — documents TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL as required for gfx1151
- **ROCm PyTorch compatibility (latest):** https://rocm.docs.amd.com/en/latest/compatibility/ml-compatibility/pytorch-compatibility.html — confirms experimental AOTriton support for gfx1151
- **bkpaine AMD Strix Halo AI Guide:** https://github.com/bkpaine1/AMD-Strix-Halo-AI-Guide — daily-driver reference, contains audio tensor bug fix
- **cdbb_writes (Medium, Dec 2025):** https://medium.com/@cdbb_writes/from-bare-metal-to-ai-powerhouse-setting-up-amds-strix-halo-a58a1f3bc675
- **tinycomputers.io:** https://tinycomputers.io/posts/upgrading-rocm-7.0-to-7.2-on-amd-strix-halo-gfx1151.html
- **marcoinacio blog (2026-04-18):** https://blog.marcoinacio.com/posts/my-first-impressions-rocm-strix-halo/ — uv + pyproject.toml setup
- **Framework Community (2026-01):** https://community.frame.work/t/linux-rocm-january-2026-stable-configurations-update/79876
- **ComfyUI Wiki Linux install:** https://comfyui-wiki.com/en/install/install-comfyui/install-comfyui-on-linux
- **ComfyUI portable docs:** https://docs.comfy.org/installation/comfyui_portable_windows

### Companion files

- **comfyui_migration_analyzer.py** — script to run on Windows before migration. Scans custom_nodes for install order, NVIDIA deps, dependency conflicts, Manager DB lookup.
- **comfyui_migration_report.txt** — output from running the analyzer on the actual Windows install (84 nodes).

---

## What's NOT Settled

These need to be finalized before or during the install:

1. **pip_auto_fix.list for package name swaps** — educated guess that it only
   handles version pinning, not name swaps (e.g., onnxruntime-gpu →
   onnxruntime-rocm). Testing needed.
2. **Update scripts** — the `update/` directory contents haven't been written yet.
3. **Snapshot script** �� exists in the old guide but needs updating for the
   new layout (tar `python_embeded/` and `ComfyUI/custom_nodes/`).
4. **Shared model storage** — models currently live inside `ComfyUI/models/`.
   If other tools need access to the same models, a shared location with
   symlinks could be added later. Not needed for initial install.

### Settled since last revision (2026-04-26)

- **Directory layout:** Finalized. Portable-mirror structure at
  `~/ai-stack/comfyui-halo/`. No `data/` directory, no symlinks.
- **Symlinked custom_nodes:** Dropped. In-tree layout avoids untested
  symlink resolution issues with Manager and cm-cli.
- **COMFYUI_PATH:** No longer an issue — without symlinks, the default
  relative resolution (`../../` from Manager) lands in `ComfyUI/` correctly.
- **uv venv compatibility:** Confirmed safe with `--seed`. Manager requires
  pip; `--seed` provides it. Venv structure is standard PEP 405.
- **`--extra-index-url`:** Required for all AMD index pip commands.
  AMD's index doesn't host transitive deps.

### Settled in rev 2 (2026-04-27)

- **`backend:native` in `PYTORCH_HIP_ALLOC_CONF`:** Restored. Was dropped
  without justification when consolidating community configs. Required to
  select PyTorch's native allocator — some ROCm shell profiles set
  `backend:malloc` which crashes PyTorch
  ([ROCm/ROCm issue 6034](https://github.com/ROCm/ROCm/issues/6034)).
- **`TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1`:** Added to default env vars.
  Enables experimental AOTriton SDPA kernels — 19x speedup documented in
  ROCm issue 6034, used in SD3 inference testing (TheRock issue 3128),
  kyuz0's vLLM toolboxes, and confirmed as experimental support in ROCm
  PyTorch docs. This is a DIFFERENT variable from `FLASH_ATTENTION_TRITON_AMD_ENABLE`.
- **All inline source references:** Fixed to use full URLs or full
  `org/repo issue N` format with links. No more bare shorthand.
