# ComfyUI on AMD gfx1151 — Complete Setup Brief

**Purpose:** Standalone reference capturing all research and decisions from
prior conversations. A new chat should be able to pick this up and continue
without re-researching anything.
**Date:** 2026-04-26
**Status:** Pre-install. Nothing has been set up yet. Next step is finalizing
the directory layout and beginning the actual install.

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
wheels available. Use `uv` to create a Python 3.13 venv without touching system
Python.

### PyTorch source: AMD's gfx1151-specific index

**Index URL:** `https://repo.amd.com/rocm/whl/gfx1151/`
**Browse available wheels:** `https://repo.amd.com/rocm/whl/gfx1151/torch/`

As of 2026-04-25, the newest Linux wheel is:
`torch-2.10.0+rocm7.12.0-cp313-cp313-linux_x86_64.whl`

**This will change.** Always check the index for the latest before installing.
Do NOT pin a specific version in docs — let pip resolve the latest from the index.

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
| `PYTORCH_HIP_ALLOC_CONF` | `expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512` | Memory allocator tuning for unified memory. 0.8 threshold is conservative; 0.9 also works. |
| `MIOPEN_USER_DB_PATH` | `~/.config/miopen/` | Cache for compiled GPU kernels. First-run is 3-5x slower without warm cache. |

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
| `--disable-mmap` | Critical. Memory mapping above 64GB is very slow on gfx1151 due to ROCm issue. |
| `--use-pytorch-cross-attention` | xformers does not exist for AMD. Uses PyTorch's native attention. |
| `--fp32-vae` | bf16 has documented bugs on gfx1151 (https://github.com/ROCm/ROCm/issues/6034). With 128GB unified memory, fp32's extra cost is irrelevant. |
| `--highvram` | Keeps models in GPU memory. On unified memory there's nowhere useful to offload to. Multiple 128GB configs use this. |
| `--disable-smart-memory` | Prevents ComfyUI from offloading models — counterproductive on unified memory. Used by both TheRock discussion 655 and issue 2987. |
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

## Directory Architecture — Proposed, Not Finalized

### Core principle

Separate disposable (nuke and rebuild) from persistent (survives a reinstall).
ComfyUI's default practice of housing everything under one root means a
reinstall destroys custom nodes, models, workflows, outputs, and settings.
This is bad practice, especially given that "reinstall" is the community's
primary fix for breakage.

**Disposable:** ComfyUI core (git clone), Python venv
**Persistent:** Custom nodes, models, output, input, workflows/user settings

Confirmed by corundex/comfyui-rocm Docker image which mounts exactly these
five as separate volumes: https://github.com/corundex/ComfyUI-ROCm

### Proposed layout (mirrors Windows portable structure)

```
~/comfyui/                          # Root (≡ ComfyUI_windows_portable/)
├── ComfyUI/                        # DISPOSABLE — git clone
│   ├── custom_nodes -> ../data/custom_nodes/   # symlink
│   ├── models -> ../data/models/               # symlink
│   ├── output -> ../data/output/               # symlink
│   ├── input -> ../data/input/                 # symlink
│   ├── user -> ../data/user/                   # symlink
│   ├── main.py
│   └── ...
├── python/                         # DISPOSABLE — uv venv (≡ python_embeded/)
│   ├── bin/python
│   └── lib/python3.13/site-packages/
├── data/                           # PERSISTENT — all user data
│   ├── custom_nodes/
│   ├── models/
│   │   ├── checkpoints/
│   │   ├── loras/
│   │   ├── vae/
│   │   └── ...
│   ├── output/
│   ├── input/
│   └── user/                       # Workflows, settings, Manager config
├── snapshots/                      # Tar-based rollback snapshots
├── run_amd_gpu.sh                  # Launch (≡ run_nvidia_gpu.bat)
├── run_cpu.sh                      # CPU fallback
└── update/                         # Update scripts
    ├── update_comfyui.sh
    └── update_comfyui_and_python_dependencies.sh
```

Launch script (`run_amd_gpu.sh`) — equivalent of the Windows .bat:

```bash
#!/bin/bash
cd "$(dirname "$0")"
HSA_ENABLE_SDMA=0 \
HIP_VISIBLE_DEVICES=0 \
PYTORCH_HIP_ALLOC_CONF="expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512" \
MIOPEN_USER_DB_PATH="$HOME/.config/miopen/" \
./python/bin/python -s ComfyUI/main.py \
  --disable-mmap --use-pytorch-cross-attention --fp32-vae \
  --highvram --disable-smart-memory --listen 0.0.0.0
```

### Open questions on layout

- Whether models should live at CC's `{infra_root}/models/` for shared access
  across tools, vs. `data/models/` local to ComfyUI. Affects symlink target.
- `extra_model_paths.yaml` has been rejected — it's a relic that doesn't
  adequately cover model subdirectories.

---

## ComfyUI-Manager & cm-cli — Confirmed Requirements

### Manager path

Manager must live at exactly `ComfyUI/custom_nodes/comfyui-manager`.
With the symlinked layout, the actual directory is at
`data/custom_nodes/comfyui-manager`.
Source: https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/README.md

### cm-cli venv requirement

"It must be run in the same Python environment as the one running ComfyUI.
If using a venv, you must run it with the venv activated."
Source: https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/docs/en/cm-cli.md

All cm-cli commands must use the venv Python:

```bash
~/comfyui/python/bin/python -s \
  ~/comfyui/ComfyUI/custom_nodes/comfyui-manager/cm-cli.py <command>
```

Never bare `python`, never system Python 3.14.

### COMFYUI_PATH

If unset, cm-cli resolves it relative to Manager's location:
`custom_nodes/comfyui-manager/../../`. With symlinks this could resolve to
`data/` instead of `ComfyUI/`. Set it explicitly:

```bash
export COMFYUI_PATH=~/comfyui/ComfyUI
```

### restore-dependencies supports the "kept nodes, nuked venv" scenario

"This command can be used if custom nodes are installed under the
ComfyUI/custom_nodes path but their dependencies are not installed.
It can also be utilized if ComfyUI is reinstalled and only the custom_nodes
path has been backed up and restored."

This is exactly the recovery scenario for the disposable/persistent layout.

### restore-snapshot --restore-to flag

`--restore-to`: "The path where the restored custom nodes will be installed.
When this option is applied, only the custom nodes installed in the target
path are recognized as installed."

Useful if the symlink approach causes issues — can point directly at
`data/custom_nodes/`.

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
   export COMFYUI_PATH=~/comfyui/ComfyUI

   # Restore from snapshot
   ~/comfyui/python/bin/python -s \
     ComfyUI/custom_nodes/comfyui-manager/cm-cli.py \
     restore-snapshot /path/to/snapshot.json --pip-non-url

   # Catch-all for missing deps
   ~/comfyui/python/bin/python -s \
     ComfyUI/custom_nodes/comfyui-manager/cm-cli.py \
     restore-dependencies

   # Copy personal nodes
   cp -r /media/usb/comfyui-cx_sliders data/custom_nodes/
   cp -r /media/usb/comfyui-llm-bikeshed data/custom_nodes/

   # Apply patches to modified nodes
   cd data/custom_nodes/SomeNode && git apply /path/to/SomeNode.patch

   # Copy workflows and user settings
   cp -r /media/usb/user/* data/user/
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

Archive the venv and custom_nodes as binary blobs after a confirmed working
state. Large (5-15GB) but guarantees exact restoration.

After a reinstall: re-clone ComfyUI, extract tar over venv and custom_nodes,
symlinks reconnect, done.

### Future improvement

Loopback btrfs filesystem mounted at `~/comfyui/` would provide instant
copy-on-write snapshots on ext4 without repartitioning. Small performance
penalty from loop device, negligible vs. GPU bottleneck. Not implemented yet.

---

## Symlinked custom_nodes — Educated Guess

No one has explicitly documented "I symlinked custom_nodes and Manager works
fine." However:

- Symlinks are transparent at the Linux filesystem level
- Docker volume mounts (functionally equivalent) work fine in corundex setup
- cm-cli's `--restore-to` flag exists for non-standard paths
- `COMFYUI_PATH` can be set explicitly to avoid resolution issues

**Recommendation:** Test with a single node before migrating 80+. Install one
via Manager UI, verify it appears in the right place, verify Manager tracks it.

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

### flash-attention on AMD

Available via Triton backend with `FLASH_ATTENTION_TRITON_AMD_ENABLE=1`.
Requires flash-attn from `main_perf` branch. Testing for ComfyUI specifically
showed mixed results — 19x speedup documented in ROCm issue 6034 was for ML
training workloads, not ComfyUI inference. One user in ComfyUI discussion 12761
reported no rendering time improvement.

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
- **ComfyUI-Manager:** https://github.com/Comfy-Org/ComfyUI-Manager
- **cm-cli docs:** https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/docs/en/cm-cli.md
- **ComfyUI cli_args.py:** https://github.com/comfyanonymous/ComfyUI/blob/master/comfy/cli_args.py
- **llm-tracker.info Strix Halo:** https://llm-tracker.info/_TOORG/Strix-Halo
- **AMD ROCm Strix Halo optimization:** https://rocm.docs.amd.com/en/latest/how-to/system-optimization/strixhalo.html
- **AMD ROCm blog — ComfyUI on Radeon 9000 (March 2026):** https://rocm.blogs.amd.com/artificial-intelligence/comfyui-radeon-9000/README.html
- **AMD ROCm docs — ComfyUI on Ryzen APUs:** https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/advanced/advancedryz/linux/comfyui/installcomfyui.html

### Docker/container approaches (for env var and volume mount reference)

- **corundex/comfyui-rocm:** https://github.com/corundex/ComfyUI-ROCm — proper volume separation for models, output, input, custom_nodes, user
- **hec-ovi/comfyui-strix-docker:** https://github.com/hec-ovi/comfyui-strix-docker
- **IgnatBeresnev/comfyui-gfx1151:** https://github.com/IgnatBeresnev/comfyui-gfx1151 — tested and removed PYTORCH_TUNABLEOP_ENABLED

### Issue trackers and discussions

- **ROCm/ROCm issue 6034 (bkpaine, March 2026):** https://github.com/ROCm/ROCm/issues/6034 — 93 ML experiments, 5 critical bf16 bugs, confirms HSA_OVERRIDE no longer needed, 19x AOTriton speedup
- **ROCm/TheRock discussion 655:** https://github.com/ROCm/TheRock/discussions/655 — self-contained gfx1151 wheels, launch scripts with env vars
- **ROCm/TheRock issue 2945:** https://github.com/ROCm/TheRock/issues/2945 — bitsandbytes + precision issues, bf16 audio tensor crash
- **ROCm/TheRock issue 2987:** https://github.com/ROCm/TheRock/issues/2987 — memory management creep, explicitly unsets TUNABLEOP
- **pytorch/pytorch issue 171687:** https://github.com/pytorch/pytorch/issues/171687 — LLM decode dominated by hipMemcpyWithStream
- **ROCm/ROCm issue 4748:** https://github.com/ROCm/ROCm/issues/4748 — gfx1151 rocBLAS/hipBLAS performance regression vs gfx1100
- **Comfy-Org/ComfyUI discussion 12761:** https://github.com/Comfy-Org/ComfyUI/discussions/12761 — flash attention "don't bother" for ComfyUI
- **ComfyUI discussions 1959:** https://github.com/comfyanonymous/ComfyUI/discussions/1959 — ltdrdata on why batch pip install fails
- **LLVM issue 147700:** https://github.com/llvm/llvm-project/issues/147700 — compiler regression affecting gfx1151 loop unrolling
- **llama.cpp issue 19984 (kyuz0):** https://github.com/ggml-org/llama.cpp/issues/19984 — workaround for LLVM regression

### Community guides

- **kyuz0 ComfyUI toolboxes:** https://github.com/kyuz0/amd-strix-halo-comfyui-toolboxes — rejected for our use (everything in /opt, wiped on refresh), but useful for flag and env var reference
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

1. **Final directory layout** — the proposed `data/` structure is logical but
   not finalized. Where models actually live (local vs. CC's {infra_root}/models/)
   is undecided.
2. **Symlinked custom_nodes** — educated guess that it works. Needs testing
   with a single node before committing.
3. **COMFYUI_PATH resolution through symlinks** — needs verification.
4. **pip_auto_fix.list for package name swaps** — educated guess that it only
   handles version pinning, not name swaps. Testing needed.
5. **Update scripts** — the `update/` directory contents haven't been written yet.
6. **Snapshot script** — exists in the old guide but needs updating for the
   new layout (tar `python/` and `data/custom_nodes/`).
