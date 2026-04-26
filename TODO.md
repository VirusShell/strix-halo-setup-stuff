# TODO

Backlog of ideas, improvements, and known issues for ms-s1-max-setup.

## Open

- [ ] **FHS overhaul**: Rework path management to follow Filesystem Hierarchy Standard per service type instead of single `infra_root`. `/srv/` for served data, `/opt/` for third-party packages, `/var/lib/` for service state, `/etc/` for configs. Home directory convenience symlink layer (`~/ai-stack/`). See discussion in session 2026-04-26.
- [ ] **"Tell don't do" anti-pattern sweep**: 9 findings across templates and core modules where the tool tells the user to do something it should automate. Full audit at `docs/manual-step-audit-2026-04-26.md`. High-priority items: Lemonade auto-start + model dir config, Docker group handling in compose.py, FastFlowLM Lemonade restart guard, headless mode inline switch.

## Done

- [x] **Better UX for already-installed services**: Three-path model (install / action menu / adopt), bulk update, native uninstall support via `[native.uninstall]` template sections, Docker dependency guard. Shipped in v0.7.0.
- [x] **Infra root migration**: Warning-only approach — detects existing content at old path and shows migration hints before saving. Warns about baked-in distrobox paths. Shipped in v0.7.0.
- [x] **FastFlowLM integration**: Template at `ms-s1-max-setup/templates/native/fastflowlm.toml`, docs at `ms-s1-max-setup/docs/fastflowlm.md`, research at `research/fastflowlm-integration-research.md`. Shipped in v0.6.0.

