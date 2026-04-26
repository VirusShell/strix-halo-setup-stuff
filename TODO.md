# TODO

Backlog of ideas, improvements, and known issues for ms-s1-max-setup.

## Open

(none)

## Done

- [x] **Better UX for already-installed services**: Three-path model (install / action menu / adopt), bulk update, native uninstall support via `[native.uninstall]` template sections, Docker dependency guard. Shipped in v0.7.0.
- [x] **Infra root migration**: Warning-only approach — detects existing content at old path and shows migration hints before saving. Warns about baked-in distrobox paths. Shipped in v0.7.0.
- [x] **FastFlowLM integration**: Template at `ms-s1-max-setup/templates/native/fastflowlm.toml`, docs at `ms-s1-max-setup/docs/fastflowlm.md`, research at `research/fastflowlm-integration-research.md`. Shipped in v0.6.0.

