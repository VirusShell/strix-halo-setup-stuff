---
title: "TextGen (oobabooga) — Installer Architecture & gfx1151 Integration Strategy"
domain: self-hosted-ai-interfaces
created: 2026-04-30
last-verified: 2026-04-30
verified-against: "text-generation-webui main branch (2026-04-30), one_click.py TORCH_VERSION=2.9.1, PYTHON_VERSION=3.13, repo.amd.com/rocm/whl/gfx1151/ index"
sources:
  - type: source-code
    target: "github.com/oobabooga/text-generation-webui/blob/main/one_click.py — installer logic, PyTorch URL hardcoding, update mechanism"
  - type: source-code
    target: "github.com/oobabooga/text-generation-webui/blob/main/start_linux.sh — Miniforge bootstrap, conda env creation"
  - type: source-code
    target: "github.com/oobabooga/text-generation-webui/blob/main/requirements/full/requirements_amd.txt — AMD dependency list"
  - type: source-code
    target: "github.com/oobabooga/text-generation-webui/blob/main/requirements/full/requirements_nowheels.txt — base deps without binary wheels"
  - type: source-code
    target: "github.com/oobabooga/text-generation-webui/blob/main/server.py — relative path usage (user_data/models)"
  - type: empirical
    target: "FileNotFoundError on gfx1151 install — cwd mismatch between run_amd_gpu.sh and server.py expectations"
  - type: empirical
    target: "TypeError: dark_theme kwarg — Gradio version mismatch on Windows install caused by stock Gradio vs oobabooga's custom fork"
confidence: [source-code, empirical]
volatility: volatile
applicability: >
  Applies to all decisions about how ms-s1-max-setup installs, launches, and
  updates TextGen on gfx1151. The official installer hardcodes PyTorch sources
  that do not support gfx1151, so we must bypass it — but doing so makes us
  responsible for dependency lifecycle. Every template change to textgen.toml
  should be evaluated against this document's findings.
keywords:
  - "ident:one_click.py"
  - "ident:start_linux.sh"
  - "ident:requirements_amd.txt"
  - "ident:requirements_nowheels.txt"
  - "ident:torchao"
  - "topic:installer bypass"
  - "topic:dependency management"
  - "topic:gfx1151 PyTorch"
  - "topic:custom Gradio fork"
  - "meta:integration-strategy"
  - "domain:textgen"
lifecycle: active
revalidation-triggers:
  - "TextGen bumps TORCH_VERSION in one_click.py"
  - "TextGen changes requirements file structure"
  - "torchao becomes a hard import in TextGen code"
  - "AMD gfx1151 wheel index adds or removes torch versions"
  - "TextGen switches from conda to another env manager"
---

## Why We Bypass the Official Installer

TextGen's `one_click.py` hardcodes the PyTorch wheel URL to generic ROCm 7.2
from `repo.radeon.com`. There is no env var, flag, or config to override this.
The gfx1151 APU requires wheels built specifically for its architecture, available
at `repo.amd.com/rocm/whl/gfx1151/`. The official installer cannot target this
index, so we create our own venv and manage dependencies manually.

---

## Official Installer Architecture

### Boot sequence (`start_linux.sh`)

1. Sets `PYTHONNOUSERSITE=1`, unsets `PYTHONPATH`/`PYTHONHOME`
2. Downloads Miniforge (pinned v26.1.0-0) if missing
3. Creates conda env at `./installer_files/env` with Python 3.13
4. Sets `CUDA_PATH` and `CUDA_HOME` to the conda env path
5. Activates conda env, then runs `python one_click.py $@`

**Key point:** The official env is **conda**, not pip venv. Our template uses a
pip venv via `uv`, which is fundamentally different — conda-specific steps
(e.g., `libstdcxx-ng` install) don't apply to our setup.

### First install (`install_webui()`)

1. Gets GPU choice (interactive prompt, or `GPU_CHOICE` env var, or `.installer_state.json`)
2. Maps `"B"` → `"AMD"`
3. Installs ninja + git via conda
4. Calls `get_pytorch_install_command("AMD")` → installs torch from hardcoded URL:
   `https://repo.radeon.com/rocm/manylinux/rocm-rel-7.2/torch-2.9.1%2Brocm7.2.0.lw.git7e1940d4-cp313-cp313-linux_x86_64.whl`
   with `--find-links` pointing to the same repo for transitive deps
5. Calls `update_requirements(initial_installation=True, pull=False)`:
   - Skips git pull
   - Skips `update_pytorch_and_python()` (only runs on updates, not first install)
   - Runs `pip install -r requirements_amd.txt --upgrade`
   - Saves state with commit hash and installed wheel lines

### Update flow (`update_requirements(initial_installation=False)`)

1. Hashes critical files (`start_linux.sh`, `one_click.py`, etc.) before pull
2. Runs `git pull --autostash`
3. If installer files changed during pull, exits with "run the script again"
4. Compares `.whl` lines before/after pull to detect wheel changes
5. **Calls `update_pytorch_and_python()`** — this is the clobber point where it
   force-installs generic ROCm 7.2 torch via `pip install --upgrade`
6. Calls `clean_outdated_pytorch_cuda_dependencies()` — uninstalls packages with
   version strings matching `rocm6`, `torch2.4`, `torch2.6`, `torch2.7`, etc.
7. Creates `temp_requirements.txt`, filtering out unchanged wheel lines
8. Runs `pip install -r temp_requirements.txt --upgrade`
9. Saves state

### Env vars respected by installer

| Variable | Effect |
|----------|--------|
| `GPU_CHOICE` | Skips interactive GPU prompt. `A`=NVIDIA, `B`=AMD, `C`=Apple, `D`=Intel, `N`=CPU |
| `INSTALL_EXTENSIONS` | If `yes/true/1`, installs extension requirements |
| `LAUNCH_AFTER_INSTALL` | If `no/false/0`, exits after install without launching |

**Not available (would be needed but don't exist):**
`TORCH_INDEX_URL`, `TORCH_WHEEL_URL`, `SKIP_PYTORCH_INSTALL`, `REQUIREMENTS_FILE`

---

## Requirements File Analysis

### `requirements_amd.txt` vs `requirements_nowheels.txt`

These two files are **nearly identical**. The only difference is that
`requirements_amd.txt` appends llama-cpp ROCm 7.2 binary wheels at the end:

```
# AMD wheels (only in requirements_amd.txt)
https://github.com/oobabooga/llama-cpp-binaries/.../llama_cpp_binaries-0.123.0+rocm7.2-py3-none-win_amd64.whl; platform_system == "Windows"
https://github.com/oobabooga/llama-cpp-binaries/.../llama_cpp_binaries-0.123.0+rocm7.2-py3-none-linux_x86_64.whl; platform_system == "Linux" and platform_machine == "x86_64"
```

**Both files include `torchao==0.15.*`** — switching to `requirements_nowheels.txt`
does NOT avoid the torchao problem, contrary to what the filename suggests.

### Custom Gradio fork

Both requirements files install oobabooga's **forked Gradio** from GitHub releases:

```
https://github.com/oobabooga/gradio/releases/download/4.37.2-custom.20/gradio-4.37.2+custom.20-py3-none-any.whl
https://github.com/oobabooga/gradio/releases/download/4.37.2-custom.20/gradio_client-1.0.2+custom.20-py3-none-any.whl
```

This fork includes features like `dark_theme` in `gr.Blocks()` that stock
PyPI Gradio does not have. If pip resolves stock Gradio instead of this wheel,
TextGen will crash with `TypeError: BlockContext.__init__() got an unexpected
keyword argument 'dark_theme'`.

**This is the root cause of the `dark_theme` error observed on the Windows machine.**
Any install that ends up with stock PyPI Gradio instead of the forked wheels will
hit this.

### `torchao==0.15.*` — CUDA-only on PyPI

The PyPI `torchao` package ships CUDA-compiled extensions. On ROCm it either
fails to install, crashes at runtime, or falls back to a slower Python-only path.
ROCm-compatible torchao is only available from the PyTorch nightly index.

As of 2026-04-30, TextGen does not `import torchao` unconditionally — it's an
optional optimization. Our template safely uninstalls it after requirements install.

### Version alignment (as of 2026-04-30)

| Component | TextGen pins | gfx1151 index has | Compatible? |
|-----------|-------------|-------------------|-------------|
| torch | 2.9.1+rocm7.2.0 | 2.9.1+rocm7.10.0 thru 7.12.0 | Yes (base version matches) |
| torchao | 0.15.* | N/A (CUDA-only on PyPI) | No — must skip |
| Python | 3.13 | cp313 wheels available | Yes |
| llama-cpp | 0.123.0+rocm7.2 | N/A (oobabooga binary) | Should work if ROCm ABI-compatible |

---

## Known Issues with Our Template

### 1. Working directory mismatch (FIXED in template, pending commit)

**Symptom:** `FileNotFoundError: [Errno 2] No such file or directory: 'user_data/models'`

**Root cause:** The launch script `run_amd_gpu.sh` does `cd "$(dirname "$0")"` which
sets cwd to `{textgen_root}/`. But `server.py` uses relative paths like
`user_data/models` which expect cwd to be `{textgen_root}/textgen/`.

**Fix:** Change launch script to `cd "$(dirname "$0")/textgen"` and adjust the
python path to `../python_embeded/bin/python -s server.py "$@"`.

### 2. torchao install/uninstall fragility

**Current approach:** Install `requirements_amd.txt` (which includes `torchao==0.15.*`),
then uninstall torchao after. This is fragile because pip may pull in CUDA torch
as a torchao transitive dependency during the install step before we can uninstall it.

**Better approach:** Filter torchao out of the requirements before passing to pip.
Generate a temp requirements file that excludes the `torchao` line, then install
from that.

### 3. Update drift risk

Our update script runs `pip install -r requirements_amd.txt` which should pick up
the correct custom Gradio wheels and version-aligned deps. But it does NOT use
`--upgrade`, which means already-installed packages at older versions won't be
updated even if the requirements file pins a newer version.

**Recommendation:** Use `pip install -r requirements.txt` (without `--upgrade` to
protect torch) but periodically verify that key packages like Gradio match the
pinned versions. If a user reports UI errors after a `git pull`, the first
troubleshooting step should be re-running pip install with `--upgrade` on
everything except torch.

---

## Recommended Integration Strategy

### Install flow

1. Create venv with Python 3.13 (`uv venv`)
2. Install gfx1151 torch: `pip install --no-deps torch torchvision torchaudio --index-url https://repo.amd.com/rocm/whl/gfx1151/`
3. Install torch transitive deps: `pip install torch torchvision torchaudio --index-url https://repo.amd.com/rocm/whl/gfx1151/ --extra-index-url https://pypi.org/simple/`
4. Clone repo: `git clone https://github.com/oobabooga/textgen.git`
5. Install deps (filtering torchao): generate temp file from `requirements_amd.txt` excluding `torchao`, then `pip install -r temp_file`
6. Uninstall torchao as safety net: `pip uninstall -y torchao`

### Update flow

1. `git -C textgen pull`
2. Install deps (same torchao filtering): `pip install -r <filtered requirements>`
3. `pip uninstall -y torchao` (safety net)
4. Do NOT re-install torch — gfx1151 wheels are pinned

### Launch script

Must `cd` into the `textgen/` subdirectory before launching `server.py` so that
relative paths like `user_data/models` resolve correctly.

---

## Risks to Monitor

| Risk | Impact | Mitigation |
|------|--------|------------|
| TextGen bumps `TORCH_VERSION` (currently 2.9.1) | Our gfx1151 torch version won't match | Check `one_click.py` periodically; verify matching wheel exists on `repo.amd.com/rocm/whl/gfx1151/` |
| `torchao` becomes a hard import | TextGen crashes without it | Need ROCm-compatible torchao from nightly index |
| Custom Gradio fork version bump | UI breakage if old fork installed | Re-running `pip install -r requirements_amd.txt` should pull new wheel |
| `clean_outdated_pytorch_cuda_dependencies()` pattern | If a user accidentally runs the official updater, it will uninstall packages matching `rocm6`, `torch2.7`, etc. | Document that users must NOT run `start_linux.sh` or the official update wizard |
| llama-cpp-binaries version bump | May need manual wheel update | Track oobabooga/llama-cpp-binaries releases |
