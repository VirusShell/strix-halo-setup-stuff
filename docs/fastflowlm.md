# FastFlowLM — NPU runtime reference

FastFlowLM is the runtime that provides NPU acceleration for AI inference on
the Ryzen AI Max+ 395 "Strix Halo". Lemonade Server uses it for its hybrid
GPU+NPU inference path; without FastFlowLM, Lemonade still works but runs
GPU-only and leaves the NPU idle.

## What it is

- User-space NPU runtime targeting AMD's XDNA **2** NPU (present on Ryzen AI
  Max+ / Strix Halo, Strix Point, Kraken, Gorgon Point). XDNA 1 (Ryzen AI
  7000/8000/200-series) is **not** supported.
- Used by Lemonade Server as the NPU backend in its hybrid inference mode —
  prompt prefill runs on the NPU while token decode runs on the GPU.
- Ships proprietary NPU kernels. **Free to use for non-commercial purposes
  and for commercial use under $10M annual revenue** per `LICENSE_BINARY.txt`.
  Attribution required. No interactive license acceptance — installing the
  package constitutes acceptance.

## Requirements

| Component | Requirement | Notes |
|---|---|---|
| Kernel | **≥ 7.0** (in-tree `amdxdna`) OR **6.17–6.19** with `amdxdna-dkms` | Ubuntu 26.04 LTS ships 7.0 out of the box |
| NPU driver | **AMDXDNA** — in-tree from kernel 7.0; `amdxdna-dkms` for older kernels | DKMS backport: `sudo apt install amdxdna-dkms` from `ppa:lemonade-team/stable` |
| NPU firmware | **≥ 1.1.0.0** | Check: `cat /sys/bus/pci/drivers/amdxdna/*/fw_version` |
| linux-firmware | **≥ 20260221** | NPU microcode matching the in-tree driver |
| IOMMU | Must be **enabled** | `amd_iommu=off` or `iommu=off` breaks NPU — the setup tool's IOMMU audit flags this |
| Memlock | **unlimited** (soft + hard) | Lemonade's systemd unit sets this automatically; standalone usage needs `/etc/security/limits.conf` |
| Runtime lib | `libxrt-npu2` | .deb dependency, from `ppa:lemonade-team/stable` |

## Installation

FastFlowLM is installable via **Services → AI / Inference → FastFlowLM** in
this tool. The template handles the PPA, .deb download from GitHub releases,
and optionally sets memlock limits.

Manual install (Ubuntu 26.04):

```bash
# 1. Ensure the PPA is present (already added if Lemonade is installed)
sudo add-apt-repository -y ppa:lemonade-team/stable
sudo apt-get update

# 2. Download and install the .deb
curl -fSL -o /tmp/fastflowlm.deb \
  https://github.com/FastFlowLM/FastFlowLM/releases/download/v0.9.39/fastflowlm_0.9.39_ubuntu26.04_amd64.deb
sudo apt install -y /tmp/fastflowlm.deb
```

For **pre-7.0 kernels** (Ubuntu 24.04/25.10), also install the DKMS driver:

```bash
sudo apt install -y amdxdna-dkms libxrt-npu2
sudo reboot
```

## Verification

```bash
# Validate NPU stack: kernel, /dev/accel/accel0, firmware, memlock
flm validate

# Check NPU driver is loaded
lsmod | grep amdxdna

# Check firmware version
cat /sys/bus/pci/drivers/amdxdna/*/fw_version

# List available FLM models
flm list
```

## Relationship to Lemonade

- **Lemonade without FastFlowLM**: GPU-only inference. Still useful — the
  Strix Halo iGPU is fast — but leaves a chunk of on-package silicon idle.
- **Lemonade with FastFlowLM**: hybrid GPU+NPU inference. NPU handles prompt
  prefill, GPU handles token decode. More headroom to keep GPU free for other
  workloads.

**Integration surface**: Lemonade finds `flm` on PATH automatically — no
configuration needed. It spawns `flm serve` as a subprocess and communicates
via HTTP on localhost. Health checks use the `/api/tags` endpoint.

FastFlowLM supports **3 concurrent NPU model slots** (1 LLM + 1 embedding +
1 ASR), unlike other NPU backends which are mutually exclusive.

**After installing FastFlowLM**, restart Lemonade so it re-scans for backends:

```bash
sudo systemctl restart lemonade-server
```

**Verify from the Lemonade side**:

```bash
# Should list flm:npu as available
lemonade backends

# Health check
curl http://localhost:13305/internal/health
```

**Optional FLM-specific config** (rarely needed):

```bash
lemonade config set flm.args="--some-flag"
```

## Install order on a fresh MS-S1 MAX

1. **Get the base stack right first.** Ubuntu 26.04 LTS is recommended —
   ships kernel 7.0 with in-tree AMDXDNA and matching linux-firmware. The
   setup tool's Host → Kernel Parameters readings show your current state.
2. **Install Lemonade Server** via Services menu.
3. **Install FastFlowLM** via Services menu.
4. **Restart Lemonade** to pick up the NPU backend:
   `sudo systemctl restart lemonade-server`
5. **Validate**: `flm validate` and `lemonade backends`.

## Known issues

| Issue | Detail |
|---|---|
| systemd can't see XRT libs | On DKMS setups, `/opt/xilinx/xrt/setup.sh` isn't sourced by systemd. May need `EnvironmentFile` in the unit. |
| NPU backend mutual exclusivity | `flm`, `ryzenai-llm`, and `whispercpp` NPU backends are mutually exclusive at the Lemonade level — but within FLM, 3 concurrent slots exist. |
| Model naming | API requests must use the FLM checkpoint name (e.g. `gemma3:4b`). Lemonade transforms this before proxying. |

## Pointers

- [FastFlowLM GitHub](https://github.com/FastFlowLM/FastFlowLM) — releases,
  install docs, license terms.
- [Lemonade FLM Linux guide](https://lemonade-server.ai/flm_npu_linux.html) —
  upstream integration docs.
- [DKMS backport](https://github.com/lemonade-sdk/amdxdna-dkms) — NPU driver
  for pre-7.0 kernels.
- `linux-firmware` version check:
  `dpkg-query -W -f='${Version}' linux-firmware`
