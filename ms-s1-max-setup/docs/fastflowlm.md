# FastFlowLM — NPU runtime reference

FastFlowLM is the runtime that provides NPU acceleration for AI inference on
the Ryzen AI Max+ 395 "Strix Halo". Lemonade Server uses it for its hybrid
GPU+NPU inference path; without FastFlowLM, Lemonade still works but runs
GPU-only and leaves the NPU idle.

This document is reference material. The `ms-s1-max-setup` tool does not
install FastFlowLM — its install steps, driver stack, and firmware
requirements sit outside what the tool can verify end-to-end as of this
writing.

## What it is

- User-space NPU runtime targeting AMD's XDNA NPU (present on Ryzen AI Max+
  and related parts).
- Used by Lemonade Server as the NPU backend in its hybrid inference mode —
  small layers run on the NPU while large layers run on the GPU.
- Ships proprietary NPU kernels. **Free to use under $10M annual revenue**
  per the maintainer's license terms — check the FastFlowLM project page
  for current licensing.

## Requirements

FastFlowLM is picky about the surrounding kernel and firmware stack:

| Component | Requirement |
|---|---|
| Kernel | **≥ 7.0** (Ubuntu 26.04 LTS ships this out of the box) |
| NPU driver | **AMDXDNA** — in-tree from kernel 7.0 onward (no DKMS / no out-of-tree build) |
| linux-firmware | **≥ 20260221** (the NPU microcode that matches the in-tree driver) |
| IOMMU | Must be **enabled** — this is why the setup tool no longer writes `amd_iommu=off` to GRUB |

If any of those are missing, FastFlowLM will either refuse to load or
silently fall back in ways that make NPU "work" on paper but not in
practice. Get the whole stack aligned before trying to diagnose runtime
failures.

## Relationship to Lemonade

- **Lemonade without FastFlowLM**: GPU-only inference. Still useful — the
  Strix Halo iGPU is fast — but leaves a chunk of on-package silicon idle.
- **Lemonade with FastFlowLM**: hybrid GPU+NPU inference. Better latency
  on small-batch generation; more headroom to keep GPU free for other
  workloads.

Lemonade auto-detects FastFlowLM at startup. You don't need to "wire them
together" — install Lemonade first, install FastFlowLM second (in either
order, actually), restart the Lemonade service, and it picks up the NPU
path.

## Install order on a fresh MS-S1 MAX

1. **Get the base stack right first.** Either upgrade to Ubuntu 26.04 LTS
   (`sudo do-release-upgrade` once it's released) or confirm you're on a
   kernel ≥ 7.0 with linux-firmware ≥ 20260221. The setup tool's Host →
   Kernel Parameters readings will show you where you are.
2. **Install Lemonade Server** via this tool's Services menu.
3. **Install FastFlowLM separately.** Follow the upstream project's
   instructions — the setup tool does not package it because the install
   method, kernel/firmware matrix, and license flow are all moving
   targets at the time of writing.
4. **Restart the Lemonade systemd unit** so it re-scans for NPU backends:
   `sudo systemctl restart lemonade-server`

## Why we don't automate this (yet)

- Upstream install instructions are still in flux.
- License acceptance isn't a simple accept-a-click-through — commercial
  users over the revenue threshold have a different path.
- The kernel/firmware matrix means the "right" install depends on which
  Ubuntu release you're on *today* and which you'll be on in a few weeks.

When upstream lands a stable install surface and the kernel/firmware
prerequisites are universal on supported Ubuntu releases, this would
become a candidate for a proper service template. Until then: this page
is the pointer, and Lemonade's post-install notes link here.

## Pointers

- FastFlowLM project page (check for current install + license terms).
- Ubuntu 26.04 LTS release notes — confirms kernel version and AMDXDNA status.
- `linux-firmware` Debian package — check your installed version with
  `dpkg-query -W -f='${Version}' linux-firmware`.
