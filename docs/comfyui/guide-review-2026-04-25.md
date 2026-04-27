# ComfyUI gfx1151 Setup Guide — Review Findings

**Reviewed:** 2026-04-25
**Guide:** `docs/comfyui/setup-guide.md` (last updated 2026-04-23)
**Cross-referenced against:** `research/comfyui-gfx1151-env-vars-and-flags.md`, `research/comfyui-model-directory-architecture.md`, `docs/comfyui/comfyui-reqs.txt` (user-authored)

---

## Issue 1 — Python version outdated (Section 4, lines 175-176, 239)

**Severity:** Correctness
**Current:** `uv venv ~/comfyui/venvs/comfyui --python 3.12` and "Python 3.12 is the safest choice"
**Should be:** Python 3.13. cp313 wheels confirmed on `repo.amd.com/rocm/whl/gfx1151/` (`torch-2.10.0+rocm7.12.0-cp313-cp313-linux_x86_64.whl`). System Python 3.14 is too new (no wheels), so `uv` must manage Python 3.13.
**Fix:** Change `--python 3.12` to `--python 3.13` in both venv creation commands (lines 175, 190). Update line 239 to note 3.13 is confirmed.

---

## Issue 2 — Missing `--extra-index-url` (Section 4, line 179)

**Severity:** Correctness — install will fail
**Current:**
```bash
pip install --index-url https://repo.amd.com/rocm/whl/gfx1151/ \
  torch torchvision torchaudio
```
**Problem:** `--index-url` *replaces* PyPI entirely. Torch's transitive deps (`filelock`, `networkx`, `sympy`, torchvision's `pillow`, etc.) aren't on the AMD index. The install will fail with "no matching distribution."
**Fix:** Add `--extra-index-url https://pypi.org/simple/` to both install and download commands (lines 179, 183). Same fix needed for nightly commands (lines 194, 198).

---

## Issue 3 — Incorrect torch version string (Section 4, line 206)

**Severity:** Correctness
**Current:** `torch==2.11.0+rocm7.2`
**Problem:** This version doesn't exist on the generic ROCm index. The verified latest on the gfx1151 index is `torch-2.10.0+rocm7.12.0`. The generic index version suffix would be different.
**Fix:** Verify the actual latest version on `download.pytorch.org/whl/rocm7.2` and update. Remove the hard pin if the correct version is uncertain — just use `torch torchvision torchaudio` with the index URL.

---

## Issue 4 — ROCM_PATH may cause library conflicts (Section 6, lines 302-304)

**Severity:** Correctness risk
**Current:**
```bash
export ROCM_PATH=/opt/rocm
export PATH=$ROCM_PATH/bin:$PATH
export LD_LIBRARY_PATH=$ROCM_PATH/lib:$LD_LIBRARY_PATH
```
**Problem:** With pip-bundled ROCm (the gfx1151 wheels bundle ROCm 7.12.0), these variables point to system ROCm 7.2.1 libraries. Prepending system ROCm to `LD_LIBRARY_PATH` can cause version mismatches — the wrong `.so` files get loaded at runtime.
**Fix:** Make conditional. Only set if system ROCm is needed (e.g., for `rocminfo`/`rocm-smi`). For ComfyUI with pip-bundled ROCm, these should be unset or absent. Add a comment explaining when to include them.

---

## Issue 5 — HSA_OVERRIDE still says "CONFLICTING" (Section 6, lines 306-320)

**Severity:** Stale — now resolved
**Current:** Long comment block marked "STATUS: CONFLICTING INFORMATION"
**Resolution:** With native gfx1151 wheels, explicitly `unset HSA_OVERRIDE_GFX_VERSION`. bkpaine1 does this in their launch script. Only set for generic/Docker wheels.
**Fix:** Replace the comment block with:
```bash
# Native gfx1151 wheels have compiled kernels — override is redundant or harmful.
# Only set HSA_OVERRIDE_GFX_VERSION=11.5.1 if using generic ROCm wheels or Docker.
unset HSA_OVERRIDE_GFX_VERSION
```

---

## Issue 6 — HSA_USE_SVM still marked single-source (Section 6, lines 343-346)

**Severity:** Stale
**Current:** Commented out, marked "ONE SOURCE ONLY"
**Resolution:** Now has two independent sources (TheRock #2945 + bkpaine1).
**Fix:** Uncomment. Update comment to note two sources.

---

## Issue 7 — MIOPEN_USER_DB_PATH is a no-op (Section 6, line 359)

**Severity:** Misleading
**Current:** `export MIOPEN_USER_DB_PATH=~/.config/miopen/`
**Problem:** This is literally the default value. Setting it does nothing.
**Fix:** Change to a comment: `# MIOpen cache lives at ~/.config/miopen/ by default. First-run compilation is slow (3-5x).` Keep for documentation value, remove the `export`.

---

## Issue 8 — Missing TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL (Section 6)

**Severity:** Missing optimization
**Current:** Not mentioned anywhere.
**Evidence:** Two independent sources (kyuz0, bkpaine1). Enables experimental AOTriton kernels for faster attention compute.
**Fix:** Add to env-vars.sh:
```bash
export TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1
```

---

## Issue 9 — Missing backend:native in PYTORCH_HIP_ALLOC_CONF (Section 6, line 341)

**Severity:** Minor optimization
**Current:** `"expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512"`
**Fix:** Prepend `backend:native,` — explicitly selects PyTorch's native memory allocator. From bkpaine1.

---

## Issue 10 — TunableOp crash risk not noted (Section 6, line 365)

**Severity:** Safety
**Current:** `# export PYTORCH_TUNABLEOP_ENABLED=1    # Auto-tune GEMM operations`
**Problem:** IgnatBeresnev reported crashes with TunableOp on gfx1151 and removed it from their setup.
**Fix:** Add warning comment: `# WARNING: IgnatBeresnev reports crashes with TunableOp on gfx1151. Test carefully.`

---

## Issue 11 — `--use-pytorch-cross-attention` in default flags (Section 7, line 443)

**Severity:** Stale — now auto-detected
**Current:** Included in default `COMFY_FLAGS` array.
**Evidence:** ComfyUI's `model_management.py` auto-enables PyTorch SDP attention for gfx1151 when PyTorch >= 2.7 and AOTriton is available. PR #12973 confirmed.
**Fix:** Remove from defaults. Add comment noting it's auto-detected.

---

## Issue 12 — `--bf16-vae` not in defaults (Section 7, lines 447-448)

**Severity:** 10x performance penalty
**Current:** Commented out, presented as equal to `--fp32-vae`.
**Evidence:** ROCm #5807: FP32 = 3.1 TFLOPS, BF16 = 35 TFLOPS on gfx1151. Not a "test both" situation.
**Fix:** Move to default `COMFY_FLAGS`. Update comment block to recommend bf16 as default.

---

## Issue 13 — `--highvram` recommended but subsumed (Section 7, lines 428-430, 450)

**Severity:** Stale
**Current:** Listed as recommended for unified memory.
**Evidence:** From ComfyUI source, both `--highvram` and `--gpu-only` set `HIGH_VRAM`, but `--gpu-only` additionally forces all computation to GPU device. `--gpu-only` is the strictly better flag.
**Fix:** Replace `--highvram` with `--gpu-only --disable-smart-memory` in defaults. Add `--cache-none` as recommended for multi-model workflows.

---

## Issue 14 — Default COMFY_FLAGS too conservative (Section 7, lines 440-444)

**Severity:** Aggregate of issues 11-13
**Current:**
```bash
COMFY_FLAGS=(
    --listen 0.0.0.0
    --disable-mmap
    --use-pytorch-cross-attention
)
```
**Should be:**
```bash
COMFY_FLAGS=(
    --listen 0.0.0.0
    --disable-mmap
    --bf16-vae
    --gpu-only
    --disable-smart-memory
)
```
Optional additions: `--cache-none` (multi-model workflows), `--fast` (still experimental).

---

## Issue 15 — extra_model_paths.yaml missing `is_default: true` (Section 5, lines 270-283)

**Severity:** Correctness — Manager downloads go to wrong dir
**Current:**
```yaml
comfyui_external:
  base_path: ~/comfyui/models/
  checkpoints: checkpoints/
  ...
```
**Problem:** Without `is_default: true`, paths are *appended* to the search list. ComfyUI-Manager's `get_model_dir()` uses `folder_names_and_paths[type][0][0]` — the first entry. Without `is_default`, the internal `models/` dir stays first, and Manager downloads there instead of the external dir.
**Fix:** Add `is_default: true` under the config name:
```yaml
comfyui_external:
  base_path: ~/comfyui/models/
  is_default: true
  checkpoints: checkpoints/
  ...
```

---

## Issue 16 — Model subdirectories incomplete (Section 3, line 148)

**Severity:** Minor — missing dirs created on demand by some tools
**Current:** Creates 10 dirs: `checkpoints, loras, vae, controlnet, clip, clip_vision, diffusion_models, embeddings, upscale_models, text_encoders`
**Missing:** `style_models, vae_approx, hypernetworks, gligen, photomaker, latent_upscale_models, classifiers, model_patches, audio_encoders, frame_interpolation`
**Fix:** Add at minimum `vae_approx` (used by TAESD for live previews — common). The rest are niche but listing them is cheap:
```bash
mkdir -p ~/comfyui/models/{checkpoints,loras,vae,controlnet,clip,clip_vision,diffusion_models,embeddings,upscale_models,text_encoders,style_models,vae_approx,hypernetworks,gligen,photomaker}
```

---

## Issue 17 — hipBLASLt note too narrow (Section 11, line 775)

**Severity:** Misleading
**Current:** "The AMD nightly PyTorch wheels should include it."
**Problem:** The AMD gfx1151 *stable* index wheels also include hipBLASLt. It's not nightlies-only.
**Fix:** "The AMD gfx1151-specific PyTorch wheels (both stable and nightly) include hipBLASLt."

---

## Issue 18 — ComfyUI repo URL (Section 13, line 839)

**Severity:** Minor
**Current:** `https://github.com/comfy-org/ComfyUI`
**Should be:** `https://github.com/comfyanonymous/ComfyUI` — the canonical repo. Comfy-Org exists but the primary upstream is still comfyanonymous.

---

## Issue 19 — Missing source: ROCm #5807 (Section 13)

**Severity:** Missing citation
**Problem:** The FP32 vs BF16 TFLOPS data (3.1 vs 35) that justifies `--bf16-vae` comes from ROCm issue #5807. Not referenced.
**Fix:** Add to issue tracker sources:
```
- **ROCm issue #5807:** FP32 vs FP16/BF16 TFLOPS on gfx1151 — 3.1 vs 35, justifies --bf16-vae.
```

---

## Suggested updated env-vars.sh (for reference)

```bash
#!/usr/bin/env bash
# ComfyUI environment variables for AMD Strix Halo (gfx1151)
# Last updated: 2026-04-25

# ── GPU Target ──────────────────────────────────────────────────
export HSA_ENABLE_SDMA=0
export HIP_VISIBLE_DEVICES=0
export HSA_USE_SVM=0

# ── GFX Version Override ──────���────────────────────────────────
# Native gfx1151 wheels: do NOT set. Only set for generic/Docker wheels.
unset HSA_OVERRIDE_GFX_VERSION

# ── PyTorch Memory Allocator ──���───────────────────────────────
export PYTORCH_HIP_ALLOC_CONF="backend:native,expandable_segments:True,garbage_collection_threshold:0.8,max_split_size_mb:512"

# ── AOTriton ──────────────────────────────────────────────────
export TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1

# ── ROCm paths (ONLY if using system ROCm for rocminfo/rocm-smi) ──
# Skip these if using pip-bundled ROCm (gfx1151 wheels bundle their own).
# export ROCM_PATH=/opt/rocm
# export PATH=$ROCM_PATH/bin:$PATH
# export LD_LIBRARY_PATH=$ROCM_PATH/lib:$LD_LIBRARY_PATH

# ── MIOpen cache (informational — this IS the default location) ──
# First-run compilation is slow (3-5x warm time). Don't panic on cold starts.
# Cache lives at: ~/.config/miopen/
```

## Suggested updated launch flags (for reference)

```bash
COMFY_FLAGS=(
    --listen 0.0.0.0
    --disable-mmap
    --bf16-vae
    --gpu-only
    --disable-smart-memory
)
# Add --cache-none if switching models frequently (prevents 80+ GB accumulation)
# --use-pytorch-cross-attention is auto-detected for gfx1151, omit it
```
