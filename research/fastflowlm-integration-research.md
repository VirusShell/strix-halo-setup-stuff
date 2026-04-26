# FastFlowLM + Lemonade Integration Research

Researched: 2026-04-25

## Sources

| Source | URL | Type |
|--------|-----|------|
| FastFlowLM GitHub | https://github.com/FastFlowLM/FastFlowLM | Repo |
| FastFlowLM releases | https://github.com/FastFlowLM/FastFlowLM/releases | Releases |
| FastFlowLM debian/control | (in-repo: `debian/control`, `debian/rules`) | Packaging |
| FastFlowLM LICENSE_BINARY.txt | https://github.com/FastFlowLM/FastFlowLM/blob/main/LICENSE_BINARY.txt | License |
| FastFlowLM linux-getting-started.md | https://github.com/FastFlowLM/FastFlowLM/blob/main/docs/linux-getting-started.md | Docs |
| Lemonade GitHub | https://github.com/lemonade-sdk/lemonade/ | Repo |
| Lemonade FLM Linux guide | https://lemonade-server.ai/flm_npu_linux.html | Docs |
| Lemonade configuration docs | https://github.com/lemonade-sdk/lemonade/blob/main/docs/server/configuration.md | Docs |
| DeepWiki: FastFlowLM Backend | https://deepwiki.com/lemonade-sdk/lemonade/6.3-fastflowlm-backend | Analysis |
| DKMS backport repo | https://github.com/lemonade-sdk/amdxdna-dkms | Repo |
| Lemonade FAQ | https://lemonade-server.ai/docs/faq/ | Docs |
| AMD Ryzen AI article | https://www.amd.com/en/developer/resources/technical-articles/unlocking-a-wave-of-llm-apps-on-ryzen-ai-through-lemonade-server.html | Article |

---

## 1. FastFlowLM package contents (from .deb)

Confirmed from `debian/control` and `debian/rules`:

| Component | Location | Notes |
|-----------|----------|-------|
| `flm` binary | `/opt/fastflowlm/bin/flm` | Main runtime (~17-25 MB) |
| Symlink on PATH | `/usr/bin/flm -> /opt/fastflowlm/bin/flm` | Makes `flm` CLI available system-wide |
| Runtime libs | `/opt/fastflowlm/` | cmake install output |

**Not included**: no systemd units, no Python modules, no config files, no
shared libraries in standard lib paths. Models are downloaded on-demand from
HuggingFace. User config goes to `~/.config/flm/` at runtime.

**Runtime dependency** (debian/control `Depends:`): `libxrt-npu2` (from
`ppa:lemonade-team/stable`).

---

## 2. License

Dual license model:

| Component | License | File |
|-----------|---------|------|
| CLI, orchestration code, utilities | MIT License | `LICENSE_RUNTIME.txt` |
| NPU-accelerated binary kernels | Proprietary (patent-pending) | `LICENSE_BINARY.txt` |

Proprietary binary terms (LICENSE_BINARY.txt, Version 2.0, 2025-11):
- Free for non-commercial, research, academic, personal use.
- Free for commercial use if annual gross revenue <= USD 10 million.
- Above $10M: must obtain commercial license from info@fastflowlm.com.
- No reverse engineering, decompilation, or redistribution of binaries.
- Governed by Delaware law.

**Acceptance mechanism**: "By installing, copying, or using the binary
components... you agree to be bound by the terms." There is **no interactive
acceptance step** — installing the .deb constitutes acceptance.

**Attribution required**: "Please acknowledge FastFlowLM in your
README/project page (or product)."

---

## 3. Release asset naming and versions

**Pattern**: `fastflowlm_{version}_ubuntu{ubuntu_version}_amd64.deb`

**Latest**: v0.9.39 (published 2026-04-15)

Confirmed variants in v0.9.39:

| Filename | Size |
|----------|------|
| `fastflowlm_0.9.39_ubuntu24.04_amd64.deb` | 24.1 MB |
| `fastflowlm_0.9.39_ubuntu25.10_amd64.deb` | 25.1 MB |
| `fastflowlm_0.9.39_ubuntu26.04_amd64.deb` | 25.0 MB |
| `fastflowlm_0.9.39_debian13_amd64.deb` | 33.8 MB |

History: Linux .deb support started at v0.9.35. Debian 13 variant added at
v0.9.37.

---

## 4. Post-install requirements

**Memlock limits** — must be unlimited for NPU operation:

```bash
ulimit -l  # check current value

# If not unlimited, add to /etc/security/limits.conf:
# *    soft    memlock    unlimited
# *    hard    memlock    unlimited
# Reboot required after changing.
```

Lemonade's systemd unit sets `LimitMEMLOCK=infinity` for its own processes,
so this is only needed for standalone `flm` usage.

**Validation**: `flm validate` checks kernel version, `/dev/accel/accel0`
device, firmware version (>= 1.1.0.0), and memlock status.

**Model storage**: `FLM_MODEL_PATH` env var customizes location (default:
`~/.config/flm/`). First model run requires internet for HuggingFace
download.

---

## 5. System requirements

| Dependency | Requirement | Notes |
|------------|-------------|-------|
| Hardware | AMD XDNA **2** NPU | Strix Halo, Strix Point, Kraken, Gorgon Point. XDNA 1 NOT supported. |
| Kernel | 7.0+ (in-tree amdxdna) OR 6.17-6.19 with `amdxdna-dkms` | Ubuntu 26.04 ships 7.0 |
| NPU firmware | >= 1.1.0.0 | `cat /sys/bus/pci/drivers/amdxdna/*/fw_version` |
| linux-firmware | >= 20260221 | For NPU microcode |
| IOMMU | Enabled | `amd_iommu=off` kills NPU |
| Memlock | unlimited | systemd unit covers Lemonade; manual for standalone |

---

## 6. Lemonade integration surface

**Discovery**: Lemonade calls `flm --version` by searching system PATH. No
shared library loading, no env var, no config file path.

**Communication**: Lemonade spawns `flm serve <model>` as a subprocess,
communicates via HTTP REST API on localhost. Health checks use `/api/tags`.

**NPU model slots**: 3 concurrent (1 LLM + 1 embedding + 1 ASR) — unique to
FLM; other NPU backends are mutually exclusive.

**Configuration**:
- No config needed for basic integration — `flm` on PATH is sufficient.
- Optional: `lemonade config set flm.args="..."` for custom `flm serve` flags.
- Config file: `/var/lib/lemonade/.cache/lemonade/config.json` (systemd) or
  `~/.cache/lemonade/config.json` (standalone).

**Key Lemonade source files**:
- `src/cpp/server/backends/fastflowlm_server.cpp` — process spawning, API forwarding
- `src/cpp/resources/backend_versions.json` — minimum FLM version requirements
- `src/cpp/resources/server_models.json` — model metadata and `flm_args`
- `router.cpp` — NPU exclusivity enforcement

**Restart required**: Yes, after installing FLM. Lemonade scans for backends
at startup only — no hot-detection.

**"Hybrid" mode clarification**: NPU handles prompt prefill, GPU handles token
decode. Not true split-model execution.

---

## 7. Verification commands

| Check | Command | Expected |
|-------|---------|----------|
| FLM stack health | `flm validate` | Shows kernel, NPU device, FW version, memlock |
| NPU driver | `lsmod \| grep amdxdna` | `amdxdna` module present |
| NPU firmware | `cat /sys/bus/pci/drivers/amdxdna/*/fw_version` | >= 1.1.0.0 |
| Lemonade status | `lemonade status` | Server reachable |
| Available backends | `lemonade backends` | Lists `flm:npu` |
| Health endpoint | `curl http://localhost:13305/api/v1/health` | Healthy |
| Internal health | `curl http://localhost:13305/internal/health` | Backend details |
| FLM models | `flm list` | Available models |

---

## 8. Install on Ubuntu 26.04 (recommended)

```bash
# 1. PPA (if not already added via Lemonade)
sudo add-apt-repository ppa:lemonade-team/stable
sudo apt update

# 2. Download and install FLM
curl -fSL -o /tmp/fastflowlm.deb \
  https://github.com/FastFlowLM/FastFlowLM/releases/download/v0.9.39/fastflowlm_0.9.39_ubuntu26.04_amd64.deb
sudo apt install ./fastflowlm.deb

# 3. Restart Lemonade
sudo systemctl restart lemonade-server
```

## 9. Install on pre-7.0 kernels (Ubuntu 24.04/25.10)

```bash
# 1. NPU driver (DKMS backport)
sudo add-apt-repository ppa:lemonade-team/stable
sudo apt update
sudo apt install libxrt-npu2 amdxdna-dkms
sudo reboot

# 2. FLM (use matching ubuntu version in filename)
sudo apt install ./fastflowlm_0.9.39_ubuntu24.04_amd64.deb

# 3. Restart Lemonade
sudo systemctl restart lemonade-server
```

---

## 10. Known issues

| Issue | Detail | Source |
|-------|--------|--------|
| systemd can't see XRT libs | On DKMS setups, `/opt/xilinx/xrt/setup.sh` isn't sourced by systemd. Fix: add `EnvironmentFile` or `ExecStartPre` to unit. | GitHub #1358 |
| `flm` not on PATH | Linux requires manual install; no auto-download like Windows. | DeepWiki |
| XDNA1 unsupported | Ryzen AI 7000/8000/200-series have XDNA1 — FLM won't work. | Lemonade docs |
| NPU backend exclusivity | `flm`, `ryzenai-llm`, and `whispercpp` are mutually exclusive at Lemonade level. Within FLM: 3 concurrent slots. | DeepWiki |
| FLM model naming | API requests must use the checkpoint name (e.g. `gemma3:4b`). Lemonade transforms before proxying. | DeepWiki |

---

## 11. Current versions

| Component | Version | Date |
|-----------|---------|------|
| FastFlowLM | v0.9.39 | 2026-04-15 |
| Lemonade Server | v10.2.0 | 2025-04-08 |
