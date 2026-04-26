# ComfyUI gfx1151 Setup Guide — Addendum

**Companion to:** `comfyui-gfx1151-setup-guide.md`
**Created:** 2026-04-26
**Status:** Pre-install findings. Merge into main guide after install validates them.

---

## 1. Directory Architecture: Disposable vs. Persistent

The core principle: separate what can be nuked and rebuilt from what can't.

**Disposable (nuke and rebuild freely):**
- ComfyUI core (`ComfyUI/` git clone)
- Python venv (`python/`)

**Persistent (must survive a reinstall):**
- Custom nodes
- Models
- Output / generated files
- Input files
- Workflows and user settings

This is confirmed by real-world practice. The `corundex/comfyui-rocm` Docker
image mounts exactly these five as separate volumes:
https://github.com/corundex/ComfyUI-ROCm

The cm-cli `restore-dependencies` docs explicitly describe this scenario:
"This command can be used if custom nodes are installed under the
ComfyUI/custom_nodes path but their dependencies are not installed. It can
also be utilized if ComfyUI is reinstalled and only the custom_nodes path
has been backed up and restored."
Source: https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/docs/en/cm-cli.md

### Proposed layout (mirroring Windows portable)

```
~/comfyui/                          # Root — equivalent of ComfyUI_windows_portable/
├── ComfyUI/                        # DISPOSABLE — git clone
│   ├── custom_nodes -> ../data/custom_nodes/   # Symlink to persistent
│   ├── models -> ../data/models/               # Symlink to persistent
│   ├── output -> ../data/output/               # Symlink to persistent
│   ├── input -> ../data/input/                 # Symlink to persistent
│   ├── user -> ../data/user/                   # Symlink to persistent
│   ├── main.py
│   └── ...
├── python/                         # DISPOSABLE — uv venv (≡ python_embeded/)
│   ├── bin/python
│   └── lib/python3.13/site-packages/
├── data/                           # PERSISTENT — all user data
│   ├── custom_nodes/               # Real location for all nodes
│   ├── models/                     # Real location for all models
│   │   ├── checkpoints/
│   │   ├── loras/
│   │   ├── vae/
│   │   └── ...
│   ├── output/
│   ├── input/
│   └── user/                       # Workflows, settings, Manager config
├── snapshots/                      # Tar-based rollback snapshots
├── run_amd_gpu.sh                  # Launch script (≡ run_nvidia_gpu.bat)
├── run_cpu.sh                      # CPU fallback (≡ run_cpu.bat)
└── update/                         # Update scripts (≡ update/)
    ├── update_comfyui.sh
    └── update_comfyui_and_python_dependencies.sh
```

**Why `data/` as the persistent root:** It groups all persistent directories
under one path. When nuking ComfyUI, you delete `ComfyUI/` and `python/`.
Everything in `data/` is untouched. Symlinks from `ComfyUI/` into `data/`
reconnect automatically after re-cloning because they use relative paths.

**Open question:** Whether to use CC's `{infra_root}/models/` for models
instead of `data/models/`. This affects how shared model access works across
tools. To be decided during layout finalization.

---

## 2. cm-cli Usage — Confirmed Requirements

### Venv requirement

cm-cli docs are explicit: "It must be run in the same Python environment as
the one running ComfyUI. If using a venv, you must run it with the venv
activated."

All cm-cli commands must use the venv Python:

```bash
# Option A: explicit path (preferred — matches portable .bat pattern)
~/comfyui/python/bin/python -s \
  ~/comfyui/ComfyUI/custom_nodes/comfyui-manager/cm-cli.py <command>

# Option B: activate first
source ~/comfyui/python/bin/activate
cd ~/comfyui/ComfyUI
python custom_nodes/comfyui-manager/cm-cli.py <command>
```

Never bare `python`, never system Python 3.14.

### COMFYUI_PATH

If `COMFYUI_PATH` is not set, cm-cli assumes it's two directories up from
where Manager is installed: `custom_nodes/comfyui-manager/../../`. With the
symlinked layout, this resolves through the symlink to `data/custom_nodes/`
and then up two levels, which would be `data/` — NOT `ComfyUI/`.

**This could be a problem.** Setting `COMFYUI_PATH` explicitly is safer:

```bash
export COMFYUI_PATH=~/comfyui/ComfyUI
```

### Manager path requirement

Manager must be at exactly `ComfyUI/custom_nodes/comfyui-manager`. With the
symlink, this means the actual directory lives at `data/custom_nodes/comfyui-manager`.
Source: https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/README.md

### restore-snapshot --restore-to flag

cm-cli has a `--restore-to` flag: "The path where the restored custom nodes
will be installed. When this option is applied, only the custom nodes installed
in the target path are recognized as installed."

If the symlink approach causes issues, this flag lets you point directly at
`data/custom_nodes/` as the install target.

---

## 3. Custom Node Migration — Corrected Plan

### Personal nodes (manual copy — only these two)

- `comfyui-cx_sliders`
- `comfyui-llm-bikeshed`

Everything else — including Resolution-Master, llm-toolkit, and the 8 nodes
that the migration analyzer listed as "untracked" — should be installed
through Manager, not manually. If Manager can't find them by name, install
via the Manager UI by searching or pasting the git URL.

### Custom node modifications

Any local patches to custom nodes need to be captured before migration:

```powershell
# On Windows, for each modified node:
cd D:\path\to\ComfyUI\custom_nodes\SomeNode
git diff > SomeNode.patch
```

Bring `.patch` files on USB. After Manager reinstalls the node on Linux:

```bash
cd ~/comfyui/data/custom_nodes/SomeNode
git apply /path/to/usb/SomeNode.patch
```

Manager has no concept of local modifications. This is manual tracking.

### Migration sequence

1. Save Manager snapshot on Windows (Manager menu → Save Snapshot)
2. Run migration analyzer on Windows (for NVIDIA dep awareness)
3. Capture any git diffs for modified nodes
4. Copy to USB: snapshot JSON, migration report, personal nodes, patches,
   workflows from `ComfyUI/user/`
5. On Linux, after ComfyUI + venv + Manager are set up:

```bash
# Set COMFYUI_PATH explicitly
export COMFYUI_PATH=~/comfyui/ComfyUI

# Restore from snapshot — installs all tracked nodes
~/comfyui/python/bin/python -s \
  ~/comfyui/ComfyUI/custom_nodes/comfyui-manager/cm-cli.py \
  restore-snapshot /path/to/usb/snapshot.json --pip-non-url

# Catch-all for missing dependencies
~/comfyui/python/bin/python -s \
  ~/comfyui/ComfyUI/custom_nodes/comfyui-manager/cm-cli.py \
  restore-dependencies

# Copy personal nodes
cp -r /media/usb/comfyui-cx_sliders ~/comfyui/data/custom_nodes/
cp -r /media/usb/comfyui-llm-bikeshed ~/comfyui/data/custom_nodes/

# Apply patches to any modified nodes
cd ~/comfyui/data/custom_nodes/SomeNode
git apply /path/to/usb/SomeNode.patch

# Copy workflows and user settings
cp -r /media/usb/user/* ~/comfyui/data/user/
```

6. Handle AMD-specific issues:
   - Skip nunchaku and GIMM-VFI (CUDA-only, confirmed broken)
   - comfyui-rmbg: swap onnxruntime-gpu → onnxruntime-rocm
   - JoyCaption / Boyonodes: test bitsandbytes after everything else works
7. First launch — expect MIOpen kernel compilation (slow)
8. Take tar snapshot after confirmed working state

---

## 4. pip_auto_fix.list — Dependency Drift Protection

Manager has a built-in mechanism for enforcing package versions. If you create
a file called `pip_auto_fix.list` (format like requirements.txt), Manager will
automatically restore the specified versions on startup when they get
overwritten by custom node installations.

Source: https://github.com/Comfy-Org/ComfyUI-Manager/blob/main/README.md

Useful for AMD-specific pins:
```
# ~/comfyui/data/custom_nodes/comfyui-manager/pip_auto_fix.list
onnxruntime-rocm
# Add any other AMD-specific package pins here
```

This directly addresses the dependency overwrite problem. When a node's
install.py tries to `pip install onnxruntime-gpu`, Manager will revert it
to `onnxruntime-rocm` on next startup.

**Caveat:** I haven't verified this works for package *name* swaps (gpu → rocm)
vs. just version pinning. It may only enforce versions of the same package
name. Educated guess: it probably only handles version pinning, not name swaps.
Testing needed.

---

## 5. Symlinked custom_nodes — Educated Guess

No one has explicitly documented "I symlinked custom_nodes and Manager works
fine." However:

- Symlinks are transparent at the Linux filesystem level — any program doing
  standard file I/O follows them automatically
- Docker volume mounts (as used by corundex) are functionally equivalent to
  symlinks from the application's perspective
- cm-cli's `--restore-to` flag exists specifically for non-standard custom_nodes
  paths, suggesting the developers have considered this scenario

**Educated guess:** It will work. Manager and cm-cli do file operations on
`custom_nodes/`, and the symlink makes that path resolve to `data/custom_nodes/`.
Git operations inside symlinked directories work normally on Linux.

**The one risk:** `COMFYUI_PATH` resolution (see Section 2). If cm-cli resolves
the path by walking up from Manager's location through the symlink, it may
land in `data/` instead of `ComfyUI/`. Setting `COMFYUI_PATH` explicitly
eliminates this risk.

**Recommendation:** Test with a single node before migrating 80+. Install
one node via Manager UI, verify it appears in the right place, verify
Manager tracks it, verify cm-cli can see it.

---

## 6. Model Organization — Open

`extra_model_paths.yaml` has been rejected. It's a relic from the a1111
migration era and doesn't adequately cover all model subdirectories.

The simplest alternative is symlinking `ComfyUI/models/` to the persistent
location (as shown in the layout above). This means:
- ComfyUI sees `models/` where it expects it
- Files are actually stored in `data/models/`
- Manager's model downloader writes through the symlink to the real location

**Educated guess:** Manager follows the symlink because it's just writing
files to a path. This is equivalent to Docker volume mounts, which work fine.

CC's plan uses `{infra_root}/models/` as a shared location across tools.
If that's the direction, the symlink would point there instead of `data/models/`.
This is a layout decision, not a technical constraint — symlinks work either way.

---

## 7. What `--windows-standalone-build` Actually Does

From ComfyUI source (`comfy/cli_args.py`):

```python
parser.add_argument("--windows-standalone-build", action="store_true",
    help="Windows standalone build: Enable convenient things that most
    people using the standalone windows build will probably enjoy
    (like auto opening the page on startup).")
```

It's a convenience flag — primarily auto-launches the browser on startup.
Not needed on Linux. The equivalent behavior is available via `--auto-launch`
if desired.

Source: https://github.com/comfyanonymous/ComfyUI/blob/master/comfy/cli_args.py

---

## 8. comfy-cli — Not Recommended for gfx1151

comfy-cli can manage workspaces, venvs, and node operations. However, it
picks Python environments automatically and installs PyTorch from default
indexes. For gfx1151, PyTorch must come from AMD's specific index
(`repo.amd.com/rocm/whl/gfx1151/`), which comfy-cli doesn't know about.

**Educated guess:** comfy-cli would install generic PyTorch, which silently
falls back to CPU on gfx1151. Manual PyTorch install is required. After
that, comfy-cli's node management features *might* work, but mixing
comfy-cli's venv management with our manual venv setup could create
conflicts.

**Recommendation:** Don't use comfy-cli. Use cm-cli directly for node
management, and handle venv/PyTorch manually. This is more explicit and
avoids comfy-cli making assumptions about the Python environment.

---

## 9. AMD-Specific Guide Landscape

As of April 2026, no published guide covers the specific scenario of
"power user migrating 80+ custom nodes from Windows NVIDIA to Linux AMD
with dependency management and rollback." The available guides:

- **AMD's official ROCm blog (March 2026):** Basic setup only. Clone, pip
  install, run. No custom node management.
  https://rocm.blogs.amd.com/artificial-intelligence/comfyui-radeon-9000/README.html
- **AMD's ROCm docs for Ryzen APUs:** Same basic setup. Mentions venv.
  https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/advanced/advancedryz/linux/comfyui/installcomfyui.html
- **corundex/comfyui-rocm Docker:** Best architecture — proper volume
  separation for all persistent dirs. But Docker-focused, ROCm 6.4.1 base
  image (not gfx1151-specific).
  https://github.com/corundex/ComfyUI-ROCm
- **comfyui-wiki Linux guide:** Covers comfy-cli and manual install.
  AMD section is generic (HSA_OVERRIDE for RDNA2/3, not gfx1151).
  https://comfyui-wiki.com/en/install/install-comfyui/install-comfyui-on-linux
- **ComfyUI README:** Lists gfx1151 as supported, points to nightlies
  index, mentions `PYTORCH_TUNABLEOP_ENABLED=1` (which we've confirmed
  should NOT be used).
  https://github.com/comfy-org/ComfyUI

None of these address dependency hell, Manager snapshot migration, version
locking, or the persistent/disposable separation for native installs.
We're in uncharted territory for the combination of requirements here.

---

*To be merged into the main guide after install validates the approaches above.*
