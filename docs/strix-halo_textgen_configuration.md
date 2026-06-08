# Strix Halo TextGen claims: cross-validation results

**Twelve of fifteen reference-doc claims hold up; three need updating.** Vulkan RADV's lead over ROCm is real on Strix Halo but narrower than "RADV always wins" — it is concentrated on **MoE token generation at llama.cpp ≥ b8460**. The biggest correction: your boot line still uses the **deprecated `amdgpu.gttsize`** parameter, and `HSA_ENABLE_SDMA=0` is now officially cargo-cult on a kernel-7.0 system. The ROCm portable build of TextGen no longer strictly requires `HSA_OVERRIDE_GFX_VERSION` because ROCm 7.2 ships native gfx1151 kernels and a `gfx11-generic` ISA fallback. Everything else — `--no-mmap`, BIOS-VRAM minimum, the 64 GB allocation cap on TheRock nightlies, the absence of an ik_llama.cpp Vulkan/ROCm portable, and the lack of TextGen-specific Strix Halo benchmarks — is confirmed. Below, each claim is graded with primary sources and the most relevant nuance.

## Vulkan RADV vs ROCm: confirmed for MoE TG, mixed elsewhere

**Claim 1 — PARTIALLY CONFIRMED.** The flip is real but narrower than the headline.

The two PRs that drive it are merged and dated: **PR #19625** (Vulkan scalar flash-attention refactor + Wave32 on AMD, **Feb 24 2026**) and **PR #20551** (Vulkan: use graphics queue on AMD, **Mar 15 2026**). Both ship in llama.cpp `b8460` (tagged Mar 21 2026) and are corroborated by an independent third-party — **Ollama issue #15601** (Apr 15 2026) measured ~56% throughput gap between Ollama's vendored b7437 and standalone b8765 on AMD Vulkan, attributing it to those exact PRs. Discussion #10879 reports Qwen3.5-35B-A3B Q4_K_M on Beelink GTR9 Pro (same Ryzen AI MAX+ 395) at **RADV 64.85 vs ROCm 54.67 t/s tg128 (+19%)** and a small RADV pp512 lead (1080 vs 1047, +3%).

**Where the simple "RADV beats ROCm" story breaks down:**
- **Dense models barely move (<2%)** because they are bandwidth-bound, not compute-bound. Llama 3.1 70B sees no meaningful flip.
- **ROCm still wins prompt processing on some workloads.** Hardware-Corner's gpt-oss-120b numbers show RADV pp512 climbing to 624 t/s with Mesa 25.3 but ROCm still leading at **752 t/s pp** with rocWMMA-FA + hipBLASLt. Token-gen there is roughly tied (49 vs 47 t/s).
- **AMDVLK can beat RADV on some quantizations.** visorcraft/strix-halo-llm-perf (Mar 3 2026) measured Q6_K_XL with AMDVLK at 38.65 t/s tg, ahead of both RADV (36.80) and ROCm.
- **ROCm prefill is being actively recovered.** llama.cpp issue #21284 (Mar 2026) identifies poor default tile sizes for gfx1151 and shows ~20% pp gains achievable on 122B MoE — so the picture may shift back partially.

**Bottom line:** for **MoE token generation at b8460+**, RADV is the recommended backend on gfx1151. For dense models or pp-heavy workloads, treat the choice as workload-dependent.

## Vulkan loader and Mesa: confirmed, with one caveat

**Claim 8 — CONFIRMED with caveat.** TextGen's portable Vulkan binary on a default Ubuntu 26.04 install will load **RADV via Mesa 26.0.3**. AMDVLK is not in Ubuntu's default repositories; it must be downloaded from GPUOpen-Drivers/AMDVLK as a `.deb`. With only RADV's `radeon_icd.x86_64.json` present, the Vulkan loader has nothing else to pick. **Caveat:** the portable build vendors a specific llama.cpp commit; if that commit predates Feb 24 / Mar 15 2026 it will not include the MoE-relevant Vulkan PRs — the same problem documented in Ollama #15601. For peak MoE performance, build llama.cpp from master or use the kyuz0 toolbox containers, which are rebuilt against llama.cpp master. **No Strix-Halo-specific TextGen issues** were found via search of oobabooga/textgen issues — absence is itself a finding.

**Claim 14 — CONFIRMED.** Ubuntu 26.04 ships **`mesa-vulkan-drivers 26.0.3-1ubuntu1`** (verified via ubuntuupdates.org's resolute-main package data and corroborated by Phoronix, OMG! Ubuntu, and 9to5Linux release coverage). RADV exposes **VK_KHR_cooperative_matrix on gfx11/gfx11.5** since Mesa 23.3, and gfx1151 bench logs show `matrix cores: KHR_coopmat` active. The largest recent step-change for gfx1151 prompt processing came in **Mesa 25.3** (Valve/Rhys Perry CU-mode and LDS optimizations: ~+20% pp on gpt-oss-120b). Mesa 26.0 inherits all of those uplifts, so a fresh Ubuntu 26.04 install needs no Kisak PPA or git Mesa for llama.cpp. One source (linuxcapable.com) claims 25.3.x ships in 26.04 — that source is wrong.

## ROCm environment variables: most are now cargo-cult

**Claim 3 — `HSA_ENABLE_SDMA=0` is now LARGELY CARGO-CULT.** AMD's `harkgill-amd` stated explicitly in TheRock Discussion #2845: "you shouldn't need the `HSA_ENABLE_SDMA=0` and `HSA_USE_SVM=0` with the latest 7.11 TheRock nightlies" and "you won't need to use `HSA_ENABLE_SDMA=0` anymore with this issue fixed" once you are on the OEM kernel 6.14.0-1018+ (or any kernel containing the SDMA/KFD fixes merged before 6.18.4). Ubuntu 26.04's kernel 7.0 is far past that boundary, so on your system the variable should be safely removable. Many community guides (Bkpaine, Proxmox 9.x passthrough, the smithery `strix-halo-setup` skill) still set it, but several of those are explicitly aimed at older stack combinations. **Test removing it; AMD asked that any regression be filed as a fresh issue.**

**Claim 4 — `HSA_OVERRIDE_GFX_VERSION` likely NOT NEEDED for the TextGen ROCm portable.** ROCm 7.2 ships **native gfx1151 kernels** in `/opt/rocm/lib/rocblas/library/Kernels.so-000-gfx1151.hsaco`, and `rocminfo` on a stock 7.2 install reports `ISA 1: amdgcn-amd-amdhsa--gfx1151` plus `ISA 2: amdgcn-amd-amdhsa--gfx11-generic` (verified on tinycomputers.io's Feb 2026 walkthrough). Working setups omit the override entirely. **If a loader still misbehaves**, set it to `11.5.1` (matches the actual ISA), not `11.5.0` or `11.0.0` — those are pre-7.2 hacks that worked only because gfx1100/gfx1150 kernels happened to be ABI-compatible. **Note:** Ollama still appears to require it on gfx1151 in some configurations (issue #14855), but TextGen's ROCm portable uses `torch-2.9.1+rocm7.2.0.lw.git7e1940d4` with the AMD-shipped gfx1151 kernels, so it should not.

**Claim 13 — CONFIRMED. ROCm 7.2.2 is the current production stable.** The rocm.docs.amd.com banner explicitly says "for production use, continue to use ROCm 7.2.2 documentation" (versions page last updated 2026-04-14). 7.2.0 introduced `gfx11-generic`, 7.2.1 added PyTorch 2.10 / JAX 0.8.2 but introduced a ROCTracer regression, **7.2.2 is a quality release that fixes only that ROCTracer regression** — **no gfx1151-specific user-space fixes** are listed across 7.2.0 → 7.2.1 → 7.2.2. The gfx1151 improvements live in **kernel + linux-firmware**, not user-space ROCm. Versions 7.9 / 7.10 / 7.11 / 7.12 are TheRock technology previews, not production.

## The two 64 GB bugs are distinct

**Claim 5 — PARTIALLY CONFIRMED.** There are **two related but separate issues** that the kyuz0 README and your reference doc may be conflating:

| Bug | Scope | Status (Apr 2026) |
|---|---|---|
| **TheRock #4645 — hard 64 GB single-allocation cap** | TheRock 7.11 nightlies only | Workaround: use stable ROCm 7.2.2 |
| **llama.cpp #15018 — slow weight loading past ~64 GB** | HIP backend on ROCm 6.4.2 / 7-beta | **Closed as `stale`** |

A third symptom — "cannot make a single allocation > 64 GB" — was reproduced by cdbb on Qwen3-Next-80B-A3B-Thinking on ROCm 7.1.1/7.2-era stack and **does not affect Vulkan**. For your TextGen portable on stable ROCm 7.2.2, the **hard cap should not apply**, but the loading-slowdown family of symptoms can still occur for >64 GB models — `--no-mmap` is the practical mitigation, which dovetails with claim 2.

## --no-mmap is still mandatory in April 2026

**Claim 2 — CONFIRMED, not yet fixed upstream.** The kyuz0 README warning was still live at indexing on April 10 2026. The root cause is **a llama.cpp/HIP-runtime interaction**, not a kernel bug:

- **llama.cpp #19745** root-causes it to HIP/HSA address-space exhaustion when llama.cpp's mmap and the HIP runtime both try to map the same model file on UMA, triggering page-fault loops on >100 GiB models. Reproduced on ROCm 6.4.2, 7.0 nightlies, and 7.2. The issue suggests `-dio` (direct I/O) is more effective than `--no-mmap` for very large models.
- **llama.cpp #18159** is a separate bug introduced by PR #17368 — UMA detection clamps available GPU memory to system `MemAvailable` and ignores TTM. PR #17537 fixed discrete GPUs but not the HIP path; the proposed `#if defined(__linux__) && !defined(GGML_USE_HIP)` patch is **not yet merged**.

**Applies to both backends.** kyuz0 recommends it universally; lhl's strix-halo-testing benchmarks all use `--mmap 0`. The recommendation is primarily for stability with large models / RPC, not just performance.

## BIOS VRAM: official AMD guidance says minimum

**Claim 6 — CONFIRMED for Linux/LLM.** AMD's official ROCm Strix Halo system optimization page (last updated 2026-02-20) states: **"AMD recommends keeping the dedicated VRAM reservation in BIOS small (for example 0.5 GB) and increasing the shared (TTM/GTT) limit instead."** The rationale is that physical memory is shared, so there is no perf distinction analogous to a discrete GPU. TheRock #3128's SD3 numbers (1 GB beat 4 GB by ~7–9%) generalize: the only counter-evidence is netstatz's Lemonade gpt-oss-120b notes (38–41 t/s GTT-loaded vs 40–45 t/s VRAM-loaded — small, not rigorous) and a Windows-specific allocator bug (ROCm #5940) where hipMalloc spills to shared once VRAM crosses ~32 GB. Neither contradicts the Linux guidance. **Stay at 0.5 GB.**

## Boot parameters: drop the deprecated one

**Claim 7 — PARTIALLY CONFIRMED.** Your math is right (`126976 MiB = 124 GiB`, `32505856 × 4 KiB = 124 GiB`, both reserve ~4 GiB for the OS), but **`amdgpu.gttsize` is officially deprecated** — kernel emits `amdgpu: [drm] Configuring gttsize via module parameter is deprecated, please use ttm.pages_limit` (ROCm issue #5595, kernel 6.14.14+). On in-tree amdgpu in kernel 7.0 you should drop it entirely.

The `iommu=pt` choice is more nuanced. lhl's strix-halo-testing benchmarks show `amd_iommu=off` gives **~6% faster memory reads, ~2% faster llama.cpp tg** versus `iommu=pt`, but breaks VFIO/RDMA passthrough. kyuz0 keeps `iommu=pt` for compatibility.

**Recommended modern boot line for 128 GB on kernel 7.0:**
```
iommu=pt ttm.pages_limit=32505856
```
Or use AMD's helper `amd-ttm --set 124` (ships in `amd-debug-tools` via pipx) to write `/etc/modprobe.d/ttm.conf` instead. Substitute `amd_iommu=off` for the small extra perf if you don't need IOMMU features.

## Kernel and amdgpu version: confirmed

**Claim 11 — CONFIRMED.** Ubuntu 26.04 LTS "Resolute Raccoon" was released **April 23 2026** with **Linux 7.0** as the GA generic stack (originally planned 6.20, bumped to 7.0 — confirmed via Canonical's release blog and ServeTheHome coverage). The required gfx1151 KFD-driver fixes (`gregkh/linux@7f26af7bf9b76c2c2a1a761aab5803e52be21eea` and `gregkh/linux@7445db6a7d5a0242d8214582b480600b266cba9e`) merged into Linux 6.18.4, and the gfx1151 1.5× VGPR-capacity patch landed in 6.18-rc6. Kernel 7.0 supersedes all of these. AMD's ROCm doc explicitly lists Ubuntu 26.04 alongside Fedora 43 and Arch as **"distributions [that] include the required fixes in their native packaging, independent of AMD pre-built binaries."** One operational caveat: avoid `linux-firmware-20251125` per kyuz0; verify your installed firmware is `20260110` or newer (Ubuntu 26.04 GA should be).

ROCm/Ubuntu compatibility matrix: ✅ for ROCm 7.2.1 and 7.11.0 (preview); **❌ for 7.10.0 and 7.9.0**. **Pair Ubuntu 26.04 with ROCm 7.2.2 or 7.11.0+.**

## Alternative engines: ExLlamaV3 viable only via source build; ik_llama.cpp portable is CUDA/CPU only

**Claim 9 — PARTIALLY CONFIRMED.** AOTriton issue #5404 is **still open** as of April 2026 (status: assessed). However, AOTriton 0.10 Beta did add **experimental gfx1151 support** via PR #91 — the problem is that AMD's official `rocm/pytorch` Docker images don't yet bundle that AOTriton build for gfx1151. ExLlamaV3 v0.0.29 (April 12 2026) ships **only CUDA wheels**; the README maintains its legacy "ROCm theoretically supported, no AMD devices to test" stance. Compounding factors: ROCm 7.2 on gfx1151 still has open page-fault and hang bugs (#5890, #5991, #6027, #5824). **Practically: ExLlamaV3 on Strix Halo in April 2026 is build-from-source territory with degraded SDPA/FA performance.** Not recommended for production use.

**Claim 10 — CONFIRMED.** TextGen v4.5.2 release page (Apr 15 2026) has ik_llama.cpp portables only for **CUDA 12.4, CUDA 13.1, and CPU** — no Vulkan, no ROCm. Upstream ikawrakow/ik_llama.cpp README is explicit: *"The only fully functional and performant compute backends are CPU (AVX2 or better, ARM_NEON or better) and CUDA (Turing or newer). Please do not enter issues related to ROCm, Vulkan, Metal..."* Discussion #562 confirms Vulkan source-builds work but lag mainline; ROCm/HIP source builds are broken. **To use ik_llama.cpp on Strix Halo:** either run TextGen's ik portable in **CPU mode** (where ik genuinely shines on MoE thanks to its quants — your 16 Zen5 cores with AVX2 are not a bad target) or build from source with `-DGGML_VULKAN=ON` and accept the perf gap versus mainline. For GPU offload, fall back to mainline llama.cpp.

## TextGen-specific issues and benchmarks

**Claim 12 — UNCERTAIN/PARTIAL.** No open TextGen issue explicitly names gfx1151, Strix Halo, RDNA 3.5, or Ryzen AI MAX as a TextGen-side bug. The closest hits are **issue #7379** (Jan 31 2026, open: user asks how to install TextGen with Vulkan on Linux because the one-click installer offers ROCm but not Vulkan) and **discussion #7375** (Jan 21 2026: ROCm 7.2 + Transformers + SDPA confirmed working on Windows, but documents an APU+dGPU enumeration bug filed to AMD as #5871/#5909). All the underlying ROCm-on-gfx1151 issues — memory faults (#5824, #5890), page faults under matmul (#5991), llama-server hang at tensor finalization (#6027), low-power-clock stuck states (#5750) — propagate up into TextGen behavior even though they aren't filed there. **Net effect:** the TextGen ROCm portable can work on gfx1151 with the right kernel/firmware combo, but you inherit all the upstream ROCm stability bugs. Vulkan path has fewer of these.

**Claim 15 — CONFIRMED.** No TextGen-specific Strix Halo benchmarks were found in r/LocalLLaMA, Framework Community, Level1Techs, Phoronix, or HuggingFace forums (Feb–Apr 2026). Every public Strix Halo benchmark (lhl/strix-halo-testing, kyuz0.github.io/amd-strix-halo-toolboxes, hogeheer499 strix-halo-guide, llama.cpp #21284) uses raw `llama-bench` or `llama-server`. **However, this is less of a gap than it sounds:** TextGen v4.x's llama.cpp loader is now a thin wrapper that **spawns the upstream `llama-server` binary from `oobabooga/llama-cpp-binaries` and talks to it over its OpenAI HTTP API**. Performance equals upstream llama-server; the Gradio UI only adds a small render overhead in the chat tab, and `--api`/`--nowebui` mode bypasses Gradio entirely. The v4.3 changelog claims their Gradio fork saves ~50 ms per UI event. Practically, **published `llama-bench` / `llama-server` numbers are a tight upper bound for TextGen's API mode** on the same model and flags.

## Net changes to your reference doc

The cleanest concrete edits, ordered by impact:

1. **Drop `HSA_ENABLE_SDMA=0`** on kernel 7.0. AMD says it's unnecessary; test removal and only re-add on regression.
2. **Drop `amdgpu.gttsize=126976`** from your boot line — it's deprecated. Keep `ttm.pages_limit=32505856`.
3. **Make `HSA_OVERRIDE_GFX_VERSION` conditional** rather than default. Try unset first; if needed, use `11.5.1` (not `11.5.0` or `11.0.0`).
4. **Reframe claim 1 as "MoE token-generation flip at b8460+"** rather than a blanket RADV-beats-ROCm statement. Note that ROCm still leads pp on some workloads (gpt-oss-120b) and AMDVLK can beat RADV on Q6_K_XL.
5. **Separate the two 64 GB bugs**: TheRock nightlies hard cap (#4645) vs. closed-stale llama.cpp slow loading (#15018). Stable ROCm 7.2.2 sidesteps the hard cap.
6. **Note that the bundled llama.cpp commit in TextGen portable Vulkan may predate b8460**, so for MoE-TG performance, kyuz0 toolbox containers (or building from llama.cpp master) is the recommended path on Strix Halo even though the portable "works."
7. **Confirm `--no-mmap`, BIOS minimum, kernel-7.0 sufficiency, ROCm 7.2.2 as production, Mesa 26.0.3 with coopmat, and the absence of a Vulkan/ROCm ik_llama.cpp portable** as still accurate.

## Source-quality flags

Two findings rest on slightly weaker evidence and deserve flagging in your reference doc. The hogeheer499-commits/strix-halo-guide repo is a single user's curated benchmark set; its absolute numbers should be treated as one data point, not an industry baseline — the underlying PRs (#19625, #20551) and Ollama issue #15601's third-party corroboration are the durable evidence. TheRock issue #4645 could not be fetched directly during research (GitHub permissioning); its existence and the kyuz0 README's reference to it are confirmed, but its current open/closed status is not directly verified — the strong circumstantial evidence (kyuz0 dropped the explicit warning text from the main README between snapshots, and ROCm 7.2.2 stable is now the recommended path) suggests it remains specific to TheRock nightlies rather than the AMD-stable line.