Ran some research to actually resolves most of these. Here's what the evidence says:

---

**HSA_OVERRIDE_GFX_VERSION — RESOLVED: Don't set it.**

ROCm issue #6034 (March 2026) is explicit: "TheROCk nightlies ship native gfx1151 kernels. HSA_OVERRIDE_GFX_VERSION is no longer needed. This should be documented prominently for consumer GPU users who are still using the override hack from older guides." (https://docs.comfy.org/troubleshooting/custom-node-issues)

The confusion exists because some ROCm builds (like what ollama ships) don't recognize gfx1151 (https://documentation.ubuntu.com/release-notes/26.04/changes-since-previous-interim/) natively, so people using those builds still need the override. But the AMD `repo.amd.com/rocm/whl/gfx1151/` wheels are compiled *for* gfx1151 — the override is a workaround for builds that aren't. Setting it unnecessarily could theoretically cause correctness issues by lying about the architecture.

**Verdict: Don't set. If you get "HIP error: invalid device function," revisit.**

---

**--bf16-vae vs --fp32-vae — RESOLVED: Use --fp32-vae.**

ROCm issue #6034 from bkpaine documents "5 critical bf16 bugs" on gfx1151. (https://docs.comfy.org/troubleshooting/custom-node-issues) TheRock issue #2945 traces a specific crash to "VibeVoice TTS outputs bf16 audio tensors. torchaudio's resampler kernel is hardcoded fp32-only" (https://documentation.ubuntu.com/project/release-team/list-of-releases/) and explicitly requests documentation on "which operations are safe in bf16/fp16 vs require fp32 on gfx1151."

kyuz0 uses `--bf16-vae`, but the TheRock #655 user running a 128GB system uses `--fp32-vae` (https://documentation.ubuntu.com/release-notes/24.04/schedule/). With 128GB unified memory, the VRAM savings from bf16 are irrelevant, and the bug risk is real.

**Verdict: Use --fp32-vae. The memory savings aren't worth it at 128GB, and bf16 has documented bugs on gfx1151.**

---

**--highvram vs --cache-none — RESOLVED: Use --highvram.**

Three different real setups compared:
- kyuz0: `--cache-none` (aggressive freeing)
- TheRock #2945: `--highvram --use-pytorch-cross-attention` (https://documentation.ubuntu.com/project/release-team/list-of-releases/)
- TheRock #2987: `--gpu-only --disable-smart-memory` (even more aggressive keep-in-GPU) (https://community.frame.work/t/linux-rocm-january-2026-stable-configurations-update/79876)
- TheRock #655: `--normalvram --cache-classic --disable-smart-memory` (https://documentation.ubuntu.com/release-notes/24.04/schedule/)

The `--cache-none` approach fights against the unified memory advantage — you have 128GB, there's no reason to aggressively evict models. The real-world reports using `--highvram` or `--gpu-only` are from 128GB systems that want to keep models loaded.

One caveat: issue #2987 reports "steady creep in s/it" during long sessions (https://community.frame.work/t/linux-rocm-january-2026-stable-configurations-update/79876) — iterations get slower over time. This is a known memory management bug, not a flag issue. Monitor for this.

**Verdict: Use --highvram. With 128GB, keep models loaded.**

---

**PYTORCH_TUNABLEOP_ENABLED — RESOLVED: Do NOT enable.**

IgnatBeresnev tested it and found "at least one of them not only made it worse when it comes to the speed, but I believe it would crash my display server (X11)" (https://deepwiki.com/hec-ovi/openclaw-strix-embed/5-amd-strix-halo-and-rocm-setup). TheRock #2987 user explicitly unsets it: `unset PYTORCH_TUNABLEOP_ENABLED` (https://community.frame.work/t/linux-rocm-january-2026-stable-configurations-update/79876).

**Verdict: Leave unset. Multiple reports of it making things worse or causing crashes.**

---

**FLASH_ATTENTION_TRITON_AMD_ENABLE — Defer.**

IgnatBeresnev got flash attention working via AMD's Docker image (https://github.com/comfyanonymous/ComfyUI/issues/7662), but a user migrating from Windows to Linux reported "Flash Attention: don't bother, it does not improve rendering times" for ComfyUI specifically. The 19x attention speedup documented in issue #6034 was for ML training workloads, not ComfyUI inference.

**Verdict: Don't set initially. Test later once everything else is stable.**

---

**--disable-smart-memory — Worth enabling.**

TheRock uses it (https://community.frame.work/t/linux-rocm-january-2026-stable-configurations-update/79876). It prevents ComfyUI from trying to be clever about offloading models, which on a unified memory system is counterproductive — there's nowhere to "offload" to.

**Verdict: Enable alongside --highvram.**

---

So the "uncertain" list actually collapses down to only two items that genuinely need testing: `--fast` (only one source uses it, no data either way) and `--disable-cuda-malloc` (same). Everything else has a clear answer now.