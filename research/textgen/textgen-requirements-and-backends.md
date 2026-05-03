---
title: "TextGen 4.6.2 — Requirements Structure, Backends, and Installation Paths"
domain: ml-tooling
created: 2026-04-30
last-verified: 2026-05-01
verified-against: "TextGen 4.6.2 (main branch clone + ROCm/Vulkan portable releases)"
sources:
  - type: source-code
    target: "textgen-main-4.6.2/requirements/{portable,full}/*.txt"
  - type: source-code
    target: "textgen-main-4.6.2/one_click.py"
  - type: source-code
    target: "textgen-main-4.6.2/start_linux.sh"
  - type: source-code
    target: "textgen-main-4.6.2/server.py (--portable flag handling)"
  - type: source-code
    target: "textgen-portable-4.6.2-linux-rocm7.2/portable_env/ (installed packages)"
  - type: source-code
    target: "textgen-portable-4.6.2-linux-vulkan/portable_env/ (installed packages)"
  - type: source-code
    target: "oobabooga/llama-cpp-binaries v0.123.0 — commit 69fa6a0, llama.cpp submodule at b8893"
  - type: official-docs
    target: "textgen-main-4.6.2/README.md"
  - type: official-docs
    target: "https://github.com/oobabooga/textgen/wiki"
  - type: official-docs
    target: "https://github.com/oobabooga/textgen/wiki/11-%E2%80%90-AMD-Setup (outdated — still references ROCm 6.4)"
  - type: community-consensus
    target: "llama.cpp discussions #22411, #10879, #21043; issues #21284, #20934, #20354"
  - type: community-consensus
    target: "turboderp-org/exllamav3 issue #41, releases v0.0.29–v0.0.31"
  - type: community-consensus
    target: "docs/strix-halo_textgen_configuration.md (cross-validated research, April 2026)"
confidence: [source-code, empirical, community-consensus]
volatility: moderate
applicability: >
  Applies to any attempt to install or template TextGen on AMD hardware.
  Understanding the portable vs full split and which backends require PyTorch
  is critical for deciding the integration strategy on the MS-S1 MAX (Strix
  Halo / gfx1151). Misunderstanding this leads to either a GGUF-only install
  that can't run Transformers/ExLlamaV3, or a full install that fights the
  official installer.
keywords:
  - "ident:textgen"
  - "ident:oobabooga"
  - "ident:text-generation-webui"
  - "topic:llm-inference"
  - "topic:requirements"
  - "topic:installation"
  - "topic:backends"
  - "topic:amd-rocm"
  - "topic:strix-halo"
  - "domain:ml-tooling"
lifecycle: active
related:
  - "research/textgen/PLAN-textgen-template-rework.md"
  - "research/textgen-installer-architecture.md"
revalidation-triggers:
  - "TextGen version bump beyond 4.6.2"
  - "New portable release with different package set"
  - "PyTorch version bump in one_click.py"
---

## Project Name Change

TextGen was recently renamed from `text-generation-webui`. References in older
docs, community posts, URLs, and even some internal paths may still use the old
name. The canonical repo is now `github.com/oobabooga/textgen`. Be mindful of
stale references when searching for community solutions or wiki pages — some
wiki URLs may still use the old slug.

Wiki: https://github.com/oobabooga/textgen/wiki

---

## Two Installation Tiers

TextGen has two distinct installation tiers with different capability sets:

### Portable (GGUF/llama.cpp only)

- **Backends:** llama.cpp, ik_llama.cpp — GGUF models only
- **No PyTorch** — not installed, not needed
- **No training, no image generation, no extensions**
- **`--portable` flag:** Cosmetic only — hides training/image generation tabs
  in the UI, forces model filter to llama.cpp. Does NOT change paths, deps,
  or update behavior.
- **Self-contained:** `portable_env/` is a pip venv with Python 3.13 and all
  deps pre-installed. No conda.
- **Launch:** `start_linux.sh` detects `portable_env/` and runs
  `./portable_env/bin/python3 server.py --portable --api --auto-launch`
  directly, skipping the entire conda/one_click.py path.
- **Update path:** Unknown — likely "download a new release." No built-in
  update mechanism for portable builds (the update wizard is part of
  one_click.py which is never invoked in portable mode).

### Full (all backends)

- **Backends:** llama.cpp, ik_llama.cpp, Transformers, ExLlamaV3, TensorRT-LLM
- **Requires PyTorch** — installed via conda (one-click) or manually
- **Training, image generation, extensions all available**
- **Uses conda (one-click) or manual venv** — `installer_files/env/` (conda)
  or user-managed venv
- **Launch:** `start_linux.sh` → conda activate → `one_click.py` → `server.py`
- **Update path:** `update_wizard_linux.sh` → `one_click.py --update-wizard`
  (git pull + re-install requirements + re-install PyTorch)

---

## Requirements File Comparison

### Portable AMD (`requirements/portable/requirements_amd.txt`)

Core web UI only. ~25 packages:
- Web framework: fastapi, gradio (custom fork 4.37.2+custom.20), starlette
- Data: numpy, pyyaml, jinja2, markdown, pydantic
- API: flask_cloudflared, sse-starlette, tiktoken
- Docs: pymupdf, python-docx, trafilatura
- HF: huggingface-hub
- **llama.cpp:** `llama_cpp_binaries-0.123.0+rocm7.2` (from oobabooga's GitHub releases)
- **No PyTorch, no transformers, no accelerate, no training deps**

### Portable Vulkan (`requirements/portable/requirements_vulkan.txt`)

Identical to portable AMD except:
- **llama.cpp:** `llama_cpp_binaries-0.123.0+vulkan`

### Portable CUDA (`requirements/portable/requirements.txt`)

Identical to portable AMD except:
- **llama.cpp:** `llama_cpp_binaries-0.123.0+cu124`

### Full AMD (`requirements/full/requirements_amd.txt`)

Everything in portable PLUS:
- `accelerate==1.13.*` — HF model loading/offloading
- `transformers==5.5.*` — HF Transformers backend
- `diffusers==0.37.*` — Image generation
- `peft==0.18.*` — LoRA training
- `safetensors==0.7.*`
- `torchao==0.15.*` — **PROBLEMATIC: CUDA-only on PyPI**
- `datasets`, `pandas`, `scipy`, `sentencepiece`, `tensorboard`, `wandb`
- `einops`, `Pillow`
- Same `llama_cpp_binaries-0.123.0+rocm7.2`

**Notable absences vs full CUDA:**
- No `bitsandbytes` (CUDA-only quantization)
- No `xformers` (CUDA-only attention)
- No `flash-linear-attention` (CUDA-only)
- No `exllamav3` pre-built wheel (CUDA-only builds provided)
- No `flash_attn` pre-built wheel (CUDA-only builds provided)
- No `ik_llama_cpp_binaries` (only in CUDA full)
- No `triton` (only in CUDA full, Windows only)

**PyTorch is NOT listed in any requirements file.** It's expected to be
installed separately — either by `one_click.py` (which pulls it from
`repo.radeon.com/rocm/manylinux/rocm-rel-7.2/`) or manually per the README's
conda instructions.

### Full CUDA (`requirements/full/requirements.txt`)

Everything in full AMD PLUS all the CUDA-specific libraries above, plus
pre-built wheels for ExLlamaV3, flash_attn, and ik_llama.cpp.

### Nowheels variants

Both `portable/requirements_nowheels.txt` and `full/requirements_nowheels.txt`
strip all `.whl` URLs — same pip-installable packages but no pre-built
platform binaries. For users who compile llama.cpp, ExLlamaV3, etc. from
source.

---

## Portable Build — Installed Packages

Both ROCm and Vulkan portable builds ship with **identical packages** except
for the llama_cpp_binaries variant. Key observations:

- Python 3.13
- pip 26.0.1
- gradio 4.37.2+custom.20 (oobabooga's fork)
- numpy 2.2.6, pydantic 2.11.0, requests 2.33.1
- huggingface_hub 1.5.0 (for model downloads)
- tiktoken 0.12.0 (for API token counting)
- **No PyTorch, no torch, no transformers, no accelerate**
- **No training or image generation deps**

The portable env is a clean, minimal install — exactly what the portable
requirements file specifies, nothing more.

---

## one_click.py Installer — Key Behaviors

### PyTorch installation (AMD path)

```python
TORCH_VERSION = "2.9.1"
PYTHON_VERSION = "3.13"

# AMD install command:
f"python -m pip install https://repo.radeon.com/rocm/manylinux/rocm-rel-7.2/"
f"torch-{TORCH_VERSION}%2Brocm7.2.0.lw.git7e1940d4-cp313-cp313-linux_x86_64.whl "
f"--find-links https://repo.radeon.com/rocm/manylinux/rocm-rel-7.2/"
```

This is the **official AMD-hosted ROCm 7.2 wheel** from `repo.radeon.com`,
not experimental. It targets generic ROCm — should work on gfx1151 with
`HSA_OVERRIDE_GFX_VERSION=11.5.1` (same pattern as other services in this
project).

### Update flow

`update_requirements()` does:
1. `git pull --autostash`
2. Re-install PyTorch (calls `get_pytorch_update_command` — same URL as
   initial install but with `--upgrade`)
3. Clean outdated pytorch/cuda deps (removes packages with old version
   patterns like `cu121`, `rocm6`, `torch2.4`, etc.)
4. `pip install -r requirements/full/requirements_amd.txt --upgrade`

**Critical:** The update flow **always re-installs PyTorch from the hardcoded
ROCm URL.** If we were to swap PyTorch wheels for gfx1151-specific builds,
the next update would overwrite them. Any integration strategy must account
for this.

### State tracking

`one_click.py` uses `.installer_state.json` to track:
- `gpu_choice` (persisted after first-run selection)
- `last_installed_commit` (to detect when requirements changed)
- `installed_wheels` (for incremental wheel updates)

### CMD_FLAGS.txt

The one-click installer only writes to `CMD_FLAGS.txt` for CPU mode (adds
`--cpu`). Otherwise, it leaves the file alone for users to customize.
`start_linux.sh` passes `$@` to `one_click.py`, which passes flags to
`server.py`. Users can also put flags in `user_data/CMD_FLAGS.txt` — the
official `start_linux.sh` doesn't read it directly, but `server.py` does
(via its own flag parsing).

---

## start_linux.sh — Dual-Path Launch

```bash
# Portable path (skips conda entirely)
if [ -d "portable_env" ]; then
    ./portable_env/bin/python3 server.py --portable --api --auto-launch "$@"
    exit $?
fi

# Full path (conda + one_click.py)
# ... miniforge install, conda env create, conda activate ...
python one_click.py $@
```

Key: the portable path sets `PYTHONNOUSERSITE=1` and unsets
`PYTHONPATH`/`PYTHONHOME` for environment isolation. This is a pattern our
custom launcher should replicate.

---

## Backend Availability by Install Tier

| Backend | Portable | Full AMD | Full CUDA |
|---------|----------|----------|-----------|
| llama.cpp (GGUF) | Yes (ROCm 7.2 or Vulkan) | Yes (ROCm 7.2) | Yes (CUDA 12.4) |
| ik_llama.cpp | No | No | Yes |
| Transformers | No | Yes | Yes |
| ExLlamaV3 | No | No (no wheel) | Yes (pre-built) |
| TensorRT-LLM | No | No | Yes |
| Training (LoRA) | No | Yes | Yes |
| Image generation | No | Yes | Yes |
| bitsandbytes quant | No | No | Yes |
| flash_attn | No | No | Yes |

### ExLlamaV3 on AMD — Confirmed Unavailable (May 2026)

ExLlamaV3 is **CUDA-only in practice**. Verified as of 2026-05-01:

- All releases (v0.0.29 through v0.0.31) ship only `cu128` wheels. Zero
  ROCm/HIP wheels exist for any release.
- The README lists ROCm support under "What's missing?" and states
  "ROCm theoretically supported, no AMD devices to test."
- GitHub issue #41 ("Possible ETA for AMD compatibility?", opened
  2025-05-23) remains open with no maintainer response.
- No community evidence of successful ROCm builds on any AMD GPU.
- TextGen's maintainer does not include ExLlamaV3 in the AMD requirements.
- Upstream blockers remain: AOTriton issue #5404 (gfx1151 flash attention)
  still open, plus ROCm gfx1151 bugs #5890, #5991, #6027, #5824, and
  new #6146 (page fault on hipMemcpy in ROCm 7.2.1).

**Bottom line:** ExLlamaV3's EXL3 quantization format is inaccessible on
Strix Halo for the foreseeable future. This does NOT diminish the value of
the full install — it means the full install's advantage is Transformers
(HF inference + training), not ExLlamaV3.

---

## Implications for MS-S1 MAX (Strix Halo / gfx1151)

### What works today (confirmed)

- **llama.cpp Vulkan (RADV)** via portable build — **recommended for MoE
  token generation**. The TextGen 4.6.2 portable Vulkan build ships
  `llama_cpp_binaries-0.123.0+vulkan`, built from llama.cpp **b8893**
  (2026-04-23). This is 433 commits ahead of b8460 and includes both
  critical Vulkan PRs (#19625 Wave32 FA, #20551 graphics queue on AMD).
  No ROCm dependency, no HSA override needed. Ubuntu 26.04's Mesa 26.0.3
  provides RADV with cooperative matrix support active.

- **llama.cpp ROCm 7.2** via portable build — works, but Vulkan RADV
  outperforms it for MoE token generation by ~19%. ROCm may still lead
  on prompt processing for some workloads. ROCm 7.2 ships native gfx1151
  kernels, so `HSA_OVERRIDE_GFX_VERSION` is likely NOT needed (try
  without first; if needed, use `11.5.1`). **Important:** if using ROCm
  with KV cache quantization, ensure symmetric K/V types (e.g.,
  `-ctk q4_0 -ctv q4_0`) — asymmetric configs silently fall back to a
  slower non-fused Flash Attention path (llama.cpp Discussion #22411).

- **PyTorch ROCm 7.2** from `repo.radeon.com` — official AMD wheel,
  ROCm 7.2 has native gfx1151 kernels. Should work without HSA override.

- **Transformers** backend with the above PyTorch — standard HF inference.
  Note: no bitsandbytes on AMD (CUDA-only), so no 4/8-bit quantization
  via that path. Full-precision or GGUF only.

### What's confirmed unavailable

- **ExLlamaV3** — CUDA-only, no ROCm wheels, no maintainer AMD hardware,
  no community builds. Not viable on Strix Halo. (See section above.)
- **ik_llama.cpp GPU** — CUDA/CPU only. Author explicitly refuses
  ROCm/Vulkan issues. CPU mode works (16 Zen5 cores + AVX2).
- **TensorRT-LLM** — NVIDIA only.
- **bitsandbytes** — CUDA-only. Not in AMD requirements.
- **flash_attn, xformers** — CUDA-only.

### What's uncertain

- **torchao on AMD** — listed in full AMD requirements but is CUDA-only
  on PyPI. The current template hack (install then uninstall) is fragile.
- **Whether custom/experimental gfx1151 ROCm builds offer meaningful
  benefit** over generic ROCm 7.2. Evidence strongly suggests they're not
  needed — ROCm 7.2 ships native gfx1151 kernels, and the official AMD
  wheel from repo.radeon.com is the same one the installer uses. Using it
  avoids depending on experimental repos and makes the update flow a
  non-issue. Needs empirical verification on the actual hardware.

### Vulkan vs ROCm for llama.cpp — Summary (May 2026)

Cross-referenced from `docs/strix-halo_textgen_configuration.md` and
updated with May 2026 research:

| Workload | Winner | Margin | Notes |
|----------|--------|--------|-------|
| MoE token generation | Vulkan RADV | ~19% | Qwen3.5-35B-A3B: 64.85 vs 54.67 t/s |
| Dense token generation | ~Tied | <2% | Bandwidth-bound |
| Prompt processing (MoE) | ROCm (usually) | Variable | 752 vs 624 t/s on gpt-oss-120b; ROCm tile size fix #21284 still unmerged |
| Prompt processing (dense) | ~Tied | — | — |

The ROCm TG deficit is confirmed cross-RDNA (not gfx1151-specific) —
issue #20934 shows the same pattern on RX 7900 XTX (gfx1100). RDNA 4
(R9700) benchmarks in Discussion #21043 also confirm RADV advantage.

**Recommendation:** Vulkan RADV as default for interactive MoE inference.
ROCm for pp-heavy batch workloads. AMDVLK can beat both on specific
quantizations (Q6_K_XL) but has terrible prefill performance.

### Decision framework

The key question is: **does the user need backends beyond llama.cpp?**

- **GGUF only (most users):** Portable Vulkan build is the cleanest path.
  Ships with b8893 llama.cpp including all MoE performance PRs. Set env
  vars (`--no-mmap`, `PYTORCH_TUNABLEOP_ENABLED=0`) in a thin launcher
  wrapper, done. No PyTorch, no dependency management, no ROCm stack.

- **Transformers/training needed:** Full install via one_click.py. The
  official ROCm 7.2 PyTorch wheel from `repo.radeon.com` should work
  without experimental builds. The update flow re-installs PyTorch from
  the same URL, so using the official wheel makes updates a non-issue.
  Custom launcher for env vars only. Note: no quantization options beyond
  GGUF — no bitsandbytes, no ExLlamaV3. Training (LoRA) works.

- **ExLlamaV3:** Not an option on AMD. Period.

---

## Custom/Experimental ROCm Builds — Almost Certainly Not Needed

The current template installs PyTorch from an experimental AMD gfx1151 index.
But the official `one_click.py` installer and README both point to
`repo.radeon.com/rocm/manylinux/rocm-rel-7.2/` for the AMD PyTorch wheel.
This is the standard ROCm 7.2 build, not gfx1151-specific.

**ROCm 7.2 ships native gfx1151 kernels.** The cross-validated research in
`docs/strix-halo_textgen_configuration.md` confirms: ROCm 7.2 ships
`gfx1151.hsaco` kernels in rocBLAS and `gfx11-generic` ISA fallback.
`rocminfo` on a stock 7.2 install reports both ISAs. Working setups
omit `HSA_OVERRIDE_GFX_VERSION` entirely. The override is a pre-7.2
hack that worked because gfx1100/gfx1150 kernels happened to be
ABI-compatible — with native gfx1151 support, it's redundant or
potentially harmful.

**For the portable Vulkan path, ROCm is not involved at all** — Vulkan
uses Mesa RADV, not ROCm. No PyTorch, no ROCm stack, no override needed.

**For the full install (Transformers), the official ROCm 7.2 wheel should
work without experimental builds.** This would:

1. Eliminate dependency on experimental/unstable package indexes
2. Let us use the same PyTorch the official installer would install
3. Make the update flow (`one_click.py` re-installing PyTorch) a non-issue
4. Avoid the torchao hack entirely (let the installer handle it or fail
   gracefully)

**This should be verified empirically** on the actual hardware, but the
evidence is strong: ROCm 7.2 production stable (7.2.2) is the recommended
version for gfx1151, and it has native kernel support.

### Research gap: experimental ROCm builds on Strix Halo

The question "do TheRock nightlies or experimental gfx1151 ROCm builds
give meaningful gains over stock ROCm 7.2.2?" has not been directly
answered. Scattered findings suggest the picture is nuanced:

- `docs/strix-halo_textgen_configuration.md` notes ROCm 7.2.2 is
  production stable. Versions 7.9-7.12 are TheRock technology previews.
  gfx1151 improvements live in kernel + linux-firmware, not user-space
  ROCm — suggesting the ROCm version matters less than kernel version.
- `lemonade-sdk/llamacpp-rocm` ships builds with ROCm 7.13.0 nightlies
  targeting gfx1151 with rocWMMA FA enabled (late April 2026).
- kyuz0 toolbox containers tagged `-rocwmma-improved` bake in
  experimental patches for gfx1151 tile sizes (related to issue #21284).
- TheRock #4645 had a hard 64 GB allocation cap specific to nightlies,
  which ROCm 7.2.2 stable avoids.

**Not investigated:** Whether these experimental builds deliver measurable
t/s gains for llama.cpp or PyTorch workloads on gfx1151 vs stock 7.2.2.
Community benchmarks (lhl/strix-halo-testing, visorcraft/strix-halo-llm-perf)
likely have this data but it wasn't directly compared. This is a future
research item if the official ROCm 7.2 path turns out to underperform.

---

## llama_cpp_binaries — oobabooga's Custom Builds

TextGen does NOT use the standard `llama-cpp-python` package. It uses
`llama_cpp_binaries`, pre-built by oobabooga and hosted on their GitHub:
`github.com/oobabooga/llama-cpp-binaries/releases`

### Version mapping (v0.123.0)

`llama_cpp_binaries-0.123.0` was published 2026-04-23, built from
oobabooga's llama.cpp fork at commit `8e15485`, which merges upstream
`ggml-org/llama.cpp` at commit `6217b49` — corresponding to upstream
**b8893**. This is **433 commits ahead of b8460** (the build that first
included the critical Vulkan AMD PRs #19625 and #20551).

### Available variants

- `+cu124` — CUDA 12.4
- `+rocm7.2` — ROCm 7.2
- `+vulkan` — Vulkan compute
- `ik_llama_cpp_binaries` variants for CUDA only (no Vulkan/ROCm)

All variants are built from the same submodule state. Platform-specific
wheels for Linux x86_64 and Windows amd64.

### Strix Halo relevance

The Vulkan variant includes both Wave32 flash-attention (#19625) and
graphics-queue-on-AMD (#20551) optimizations that drive the ~19% MoE TG
advantage over ROCm on gfx1151. **The portable Vulkan build delivers
peak MoE performance out of the box** — no need to build from master
or use kyuz0 toolbox containers (though those may track even newer
llama.cpp commits).

The ROCm variant should work on gfx1151 with native ROCm 7.2 kernels
(HSA override likely not needed). The Vulkan variant bypasses ROCm
entirely.

### Wiki outdated

The TextGen wiki page "11 — AMD Setup" still references ROCm 6.4 and
points to `pytorch.org/whl/rocm6.4`. The actual codebase (one_click.py)
has moved to ROCm 7.2 from `repo.radeon.com`. The wiki has not been
updated to match.

---

## ROCm-Specific Gotcha: Symmetric KV Cache Quantization

llama.cpp Discussion #22411 (2026-04-27): On AMD HIP/ROCm, the fused
Flash Attention kernel **only activates when K and V cache quantization
types match** (e.g., `-ctk q4_0 -ctv q4_0`). Asymmetric configurations
like `-ctk q4_0 -ctv f16` silently fall back to the slower non-fused
path with **no warning**. The fused path is "significantly faster" for
token generation.

This means ROCm users who benchmarked with asymmetric KV configs were
unknowingly measuring the slow path — part of the ROCm-vs-Vulkan TG
deficit may have been this, not an inherent backend difference. Vulkan
does not have this restriction.

**Actionable:** If using ROCm for llama.cpp, always use symmetric KV
cache types. This applies to TextGen's llama.cpp loader via the
`--cache-type` flag or `CMD_FLAGS.txt`.

---

## Gradio Fork

TextGen uses a custom Gradio fork: `gradio-4.37.2+custom.20`. This is
pinned to a specific release hosted on oobabooga's GitHub. It's the same
version across all requirements files (portable and full). This fork must
be preserved during any install approach — using upstream Gradio will break
the UI (the `dark_theme` TypeError from earlier was exactly this kind of
version mismatch).
