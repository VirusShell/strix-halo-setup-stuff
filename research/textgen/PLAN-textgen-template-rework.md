# TextGen Template Rework — Investigation Plan

**Created:** 2026-04-30
**Last updated:** 2026-05-03
**Status:** Implemented — templates reworked
**Relates to:** `ms-s1-max-setup/templates/native/textgen-full.toml`, `ms-s1-max-setup/templates/native/textgen-gguf.toml`, `research/textgen-installer-architecture.md`

---

## Problem Statement

The current TextGen template bypasses the official installer entirely — it creates
a standalone pip venv, manually installs PyTorch from the gfx1151 AMD index, clones
the repo, and runs `pip install -r requirements_amd.txt`. This works for first
install but **fights TextGen's design** in ways that will cause ongoing maintenance
burden and user-facing breakage:

1. **No update path.** TextGen has a built-in update mechanism (`update_wizard_linux.sh`,
   `one_click.py` update flow). Our template ignores this and provides a bare
   `git pull` + `pip install -r requirements_amd.txt` script. Every time TextGen
   updates its dependencies, pins new versions, or changes its installer logic,
   our template needs manual intervention to stay compatible.

2. **Dependency lifecycle mismatch.** TextGen uses conda; we use pip venv. TextGen
   pins a custom Gradio fork via direct wheel URLs; our pip install can resolve
   these but the interaction with `--upgrade` and version resolution is fragile.
   The `dark_theme` TypeError on a Windows install demonstrated exactly this kind
   of version drift.

3. **`CMD_FLAGS.txt` overlooked.** TextGen reads persistent launch flags from
   `user_data/CMD_FLAGS.txt`. The current template writes a CMD_FLAGS.txt with
   hardcoded flags (`--api --listen --listen-port {port} --api-port {api_port}`),
   but the launch script (`run_amd_gpu.sh`) doesn't read it — it passes flags
   directly on the command line. This means the user can't customize flags the
   way TextGen intends.

4. **Working directory mismatch.** The launch script `cd`s to the wrong directory,
   causing `server.py` to fail on relative paths like `user_data/models`. A fix
   was applied to the template (pending commit) but this is symptomatic of not
   understanding how TextGen expects to be launched.

5. **torchao fragility.** `requirements_amd.txt` includes `torchao==0.15.*` which
   is CUDA-only on PyPI. The template installs it then immediately uninstalls it —
   a hack that could break if torchao pulls in CUDA torch as a transitive dep.

6. **Vulkan vs ROCm for llama.cpp was never evaluated.** The template installs
   the ROCm portable by default, but there are legitimate reasons to prefer Vulkan
   for llama.cpp on Strix Halo — and this project likely has existing research on
   this exact question from other services that bundle llama.cpp (e.g., Open WebUI
   via Ollama, or any other LLM inference tool). That research was never consulted.

---

## What Was Recently Done (2026-04-30)

- **cwd fix applied to template:** Changed launch script from `cd "$(dirname "$0")"`
  to `cd "$(dirname "$0")/textgen"` so `server.py` finds `user_data/models`.
  Pending commit.

- **Research doc created:** `research/textgen-installer-architecture.md` documents
  the official installer's internals (`one_click.py`, `start_linux.sh`), the
  PyTorch hardcoding problem, requirements file analysis, and the custom Gradio
  fork discovery. **Note:** Some of the recommendations in that doc (e.g., "filter
  torchao and keep the current approach") may be superseded by this rework plan.

---

## Research Needed

### 1. Portable build analysis

Three builds are available in `research/textgen/` for comparison (all v4.6.2,
the most recent release as of 2026-04-30 — no need to re-fetch):

- `textgen-main-4.6.2/` — main branch clone (no `portable_env/`, has `one_click.py` and full installer machinery)
- `textgen-portable-4.6.2-linux-rocm7.2/` — portable release (has `portable_env/` with ROCm llama.cpp)
- `textgen-portable-4.6.2-linux-vulkan/` — portable release (has `portable_env/` with Vulkan llama.cpp)

**Already known from README:**

- The `--portable` flag (line 408 of README) simply hides UI features not
  available in portable mode (like training). It's cosmetic, not structural.
- Portable builds are **GGUF/llama.cpp only**. ExLlamaV3, Transformers,
  training, image generation, and extensions all require the one-click installer
  (README lines 26-28, 90, 127-128). This is a major constraint on Option A.
- The README shows a "manual portable install with venv" path (clone, pip
  install from `requirements/portable/requirements.txt`, run with `--portable`).
  This is a lightweight official path that uses pip, not conda.
- The full conda install specifies `python=3.13` (README line 182). The manual
  portable section still says "Python 3.9+" but that's outdated — actual minimum
  is now 3.13.

**Answered (see `textgen-requirements-and-backends.md` for full details):**

- `portable_env/` contains ~80 packages, Python 3.13, no PyTorch, no
  transformers. ROCm and Vulkan builds are identical except for the
  `llama_cpp_binaries` variant (+rocm7.2 vs +vulkan).
- `start_linux.sh` detects `portable_env/` and launches directly with
  `--portable --api --auto-launch`, skipping conda/one_click.py entirely.
- Portable builds have no built-in update mechanism — likely download-new-release
  only.
- The portable/full split maps exactly to GGUF-only vs full-backend. Portable
  requirements have ~25 packages (web UI + llama.cpp binary). Full AMD adds
  transformers, accelerate, diffusers, peft, torchao, etc.
- PyTorch is NOT in any requirements file — it's installed separately by
  one_click.py (from repo.radeon.com official ROCm 7.2 wheel) or manually.

**Remaining questions:**

- Can the official ROCm 7.2 PyTorch wheel from repo.radeon.com work on
  gfx1151 without HSA_OVERRIDE_GFX_VERSION? Evidence strongly suggests
  yes (ROCm 7.2 ships native gfx1151 kernels), but needs empirical
  verification on the actual hardware.

### 2. Vulkan vs ROCm for llama.cpp on Strix Halo — ANSWERED

**See `textgen-requirements-and-backends.md` and
`docs/strix-halo_textgen_configuration.md` for full details.**

Summary (verified May 2026):

- **Vulkan RADV wins MoE token generation by ~19%** on gfx1151. This is
  driven by llama.cpp PRs #19625 (Wave32 FA) and #20551 (graphics queue),
  both in b8460+. Confirmed cross-RDNA (not a gfx1151 quirk).
- **ROCm can win prompt processing** on some workloads (752 vs 624 t/s on
  gpt-oss-120b). Tile size fix #21284 still unmerged — ROCm has ~20%
  more pp headroom once it lands.
- **Dense models: ~tied** (<2% difference, bandwidth-bound).
- **AMDVLK can beat both** on specific quants (Q6_K_XL) but has terrible
  prefill.
- **TextGen portable Vulkan build (v0.123.0) ships b8893** — 433 commits
  ahead of b8460. All critical Vulkan PRs included. Peak MoE performance
  out of the box.
- **ExLlamaV3: confirmed CUDA-only.** No ROCm wheels, no maintainer AMD
  hardware, no community builds. Not viable on Strix Halo.
- **ik_llama.cpp: CUDA/CPU only.** No Vulkan/ROCm portable.
- **Symmetric KV cache required for fused FA on ROCm** (Discussion #22411).
  Asymmetric configs silently fall back to slow path.

**Recommendation:** Vulkan RADV as default for interactive MoE inference.
ROCm for pp-heavy batch workloads only.

### 3. Adapting to TextGen's design vs adapting TextGen to ours

The current approach takes full ownership of the install. Two alternative
strategies should be evaluated:

**Option A: Portable Vulkan build, no wheel swaps needed.**
Download the Vulkan portable release, use TextGen's own `start_linux.sh`
and `--portable` mode. No PyTorch swaps, no ROCm stack, no wheel
management. Custom launcher wrapper only for env vars (`--no-mmap`,
`PYTORCH_TUNABLEOP_ENABLED=0`, environment isolation).
**Status:** The portable Vulkan build ships b8893 llama.cpp with all
critical MoE performance PRs. Delivers ~19% better MoE TG than ROCm
on gfx1151 out of the box. No dependency management, no update flow
complexity. **Limitation:** GGUF/llama.cpp only — no Transformers,
no training, no image generation, no extensions.

**Option B: Official one_click.py installer, no surgical overrides.**
Let `one_click.py` install everything including PyTorch from
`repo.radeon.com` (official ROCm 7.2 wheel with native gfx1151 kernels).
**No need to swap PyTorch wheels** — the official wheel should work,
and the update flow re-installing it is fine since it's the same wheel.
Custom launcher wrapper for env vars only. Handles torchao gracefully
(the installer deals with it). Gives Transformers, training, image
generation, extensions — everything except ExLlamaV3 (CUDA-only) and
bitsandbytes (CUDA-only).
**Status:** Needs empirical verification that the official ROCm 7.2
PyTorch wheel works on gfx1151 without HSA_OVERRIDE_GFX_VERSION.
Evidence is strong but not yet tested on this hardware.

~~**Option C (rejected):** Hybrid portable structure with our own env was
considered but rejected — it would incur more tech debt than either A or B
without clear benefits.~~

**Note:** Options A and B are not mutually exclusive. The template could
offer both: portable Vulkan for GGUF-only users (fast, simple), and full
installer for users who need Transformers/training. The choice is about
what the user needs, not which approach is "better."

### 4. CMD_FLAGS.txt and custom launcher scope — RESOLVED

**CMD_FLAGS.txt is the right place for TextGen flags.** The template should
seed sensible defaults at install time — `--no-mmap`, `--api`, `--listen`,
port settings — into `user_data/CMD_FLAGS.txt`. This is working WITH
TextGen's design: TextGen reads the file, the user can edit it or change
settings via the webui, and updates won't clobber it.

The old template's mistake was bypassing CMD_FLAGS.txt (writing it but then
passing flags directly on the command line in a custom launcher). The fix
is to put TextGen flags where TextGen expects them and keep the launcher
for host-level concerns only.

**Launcher wrapper scope (env vars only):**
- `PYTHONNOUSERSITE=1`, `unset PYTHONPATH`, `unset PYTHONHOME` (env isolation)
- `HIP_VISIBLE_DEVICES=0`
- `PYTORCH_TUNABLEOP_ENABLED=0`
- `PYTORCH_HIP_ALLOC_CONF=backend:native,expandable_segments:True,...`
- Then delegate to TextGen's own `start_linux.sh "$@"`

**CMD_FLAGS.txt defaults (seeded at install):**
- `--no-mmap` (mandatory for gfx1151 stability with large models)
- `--api` (enable OpenAI-compatible API)
- `--listen --listen-port {port}` (network access)
- `--api-port {api_port}`

---

## Flaws in Current Template (Summary)

| Issue | Severity | Status | Description |
|-------|----------|--------|-------------|
| Full installer bypass | High | **Fixed** | Template now delegates to TextGen's one_click.py via start_linux.sh |
| CMD_FLAGS.txt ownership | Medium | **Fixed** | Seed defaults in CMD_FLAGS.txt, no flags on command line |
| cwd mismatch | High | **Fixed** | No custom launcher by default — TextGen handles its own cwd |
| torchao hack | Medium | **Fixed** | Official installer handles it; we don't touch deps |
| Vulkan vs ROCm not evaluated | Medium | **Resolved** | Vulkan RADV recommended for MoE TG; ROCm for pp-heavy. See research. |
| Custom launch script | Medium | **Fixed** | Only created when user opts into ROCm features; thin conditional wrapper |
| No `--portable` flag | Low | **Resolved** | Cosmetic only — hides training/extensions tabs |
| `python_embeded/` naming | Low | **Fixed** | No custom env management — TextGen creates installer_files/ |
| Experimental ROCm builds | Medium | **Fixed** | Available as opt-in config option (native gfx1151 wheels) |
| ExLlamaV3 unavailable | Info | **Resolved** | CUDA-only, not viable on Strix Halo. Not a template flaw, just a constraint. |

---

## Implementation (2026-05-03)

### Decision: Don't overstep TextGen's design

The prior approach (Options A/B as mutually exclusive paths, custom launcher
always baked in) was rejected for overstepping. TextGen already has a launcher
(`start_linux.sh`) and a first-run setup flow. The tool should not replicate
or bypass these.

**New approach — user chooses, tool stays out of the way:**

1. **Variant choice: Portable or Full** (feature set, not backend)
   - Portable (Vulkan): pre-built, GGUF-only, best MoE performance on gfx1151
   - Full: all features, TextGen's first-run handles backend selection

2. **For Portable:** Download, write CMD_FLAGS.txt, done. User runs
   `start_linux.sh` directly. No custom launcher.

3. **For Full:** Clone, write CMD_FLAGS.txt, done. User runs `start_linux.sh`
   directly. TextGen's first-run setup prompts for GPU type.

4. **Post-install config options (Full only):**
   - **ROCm environment tuning** — creates `run.sh` wrapper with gfx1151
     stability vars (HSA_ENABLE_SDMA, HIP_VISIBLE_DEVICES, TUNABLEOP,
     HIP_ALLOC_CONF). Only activates when `.enable_rocm_tuning` flag exists.
   - **Native gfx1151 PyTorch wheels** — auto-replaces generic ROCm 7.2
     wheels with native gfx1151 builds from `repo.amd.com/rocm/whl/gfx1151/`
     after first-run completes. Triggered by `.enable_rocm_nightlies` flag.
     Self-healing: marker cleared on `git pull` update so wheels re-apply.

5. **No manual tasks.** If the user opts into nightlies, the launcher handles
   it automatically on second launch (after first-run creates the env). If
   they opt into tuning, the env vars are set by the wrapper. Nothing to
   remember or hand-edit.

### Why this is better

- **No backend assumption.** Full install can use Vulkan OR ROCm — user picks
  during TextGen's first-run prompt, not during our install.
- **ROCm tuning is opt-in.** The env vars only matter if actually using ROCm.
  Harmless if set but not using ROCm, but not forced on anyone.
- **Nightlies are opt-in.** Native gfx1151 wheels are better (native kernels,
  no ISA compat overhead, better GEMM via hipBLASLt fixes) but may lag behind
  the generic ROCm version. User's choice.
- **TextGen's update flow works.** `update_wizard_linux.sh` re-installs
  generic PyTorch. Our nightlies marker is cleared on template update, so
  the wrapper auto-reapplies native wheels on next launch.

### Remaining verification

- Empirically confirm the native gfx1151 wheels from `repo.amd.com` work
  correctly inside TextGen's Miniforge env (version compatibility with
  TextGen's pinned deps)
- Confirm `--no-deps --force-reinstall` correctly swaps torch without
  breaking the Miniforge env's dependency graph
