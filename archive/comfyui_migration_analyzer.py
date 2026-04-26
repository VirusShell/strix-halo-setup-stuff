"""
ComfyUI Migration Analyzer
===========================
Run this on your Windows machine to generate a migration report for
moving custom nodes to a new system (especially Windows NVIDIA → Linux AMD).

Usage:
    python comfyui_migration_analyzer.py "D:\\path\\to\\ComfyUI"

    Or if using portable:
    python comfyui_migration_analyzer.py "D:\\ComfyUI_windows_portable\\ComfyUI"

Output:
    comfyui_migration_report.txt  — Human-readable report (paste into Claude)
    comfyui_migration_data.json   — Machine-readable data for further analysis

Requirements: None beyond Python stdlib (runs with any Python 3.8+)
"""

import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime, timezone


# ── NVIDIA / CUDA-specific package patterns ─────────────────────
# These are packages that either won't work on AMD or need a swap.
NVIDIA_PATTERNS: list[dict] = [
    # Hard NVIDIA dependencies — will NOT work on AMD
    {"pattern": r"^nvidia[-_]", "category": "nvidia_lib", "severity": "hard",
     "note": "NVIDIA runtime library. Not needed on AMD — ROCm provides equivalents."},
    {"pattern": r"^cuda[-_]|^pycuda", "category": "cuda_lib", "severity": "hard",
     "note": "CUDA-specific library. No AMD equivalent via pip."},
    {"pattern": r"^xformers$", "category": "xformers", "severity": "soft",
     "note": "CUDA-only attention library. ComfyUI falls back to PyTorch attention on AMD. Most nodes handle this gracefully."},
    {"pattern": r"^triton$", "category": "triton", "severity": "swap",
     "note": "Windows NVIDIA Triton. AMD uses triton-rocm (bundled with ROCm PyTorch wheels)."},
    {"pattern": r"^torch$", "category": "torch", "severity": "swap",
     "note": "PyTorch itself. Must be replaced with ROCm/gfx1151-specific build."},
    {"pattern": r"^torchvision$", "category": "torch", "severity": "swap",
     "note": "Must match the ROCm PyTorch build."},
    {"pattern": r"^torchaudio$", "category": "torch", "severity": "swap",
     "note": "Must match the ROCm PyTorch build."},
    {"pattern": r"^tensorrt", "category": "tensorrt", "severity": "hard",
     "note": "NVIDIA TensorRT. No AMD equivalent."},
    {"pattern": r"^onnxruntime[-_]gpu$", "category": "onnxrt_gpu", "severity": "swap",
     "note": "Swap with onnxruntime-rocm for AMD."},
    {"pattern": r"^cupy", "category": "cupy", "severity": "hard",
     "note": "CuPy (CUDA arrays). No direct AMD equivalent."},
    {"pattern": r"^nunchaku|^svdquant", "category": "nunchaku", "severity": "hard",
     "note": "SVDQuant/Nunchaku. CUDA-only, no ROCm support."},
    {"pattern": r"^cutlass", "category": "cutlass", "severity": "hard",
     "note": "NVIDIA CUTLASS. No AMD equivalent."},
    {"pattern": r"^flash[-_]attn", "category": "flash_attn", "severity": "swap",
     "note": "Flash attention. AMD uses Triton-based FA via FLASH_ATTENTION_TRITON_AMD_ENABLE=1 + main_perf branch."},
    {"pattern": r"^bitsandbytes$", "category": "bnb", "severity": "check",
     "note": "bitsandbytes has experimental ROCm support but may need a special build for gfx1151."},
    {"pattern": r"^deepspeed$", "category": "deepspeed", "severity": "check",
     "note": "DeepSpeed has ROCm support but may need to be built from source for gfx1151."},
    {"pattern": r"^apex$", "category": "apex", "severity": "hard",
     "note": "NVIDIA Apex. Use PyTorch native AMP instead."},
]


def classify_package(pkg_name: str) -> dict | None:
    """Check if a package is NVIDIA-specific. Returns match info or None."""
    name_lower = pkg_name.lower().strip()
    for entry in NVIDIA_PATTERNS:
        if re.match(entry["pattern"], name_lower):
            return {
                "category": entry["category"],
                "severity": entry["severity"],
                "note": entry["note"],
            }
    return None


def get_creation_time(path: Path) -> datetime:
    """Get directory creation time (Windows) or earliest available time."""
    stat = path.stat()
    # Windows has st_birthtime on Python 3.12+, otherwise st_ctime is creation time on Windows
    timestamp = getattr(stat, "st_birthtime", stat.st_ctime)
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


def get_mod_time(path: Path) -> datetime:
    """Get file/directory modification time."""
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)


def parse_requirements(req_path: Path) -> list[dict]:
    """Parse a requirements.txt file into structured entries."""
    entries = []
    if not req_path.exists():
        return entries

    for line_num, raw_line in enumerate(req_path.read_text(errors="replace").splitlines(), 1):
        line = raw_line.strip()

        # Skip comments, blank lines, options
        if not line or line.startswith("#") or line.startswith("-"):
            continue

        # Handle git+ URLs
        if line.startswith("git+") or line.startswith("http"):
            entries.append({
                "raw": line,
                "name": line.split("/")[-1].split(".git")[0].split("@")[0] if "/" in line else line,
                "version_spec": None,
                "is_url": True,
                "line_num": line_num,
            })
            continue

        # Parse standard pip requirement specifiers
        match = re.match(r"^([A-Za-z0-9_][A-Za-z0-9._-]*)\s*(.*)?$", line)
        if match:
            name = match.group(1).strip()
            version_spec = match.group(2).strip() if match.group(2) else None
            # Clean extras like [gpu]
            extras_match = re.match(r"^([^\[]+)\[([^\]]+)\](.*)", name)
            if extras_match:
                name = extras_match.group(1)
                version_spec = extras_match.group(3).strip() + (" " + version_spec if version_spec else "")

            entries.append({
                "raw": line,
                "name": name,
                "version_spec": version_spec if version_spec else None,
                "is_url": False,
                "line_num": line_num,
            })

    return entries


def load_manager_node_map(comfy_root: Path) -> dict[str, str]:
    """Load ComfyUI-Manager's node database to map folder names to git URLs.

    Manager tracks all nodes it has installed, even those installed via pip
    (which won't have a .git directory on disk). This provides the git URL
    for nodes where on-disk .git detection fails.
    """
    node_map: dict[str, str] = {}  # folder_name -> git_url

    # Try multiple known locations for Manager's node database
    manager_paths = [
        comfy_root / "custom_nodes" / "ComfyUI-Manager",
        comfy_root / "custom_nodes" / "comfyui-manager",
    ]

    for manager_dir in manager_paths:
        if not manager_dir.exists():
            continue

        # 1. Check custom-node-list.json (Manager's master registry)
        for json_name in ["custom-node-list.json", "custom-node-map.json"]:
            json_path = manager_dir / json_name
            if not json_path.exists():
                # Also check node_db subdirectory
                json_path = manager_dir / "node_db" / json_name
            if json_path.exists():
                try:
                    data = json.loads(json_path.read_text(errors="replace"))
                    # Handle both list and dict formats
                    nodes_list = data if isinstance(data, list) else data.get("custom_nodes", [])
                    for node_entry in nodes_list:
                        if isinstance(node_entry, dict):
                            files = node_entry.get("files", [])
                            install_type = node_entry.get("install_type", "")
                            for url in files:
                                if isinstance(url, str) and ("github.com" in url or "gitlab.com" in url or ".git" in url):
                                    # Extract folder name from git URL
                                    folder = url.rstrip("/").split("/")[-1]
                                    folder = folder.replace(".git", "")
                                    node_map[folder.lower()] = url
                except Exception:
                    pass

        # 2. Check snapshot files for installed node data
        snapshot_dir = manager_dir / "snapshots"
        if not snapshot_dir.exists():
            # Also check user dir
            for user_dir_candidate in [
                comfy_root / "user" / "default" / "ComfyUI-Manager" / "snapshots",
                comfy_root / "user" / "default" / "comfyui-manager" / "snapshots",
            ]:
                if user_dir_candidate.exists():
                    snapshot_dir = user_dir_candidate
                    break

        if snapshot_dir.exists():
            # Find the most recent snapshot
            snapshots = sorted(snapshot_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
            for snap_path in snapshots[:1]:  # Only check the latest
                try:
                    snap_data = json.loads(snap_path.read_text(errors="replace"))
                    git_nodes = snap_data.get("git_custom_nodes", {})
                    for url, info in git_nodes.items():
                        folder = url.rstrip("/").split("/")[-1].replace(".git", "")
                        node_map[folder.lower()] = url
                except Exception:
                    pass

        # 3. Check installed.json if it exists
        for installed_path in [
            manager_dir / "installed.json",
            manager_dir / "node_db" / "installed.json",
        ]:
            if installed_path.exists():
                try:
                    installed_data = json.loads(installed_path.read_text(errors="replace"))
                    if isinstance(installed_data, dict):
                        for key, val in installed_data.items():
                            if isinstance(val, dict) and "url" in val:
                                folder = val["url"].rstrip("/").split("/")[-1].replace(".git", "")
                                node_map[folder.lower()] = val["url"]
                            elif isinstance(key, str) and ("github.com" in key or ".git" in key):
                                folder = key.rstrip("/").split("/")[-1].replace(".git", "")
                                node_map[folder.lower()] = key
                except Exception:
                    pass

    return node_map


def check_git_exists(path: Path) -> bool:
    """Check if a .git directory or file exists, handling Windows hidden attributes."""
    git_path = path / ".git"

    # Standard check
    if git_path.exists():
        return True

    # On Windows, .git might be hidden — try os.path.exists which can
    # handle some edge cases differently than pathlib
    try:
        if os.path.exists(str(git_path)):
            return True
    except Exception:
        pass

    # .git might be a file (git worktree or submodule reference)
    try:
        if git_path.is_file():
            return True
    except Exception:
        pass

    return False


def scan_custom_nodes(comfy_root: Path) -> list[dict]:
    """Scan custom_nodes/ for installed nodes with timestamps and requirements."""
    nodes_dir = comfy_root / "custom_nodes"
    if not nodes_dir.exists():
        print(f"ERROR: {nodes_dir} does not exist.")
        sys.exit(1)

    # Load Manager's node database for git URL lookups
    manager_map = load_manager_node_map(comfy_root)
    if manager_map:
        print(f"  Loaded {len(manager_map)} node URLs from Manager database")

    nodes = []
    for entry in sorted(nodes_dir.iterdir()):
        if not entry.is_dir():
            continue
        if entry.name.startswith(".") or entry.name == "__pycache__":
            continue

        has_git = check_git_exists(entry)

        node_info: dict = {
            "name": entry.name,
            "path": str(entry),
            "created": get_creation_time(entry).isoformat(),
            "modified": get_mod_time(entry).isoformat(),
            "is_disabled": entry.name.endswith(".disabled"),
            "has_git": has_git,
            "has_requirements": (entry / "requirements.txt").exists(),
            "has_install_py": (entry / "install.py").exists(),
            "requirements": [],
            "nvidia_deps": [],
            "git_url": None,
            "git_commit": None,
            "manager_tracked": False,
        }

        # Get git info if available
        git_config = entry / ".git" / "config"
        if git_config.exists():
            try:
                config_text = git_config.read_text(errors="replace")
                url_match = re.search(r"url\s*=\s*(.+)", config_text)
                if url_match:
                    node_info["git_url"] = url_match.group(1).strip()
            except Exception:
                pass

            git_head = entry / ".git" / "HEAD"
            if git_head.exists():
                try:
                    head_content = git_head.read_text(errors="replace").strip()
                    if head_content.startswith("ref:"):
                        ref_path = entry / ".git" / head_content.split("ref: ")[1]
                        if ref_path.exists():
                            node_info["git_commit"] = ref_path.read_text(errors="replace").strip()[:12]
                    else:
                        node_info["git_commit"] = head_content[:12]
                except Exception:
                    pass

        # Fallback: check Manager's database for git URL
        if not node_info["git_url"]:
            # Try exact match, then case-insensitive match
            folder_lower = entry.name.lower()
            # Strip common prefixes/suffixes for matching
            lookup_variants = [
                folder_lower,
                folder_lower.replace("comfyui-", ""),
                folder_lower.replace("comfyui_", ""),
            ]
            for variant in lookup_variants:
                if variant in manager_map:
                    node_info["git_url"] = manager_map[variant]
                    node_info["manager_tracked"] = True
                    break

        # Parse requirements
        if node_info["has_requirements"]:
            reqs = parse_requirements(entry / "requirements.txt")
            node_info["requirements"] = reqs

            # Check for NVIDIA deps
            for req in reqs:
                match = classify_package(req["name"])
                if match:
                    node_info["nvidia_deps"].append({
                        "package": req["name"],
                        "version_spec": req["version_spec"],
                        "raw": req["raw"],
                        **match,
                    })

        nodes.append(node_info)

    # Sort by creation time
    nodes.sort(key=lambda n: n["created"])
    return nodes


def find_site_packages(comfy_root: Path) -> Path | None:
    """Find the site-packages directory for the ComfyUI Python environment."""
    # Check common locations
    candidates = [
        # Portable install
        comfy_root.parent / "python_embeded" / "Lib" / "site-packages",
        comfy_root.parent / "python_embedded" / "Lib" / "site-packages",
        # Venv
        comfy_root / "venv" / "Lib" / "site-packages",
        comfy_root / ".venv" / "Lib" / "site-packages",
        # Conda
        comfy_root.parent / "envs" / "comfyui" / "Lib" / "site-packages",
    ]

    for candidate in candidates:
        if candidate.exists():
            return candidate

    # Try to find any nearby site-packages
    for parent in [comfy_root, comfy_root.parent]:
        for sp in parent.rglob("site-packages"):
            if "Lib" in sp.parts:
                return sp

    return None


def scan_site_packages(sp_path: Path) -> list[dict]:
    """Scan site-packages for installed packages with timestamps."""
    packages = []

    for dist_info in sorted(sp_path.glob("*.dist-info")):
        if not dist_info.is_dir():
            continue

        metadata_file = dist_info / "METADATA"
        if not metadata_file.exists():
            metadata_file = dist_info / "PKG-INFO"

        pkg_info: dict = {
            "dist_info_name": dist_info.name,
            "modified": get_mod_time(dist_info).isoformat(),
            "name": None,
            "version": None,
            "nvidia_match": None,
        }

        if metadata_file.exists():
            try:
                text = metadata_file.read_text(errors="replace")
                name_match = re.search(r"^Name:\s*(.+)$", text, re.MULTILINE)
                ver_match = re.search(r"^Version:\s*(.+)$", text, re.MULTILINE)
                if name_match:
                    pkg_info["name"] = name_match.group(1).strip()
                if ver_match:
                    pkg_info["version"] = ver_match.group(1).strip()
            except Exception:
                pass

        # Fallback: parse from directory name
        if not pkg_info["name"]:
            parts = dist_info.name.rsplit("-", 1)
            if len(parts) == 2:
                pkg_info["name"] = parts[0].replace(".dist-info", "")

        # Check NVIDIA classification
        if pkg_info["name"]:
            match = classify_package(pkg_info["name"])
            if match:
                pkg_info["nvidia_match"] = match

        packages.append(pkg_info)

    return packages


def find_dependency_conflicts(nodes: list[dict]) -> list[dict]:
    """Identify packages required by multiple nodes with conflicting version specs."""
    # package_name -> list of (node_name, version_spec, raw_line)
    requirements_map: dict[str, list] = {}

    for node in nodes:
        for req in node["requirements"]:
            name = req["name"].lower().replace("-", "_").replace(".", "_")
            requirements_map.setdefault(name, []).append({
                "node": node["name"],
                "version_spec": req["version_spec"],
                "raw": req["raw"],
                "node_created": node["created"],
            })

    conflicts = []
    for pkg_name, requestors in requirements_map.items():
        if len(requestors) < 2:
            continue

        # Check if version specs differ
        specs = set()
        for r in requestors:
            if r["version_spec"]:
                specs.add(r["version_spec"])

        if len(specs) > 1:
            conflicts.append({
                "package": pkg_name,
                "requestors": requestors,
                "specs": list(specs),
            })

    return conflicts


def generate_report(
    comfy_root: Path,
    nodes: list[dict],
    site_pkgs: list[dict],
    sp_path: Path | None,
    conflicts: list[dict],
) -> str:
    """Generate human-readable migration report."""
    lines: list[str] = []

    def w(text: str = "") -> None:
        lines.append(text)

    w("=" * 78)
    w("COMFYUI MIGRATION ANALYSIS REPORT")
    w(f"Generated: {datetime.now().isoformat()}")
    w(f"Source: {comfy_root}")
    w(f"Site-packages: {sp_path or 'NOT FOUND'}")
    w("=" * 78)

    # ── Summary ─────────────────────────────────────────────────
    w()
    w("SUMMARY")
    w("-" * 40)
    total_nodes = len(nodes)
    disabled_nodes = sum(1 for n in nodes if n["is_disabled"])
    nodes_with_nvidia = [n for n in nodes if n["nvidia_deps"]]
    git_on_disk = sum(1 for n in nodes if n["has_git"])
    manager_tracked = sum(1 for n in nodes if n["manager_tracked"])
    no_tracking = sum(1 for n in nodes if not n["has_git"] and not n["manager_tracked"] and not n["is_disabled"])
    w(f"Total custom nodes:       {total_nodes}")
    w(f"  Enabled:                {total_nodes - disabled_nodes}")
    w(f"  Disabled:               {disabled_nodes}")
    w(f"  With NVIDIA-specific deps: {len(nodes_with_nvidia)}")
    w(f"  Git on disk:            {git_on_disk}")
    w(f"  Manager-tracked (no .git): {manager_tracked}")
    w(f"  Untracked (manual copy):   {no_tracking}")
    w(f"Dependency conflicts:     {len(conflicts)}")
    w()

    # ── NVIDIA dependency summary ───────────────────────────────
    all_nvidia: list[dict] = []
    for node in nodes:
        for dep in node["nvidia_deps"]:
            all_nvidia.append({**dep, "from_node": node["name"]})

    if all_nvidia:
        w("NVIDIA / CUDA DEPENDENCIES FOUND")
        w("-" * 40)
        w()

        # Group by severity
        for severity, label in [
            ("hard", "WILL NOT WORK on AMD (no equivalent)"),
            ("swap", "NEEDS REPLACEMENT (AMD equivalent exists)"),
            ("soft", "OPTIONAL (ComfyUI handles fallback)"),
            ("check", "NEEDS INVESTIGATION (may or may not work)"),
        ]:
            deps_in_group = [d for d in all_nvidia if d["severity"] == severity]
            if not deps_in_group:
                continue

            w(f"  [{severity.upper()}] {label}")
            # Deduplicate by package name
            seen: set[str] = set()
            for dep in deps_in_group:
                key = dep["package"].lower()
                if key in seen:
                    continue
                seen.add(key)

                requesting_nodes = [
                    d["from_node"] for d in all_nvidia
                    if d["package"].lower() == key
                ]
                w(f"    {dep['package']}")
                w(f"      Note: {dep['note']}")
                w(f"      Required by: {', '.join(requesting_nodes)}")
            w()

    # ── Install order timeline ──────────────────────────────────
    w("CUSTOM NODE INSTALL ORDER (by creation timestamp)")
    w("-" * 40)
    w()
    for i, node in enumerate(nodes, 1):
        status = " [DISABLED]" if node["is_disabled"] else ""
        nvidia_flag = " [NVIDIA DEPS]" if node["nvidia_deps"] else ""
        install_py = " [has install.py]" if node["has_install_py"] else ""
        git_info = ""
        if node["git_commit"]:
            git_info = f" @ {node['git_commit']}"

        w(f"  {i:3d}. {node['created'][:19]}  {node['name']}{status}{nvidia_flag}{install_py}{git_info}")

    w()

    # ── Dependency conflicts ────────────────────────────────────
    if conflicts:
        w("DEPENDENCY CONFLICTS (multiple nodes request different versions)")
        w("-" * 40)
        w()
        for conflict in conflicts:
            w(f"  Package: {conflict['package']}")
            w(f"  Conflicting specs: {', '.join(conflict['specs'])}")
            for req in conflict["requestors"]:
                w(f"    - {req['node']}: {req['raw']}")
            w()

    # ── Nodes with install.py (non-standard installs) ──────────
    install_py_nodes = [n for n in nodes if n["has_install_py"]]
    if install_py_nodes:
        w("NODES WITH install.py (may do custom pip installs not in requirements.txt)")
        w("-" * 40)
        w()
        for node in install_py_nodes:
            w(f"  {node['name']}")
        w()

    # ── Nodes WITHOUT git ──────────────────────────────────────
    no_git_no_manager = [n for n in nodes if not n["has_git"] and not n["manager_tracked"] and not n["is_disabled"]]
    no_git_but_managed = [n for n in nodes if not n["has_git"] and n["manager_tracked"] and not n["is_disabled"]]

    if no_git_but_managed:
        w("NODES WITHOUT .git ON DISK (but tracked by Manager — reinstallable)")
        w("-" * 40)
        w("These nodes were likely installed via Manager's pip/registry method.")
        w("Manager can reinstall them via snapshot restore or cm-cli.")
        w()
        for node in no_git_but_managed:
            w(f"  {node['name']}")
            if node["git_url"]:
                w(f"    URL: {node['git_url']}")
        w()

    if no_git_no_manager:
        w("NODES WITHOUT GIT AND NOT IN MANAGER DB (must be copied manually)")
        w("-" * 40)
        w("Manager has no record of these. Copy them manually via USB.")
        w()
        for node in no_git_no_manager:
            w(f"  {node['name']}")
        w()

    # ── Installed site-packages NVIDIA audit ────────────────────
    nvidia_pkgs = [p for p in site_pkgs if p.get("nvidia_match")]
    if nvidia_pkgs:
        w("NVIDIA PACKAGES IN SITE-PACKAGES (currently installed)")
        w("-" * 40)
        w()
        for pkg in nvidia_pkgs:
            sev = pkg["nvidia_match"]["severity"]
            w(f"  [{sev.upper():5s}] {pkg['name']}=={pkg['version']}  (modified: {pkg['modified'][:19]})")
        w()

    # ── Per-node detail ─────────────────────────────────────────
    w("DETAILED NODE REQUIREMENTS")
    w("-" * 40)
    w()
    for node in nodes:
        if not node["requirements"]:
            continue

        nvidia_marker = " *** HAS NVIDIA DEPS ***" if node["nvidia_deps"] else ""
        w(f"  {node['name']}{nvidia_marker}")
        git_source = ""
        if node["git_url"]:
            git_source = " (from Manager DB)" if node["manager_tracked"] else ""
        w(f"  Git: {node['git_url'] or 'N/A'}{git_source}")
        w(f"  Created: {node['created'][:19]}  |  Modified: {node['modified'][:19]}")

        for req in node["requirements"]:
            flag = ""
            match = classify_package(req["name"])
            if match:
                flag = f"  <-- [{match['severity'].upper()}] {match['note'][:60]}"
            w(f"    {req['raw']}{flag}")
        w()

    # ── cm-cli reinstall script ─────────────────────────────────
    w("CM-CLI INSTALL COMMANDS (in install order)")
    w("-" * 40)
    w("# Run these in order on the new machine after Manager is installed:")
    w()
    for node in nodes:
        if node["is_disabled"]:
            continue
        if node["name"] in ("ComfyUI-Manager", "comfyui-manager"):
            continue

        if node["has_git"] or node["manager_tracked"]:
            w(f"python cm-cli.py install {node['name']}")
        else:
            w(f"# MANUAL COPY: {node['name']} (not tracked by Manager)")

    w()
    w("=" * 78)
    w("END OF REPORT")
    w("=" * 78)

    return "\n".join(lines)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python comfyui_migration_analyzer.py <path_to_ComfyUI>")
        print()
        print('Example: python comfyui_migration_analyzer.py "D:\\\\ComfyUI"')
        print('Example: python comfyui_migration_analyzer.py "D:\\\\ComfyUI_windows_portable\\\\ComfyUI"')
        sys.exit(1)

    comfy_root = Path(sys.argv[1]).resolve()
    if not comfy_root.exists():
        print(f"ERROR: Path does not exist: {comfy_root}")
        sys.exit(1)

    if not (comfy_root / "custom_nodes").exists():
        print(f"ERROR: No custom_nodes/ directory found in {comfy_root}")
        print("Make sure you're pointing to the ComfyUI root (not the parent folder).")
        sys.exit(1)

    print(f"Scanning ComfyUI at: {comfy_root}")
    print()

    # Scan custom nodes
    print("Scanning custom_nodes/...")
    nodes = scan_custom_nodes(comfy_root)
    print(f"  Found {len(nodes)} custom node directories")

    # Find and scan site-packages
    sp_path = find_site_packages(comfy_root)
    site_pkgs: list[dict] = []
    if sp_path:
        print(f"Scanning site-packages at: {sp_path}")
        site_pkgs = scan_site_packages(sp_path)
        print(f"  Found {len(site_pkgs)} installed packages")
    else:
        print("WARNING: Could not find site-packages directory.")
        print("  The report will still work but won't include installed package analysis.")

    # Find conflicts
    print("Analyzing dependency conflicts...")
    conflicts = find_dependency_conflicts(nodes)
    print(f"  Found {len(conflicts)} potential conflicts")

    # Generate report
    print()
    report = generate_report(comfy_root, nodes, site_pkgs, sp_path, conflicts)

    # Write report
    report_path = Path("comfyui_migration_report.txt")
    report_path.write_text(report, encoding="utf-8")
    print(f"Report saved to: {report_path.resolve()}")

    # Write JSON data
    json_data = {
        "generated": datetime.now().isoformat(),
        "comfy_root": str(comfy_root),
        "site_packages_path": str(sp_path) if sp_path else None,
        "nodes": nodes,
        "site_packages": site_pkgs,
        "conflicts": conflicts,
    }

    json_path = Path("comfyui_migration_data.json")
    json_path.write_text(json.dumps(json_data, indent=2, default=str), encoding="utf-8")
    print(f"JSON data saved to: {json_path.resolve()}")

    # Print summary
    nodes_with_nvidia = [n for n in nodes if n["nvidia_deps"]]
    print()
    print("=" * 50)
    print(f"Total nodes: {len(nodes)}")
    print(f"Nodes with NVIDIA-specific deps: {len(nodes_with_nvidia)}")
    print(f"Dependency conflicts: {len(conflicts)}")
    print()
    if nodes_with_nvidia:
        print("Nodes that need attention for AMD migration:")
        for node in nodes_with_nvidia:
            severities = set(d["severity"] for d in node["nvidia_deps"])
            worst = "hard" if "hard" in severities else "swap" if "swap" in severities else "check"
            print(f"  [{worst.upper():5s}] {node['name']}")
    print()
    print("Next step: Upload or paste comfyui_migration_report.txt")
    print("into Claude for analysis and migration planning.")


if __name__ == "__main__":
    main()
