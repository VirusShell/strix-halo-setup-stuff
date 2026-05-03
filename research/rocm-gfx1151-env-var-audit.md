---
title: ROCm gfx1151 Environment Variable Audit — Cross-Service
domain: rocm-strix-halo
created: 2026-05-02
last-verified: 2026-05-02
verified-against: "ComfyUI template, TextGen full template, comfyui-gfx1151-env-vars-and-flags.md research"
sources:
  - type: source-code
    target: "ms-s1-max-setup/templates/native/comfyui.toml — launcher env vars"
  - type: source-code
    target: "ms-s1-max-setup/templates/native/textgen-full.toml — launcher env vars"
  - type: research
    target: "research/comfyui-gfx1151-env-vars-and-flags.md — 7-source cross-reference"
  - type: issue-tracker
    target: "ROCm/ROCm#5499 — SDMA corruption on Strix Halo (Ollama)"
  - type: issue-tracker
    target: "ROCm/ROCR-Runtime#180 — SDMA ring timeout on APUs"
  - type: issue-tracker
    target: "ollama/ollama#14855 — Strix Halo ROCm working guide"
  - type: issue-tracker
    target: "ROCm/TheRock#986 — HSA_OVERRIDE value must be 11.5.1, not 11.0.0"
  - type: issue-tracker
    target: "ROCm/ROCm#5643 — hipBLASLt does not recognize gfx1151"
  - type: issue-tracker
    target: "ROCm/ROCm#6034 — TheRock nightlies ship native gfx1151 kernels"
confidence: [source-code, empirical]
volatility: moderate
applicability: >
  Any ROCm service template targeting gfx1151 (AMD Strix Halo). Env vars are
  runtime-level — they affect all PyTorch ROCm and llama.cpp ROCm workloads
  equally. Template-specific gaps noted below.
keywords:
  - "ident:HSA_ENABLE_SDMA"
  - "ident:HSA_USE_SVM"
  - "ident:HIP_VISIBLE_DEVICES"
  - "ident:PYTORCH_HIP_ALLOC_CONF"
  - "ident:PYTORCH_TUNABLEOP_ENABLED"
  - "ident:TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL"
  - "ident:HSA_OVERRIDE_GFX_VERSION"
  - "topic:environment variables"
  - "topic:gfx1151"
  - "topic:ROCm"
  - "topic:cargo-cult"
lifecycle: active
revalidation-triggers:
  - "TheRock 7.11+ release (may fix SDMA upstream)"
  - "ROCm 7.3+ release"
  - "Any template launcher changes"
---

# ROCm gfx1151 Environment Variable Audit — Cross-Service

Audit of env var consistency across service templates targeting gfx1151.
Identifies gaps, cargo-cult settings, and what's actually needed.

## Current State (2026-05-02)

| Env var | Runtime-level? | ComfyUI template | TextGen full template | Verdict |
|---|---|---|---|---|
| `HSA_ENABLE_SDMA=0` | Yes | Set | Set | Required — SDMA corruption on APU unified memory (ROCm#5499, ROCR-Runtime#180). Affects all ROCm apps. |
| `HSA_USE_SVM=0` | Yes | Set | Not set | **Cargo-cult candidate.** Two community sources recommend it but no confirmed bug report. AMD says fixed in kernel 7.0+. Test removing. |
| `HIP_VISIBLE_DEVICES=0` | Yes | Set | Set | Defensive — prevents phantom device enumeration on single-iGPU systems. |
| `PYTORCH_HIP_ALLOC_CONF` | Yes | Set (w/ `backend:native`) | Set (w/ `backend:native`) | Both templates correct. |
| `PYTORCH_TUNABLEOP_ENABLED=0` | Yes | **Missing** | Set | One community report of TunableOp crashes on gfx1151 (IgnatBeresnev). Confidence: moderate. Needs verification before adding to ComfyUI. |
| `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1` | Yes | **Missing** | Not set | Enables experimental AOTriton attention kernels. Relevant for ComfyUI; unclear benefit for TextGen. |
| `unset HSA_OVERRIDE_GFX_VERSION` | Depends on wheels | Set | Not set | **Wheel-dependent, not app-specific.** ComfyUI unsets because it uses native gfx1151 wheels (`repo.amd.com`). TextGen uses `repo.radeon.com` generic ROCm 7.2 which targets gfx1100 and relies on ISA compat — but this is TextGen's installer choice, not ours to override. See HSA_OVERRIDE section below. |

## Key Findings

### 1. HSA_ENABLE_SDMA=0 is runtime-level, not app-specific

The SDMA DMA engine corruption affects any ROCm application doing large buffer
transfers on unified memory APUs. Confirmed across ComfyUI, Ollama (ROCm#5499),
and generic OpenCL (ROCR-Runtime#180). TextGen's full ROCm path must set this.

TheRock 7.11 nightlies reportedly fix SDMA upstream — this workaround may become
unnecessary with future ROCm releases.

### 2. HSA_USE_SVM=0 — cargo-cult candidate

Set in ComfyUI template and live config. Two community sources (TheRock#2945,
bkpaine1) recommend it, but no confirmed bug report ties it to a specific failure
on gfx1151. AMD documentation says SVM issues were resolved in kernel 7.0+.
Kept as defensive measure pending empirical testing to confirm it can be removed.

### 3. HSA_OVERRIDE_GFX_VERSION — wheel-dependent, not app-specific

Not a ComfyUI bug. ComfyUI correctly distinguishes gfx1151 from gfx1100
(PR #12973). The override is a ROCm runtime workaround for wheels that lack
native gfx1151 kernels.

| Wheel source | gfx1151 kernels? | HSA_OVERRIDE needed? |
|---|---|---|
| `repo.amd.com/rocm/whl/gfx1151/` (ComfyUI) | Yes — native | No — `unset` it |
| `repo.radeon.com/rocm/manylinux/rocm-rel-7.2/` (TextGen one_click.py) | No — targets gfx1100, runs via ISA compat | May need `11.0.0` if auto-compat fails; but this is TextGen's installer choice |
| `download.pytorch.org/whl/rocm7.2` (PyTorch Foundation) | No — gfx1100 only | Segfaults on 7.2, don't use |
| TheRock nightlies | Yes — native | No |

If the override IS set, the value must be `11.5.1` — NOT `11.0.0`. Setting
`11.0.0` forces gfx1100 ISA on gfx1151 and crashes (ROCm/TheRock#986).

TextGen has zero GPU architecture detection — it relies entirely on PyTorch/ROCm.

### 4. hipBLASLt does not recognize gfx1151

hipBLASLt falls back to slower hipBLAS for matrix multiplication on gfx1151
(ROCm#5643). This affects `repo.radeon.com` wheels regardless of HSA_OVERRIDE.
Native gfx1151 wheels (TheRock nightlies, `repo.amd.com`) may include fixes.
This is one concrete performance reason the experimental wheels exist for
ComfyUI — not just "making it work" but getting better GEMM performance.

### 5. Vulkan generally outperforms ROCm on gfx1151

For llama.cpp workloads (GGUF inference), Vulkan RADV beats ROCm on MoE token
generation by ~19% on Strix Halo. The TextGen GGUF template uses the portable
Vulkan build for this reason. ROCm's advantage is limited to prompt processing
and Transformers-based workloads that require PyTorch.

## Action Items

- [x] Add `HSA_ENABLE_SDMA=0` to TextGen full template launcher (done 2026-05-02)
- [ ] Verify `PYTORCH_TUNABLEOP_ENABLED=0` is actually needed for ComfyUI before adding
- [ ] Decide on `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1` for ComfyUI template
- [ ] Test removing `HSA_USE_SVM=0` from ComfyUI to confirm it's unnecessary
- [x] Determine `repo.radeon.com` ROCm 7.2 wheel gfx1151 status — targets gfx1100, runs via ISA compat. Not our problem to solve; TextGen's installer choice.
