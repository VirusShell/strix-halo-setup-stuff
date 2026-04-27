---
title: ComfyUI gfx1151 Environment Variables & Launch Flags
domain: rocm-comfyui
created: 2026-04-25
last-verified: 2026-04-25
verified-against: "ComfyUI master (2026-04-25), PyTorch 2.10.0+rocm7.12.0, gfx1151 wheels from repo.amd.com"
sources:
  - type: source-code
    target: "ComfyUI/comfy/model_management.py — gfx1151 auto-detection of PyTorch SDP attention"
  - type: source-code
    target: "ComfyUI/comfy/cli_args.py — flag definitions and help text"
  - type: source-code
    target: "ComfyUI PR #12973 — added gfx1150/gfx1151 to auto-detection list"
  - type: community-project
    target: "github.com/kyuz0/amd-strix-halo-comfyui-toolboxes — launch flags, --disable-mmap rationale"
  - type: community-project
    target: "github.com/bkpaine1/AMD-Strix-Halo-AI-Guide — launch script, env var values, explicit HSA_OVERRIDE unset"
  - type: community-project
    target: "github.com/hec-ovi/comfyui-strix-docker — HSA_OVERRIDE in Docker context"
  - type: community-project
    target: "github.com/IgnatBeresnev/comfyui-gfx1151 — flash attention via Triton, TunableOp crashes"
  - type: issue-tracker
    target: "ROCm/TheRock#2945 — essential env vars list for gfx1151"
  - type: issue-tracker
    target: "ROCm/ROCm#5807 — FP32 = 3.1 TFLOPS vs FP16 = 35 TFLOPS on gfx1151"
  - type: issue-tracker
    target: "ROCm/ROCR-Runtime#180 — SDMA ring timeout on APUs"
confidence: [source-code, empirical, community-consensus]
volatility: moderate
applicability: >
  Applies to any native ComfyUI installation on AMD Strix Halo (gfx1151) with
  PyTorch wheels from the AMD gfx1151 index. Several claims from earlier guides
  are now outdated (attention flag auto-detected, HSA_OVERRIDE not needed with
  native wheels). Using the wrong flags wastes a 10x performance factor on VAE
  decode or causes multi-minute model loading hangs.
keywords:
  - "ident:HSA_ENABLE_SDMA"
  - "ident:HIP_VISIBLE_DEVICES"
  - "ident:PYTORCH_HIP_ALLOC_CONF"
  - "ident:HSA_OVERRIDE_GFX_VERSION"
  - "ident:MIOPEN_USER_DB_PATH"
  - "ident:--disable-mmap"
  - "ident:--bf16-vae"
  - "ident:--gpu-only"
  - "topic:environment variables"
  - "topic:launch flags"
  - "topic:gfx1151"
  - "topic:ROCm"
  - "domain:comfyui"
lifecycle: active
revalidation-triggers:
  - "ROCm 7.13+ release (may fix SDMA bug)"
  - "ComfyUI major version release (attention detection may change)"
  - "New gfx1151 PyTorch wheel series"
---

# ComfyUI gfx1151 Environment Variables & Launch Flags

Cross-referenced against 7+ independent sources (source code, community projects,
issue trackers). Each claim from `docs/gfx1151/comfyui-reqs.txt` (user-authored) is
evaluated with verdict, evidence, and recommended action.

---

## Environment Variables

### 1. `HSA_ENABLE_SDMA=0` — Fix VAE artifacts and GPU hangs

**Verdict: KEEP. Still needed.**

SDMA (Scalable DMA) is a hardware DMA engine on AMD GPUs for async memory copies.
On APUs with unified memory, it can cause data corruption (checkerboard artifacts)
or GPU hangs during large buffer ops — particularly VAE decode. Setting to `0`
forces copies through the shader engine: slower but correct.

**Evidence:** 3 independent sources confirm (TheRock #2945, bkpaine1, existing
guide). 0 sources say to remove. Upstream bug class (ROCR-Runtime #180) has no
confirmed fix for gfx1151 runtime path.

### 2. `HIP_VISIBLE_DEVICES=0` — Target the iGPU

**Verdict: KEEP as defensive measure.**

AMD equivalent of `CUDA_VISIBLE_DEVICES`. On a single-iGPU APU system, technically
redundant — but prevents confusion if ROCm enumerates phantom/display devices.
Zero cost, explicit intent.

### 3. `PYTORCH_HIP_ALLOC_CONF="expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512"`

**Verdict: CORRECT structure. Values are reasonable, not the only valid set.**

| Parameter | Purpose | Value | Assessment |
|-----------|---------|-------|------------|
| `expandable_segments:True` | Dynamic segment growth for unified memory | `True` | All sources agree |
| `garbage_collection_threshold:0.8` | When to reclaim unused memory | `0.8` | bkpaine1 uses 0.7. Range 0.7-0.9 fine. |
| `max_split_size_mb:512` | Max single block split size | `512` | bkpaine1 uses 256. Range 256-512 fine. |

**Note:** The correct variable name for HIP/ROCm is `PYTORCH_HIP_ALLOC_CONF`
(takes precedence). `PYTORCH_ALLOC_CONF` also works as fallback. Consider adding
`backend:native` (bkpaine1 sets it; selects native allocator explicitly).

### 4. `HSA_OVERRIDE_GFX_VERSION=11.5.1` — NOT needed with native wheels

**Verdict: DO NOT SET with native gfx1151 wheels. SET only for generic/Docker.**

This was the "conflicting information" item in comfyui-reqs.txt. The conflict is
now resolved — it depends on which wheels you use:

| Wheel source | Set HSA_OVERRIDE? | Why |
|---|---|---|
| `repo.amd.com/rocm/whl/gfx1151/` (native) | **No** — explicitly `unset` | Wheels have gfx1151 kernels; override is redundant or harmful |
| `download.pytorch.org/whl/rocm7.2` (generic) | **Yes** (`11.5.1`) | Generic wheels need arch hint |
| `rocm/pytorch` Docker image | **Yes** (`11.5.1`) | Base image is generic |

bkpaine1 explicitly runs `unset HSA_OVERRIDE_GFX_VERSION` in their native-wheel
launch script. hec-ovi sets it in Docker context. Both are correct for their context.

### 5. `MIOPEN_USER_DB_PATH=~/.config/miopen/` — Optional

**Verdict: OPTIONAL. Current value is literally the default (no-op).**

MIOpen auto-tunes GPU kernels on first use and caches results at `~/.config/miopen/`
by default. Setting this to the default path does nothing. Keep as documentation of
where the cache lives (users need to know about first-run compilation penalty), but
mark as informational.

### 6. Additional env vars worth adding

| Variable | Sources | Purpose |
|---|---|---|
| `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1` | kyuz0, bkpaine1 | Enables experimental AOTriton kernels for faster attention |
| `HSA_USE_SVM=0` | TheRock #2945, bkpaine1 | Two independent sources now (was "single source" before) |
| `PYTHONMALLOC=malloc` | bkpaine1 | Reduces memory fragmentation in long-running processes |

---

## Launch Flags

### 6. `--disable-mmap` — Critical for gfx1151

**Verdict: YES, critical. Single most important runtime flag.**

Disables memory-mapped file I/O for safetensors loading. On unified memory APUs
with large RAM, ROCm's memory mapping becomes extremely slow above ~64GB total
mapped space, causing multi-minute hangs during model loading that should take
seconds.

**Correction needed:** The existing guide links to ComfyUI issue #13220, which is
about a Windows `aimdo.dll` crash — a completely different bug. The actual issue is
ROCm mmap performance on unified memory APUs, documented by kyuz0 as "the single
most important runtime flag."

### 7. `--use-pytorch-cross-attention` — NO LONGER NEEDED

**Verdict: OUTDATED. Auto-detected for gfx1151 in current ComfyUI.**

From `comfy/model_management.py`:
```python
if any((a in arch) for a in ["gfx90a", "gfx942", "gfx950",
       "gfx1100", "gfx1101", "gfx1150", "gfx1151"]):
    ENABLE_PYTORCH_ATTENTION = True
```

ComfyUI auto-enables PyTorch SDP attention for gfx1151 when PyTorch >= 2.7 and
AOTriton is available (both true with native gfx1151 wheels). PR #12973 made this
automatic. Setting the flag is redundant — harmless, but implies it's needed when
it isn't.

### 8. `--bf16-vae` — Strongly recommended

**Verdict: USE `--bf16-vae`. Avoid `--fp32-vae`.**

ROCm issue #5807 documents: FP32 = ~3.1 TFLOPS, FP16/BF16 = ~35 TFLOPS on
gfx1151. That's a **10x performance penalty** for FP32. BF16 has the same dynamic
range as FP32 (8-bit exponent) with lower precision (8-bit mantissa), but the final
output is 8-bit RGB anyway — quality difference is imperceptible.

### 9. `--gpu-only --disable-smart-memory` replaces `--highvram`

**Verdict: `--gpu-only` subsumes `--highvram`. Use the kyuz0/bkpaine1 pattern.**

From ComfyUI source, both `--highvram` and `--gpu-only` set `HIGH_VRAM`. But
`--gpu-only` additionally forces all computation to GPU device. On unified memory,
`--gpu-only` is the more complete flag.

| Strategy | Flags | Best for |
|---|---|---|
| Aggressive cleanup | `--gpu-only --disable-smart-memory --cache-none` | Multi-model workflows (typical ComfyUI) |
| Keep loaded | `--gpu-only` alone | Single-model repeated inference |

The `--cache-none` flag prevents ComfyUI from accumulating 80+ GB of cached models
and starving the system. Recommended for multi-model use (kyuz0/bkpaine1 pattern).

---

## Recommended env-vars.sh

```bash
# --- GPU / ROCm ---
export HSA_ENABLE_SDMA=0
export HIP_VISIBLE_DEVICES=0
export HSA_USE_SVM=0
unset HSA_OVERRIDE_GFX_VERSION

# --- PyTorch memory allocator ---
export PYTORCH_HIP_ALLOC_CONF="backend:native,expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512"

# --- AOTriton ---
export TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1

# --- MIOpen cache (informational — this is the default) ---
# export MIOPEN_USER_DB_PATH=~/.config/miopen/
```

## Recommended launch flags

```bash
python main.py \
  --disable-mmap \
  --bf16-vae \
  --gpu-only \
  --disable-smart-memory \
  --listen 0.0.0.0
```

`--use-pytorch-cross-attention` is auto-detected, omit it.
`--cache-none` optional — add if you switch models frequently.
