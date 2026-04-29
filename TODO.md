# TODO

Backlog of ideas, improvements, and known issues for ms-s1-max-setup.

## Open

- [ ] **Open WebUI service template**: Add Open WebUI as a docker-compose service. Research at `research/open-webui-research.md`. Key considerations: SQLite breaks on network storage (must use PostgreSQL or local volume), rapid release cadence with breaking changes, version pinning strategy.
- [ ] **Rework service categories**: Current categories ("AI / Creative", "AI/ML", "Infrastructure", etc.) aren't useful for decision-making. Redesign to be more meaningful — touches all template files and `services.py` rendering.
- [ ] **ComfyUI: test MIOpen (COMFYUI_ENABLE_MIOPEN=1)**: ComfyUI disables MIOpen on gfx1151 by default (`torch.backends.cudnn.enabled = False` in `model_management.py`) because gfx1150 (same RDNA 3.5 family) produces garbage output with it enabled ([TheRock#2393](https://github.com/ROCm/TheRock/issues/2393)). This costs significant VAE performance (11x speedup on RDNA3 discrete). Set `COMFYUI_ENABLE_MIOPEN=1` in `run_amd_gpu.sh` and check for visual artifacts. ROCm team is actively working on gfx1151 MIOpen support ([TheRock#2591](https://github.com/ROCm/TheRock/issues/2591)).

## Done

- [x] **FHS path overhaul**: Replaced single `infra_root` with `[paths]` table — `compose_dir` (~/ai-stack/core) and `models_dir` (optional, validated against /home/). Auto-migration from pre-v0.10.0 configs. Shipped in v0.10.0.
- [x] **"Tell don't do" anti-pattern sweep**: Automated 7 of 9 findings — Lemonade auto-start + extra_models_dir config, Docker render/video groups, FastFlowLM Lemonade restart guard, Traefik required_ports pre-check, ComfyUI dynamic gc_threshold, AnythingLLM outputs bind mount. Removed headless feature entirely (irrelevant for MS-S1 MAX). Dropped n8n hostname (#8) as user-decides-their-own-network-topology. Shipped in v0.10.0.

- [x] **Better UX for already-installed services**: Three-path model (install / action menu / adopt), bulk update, native uninstall support via `[native.uninstall]` template sections, Docker dependency guard. Shipped in v0.7.0.
- [x] **Infra root migration**: Warning-only approach — detects existing content at old path and shows migration hints before saving. Warns about baked-in distrobox paths. Shipped in v0.7.0.
- [x] **FastFlowLM integration**: Template at `ms-s1-max-setup/templates/native/fastflowlm.toml`, docs at `ms-s1-max-setup/docs/fastflowlm.md`, research at `research/fastflowlm-integration-research.md`. Shipped in v0.6.0.

