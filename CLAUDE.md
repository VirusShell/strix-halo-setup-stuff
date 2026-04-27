# MS-S1 MAX Setup Tool

## Codebase Reference

See `CODEBASE_MAP.md` at the project root for full architecture, module responsibilities, data flows, template schema, and service catalog. Read it before making changes.

## After Completing Tasks

When a task adds, removes, or modifies any of the following, update `CODEBASE_MAP.md` to reflect the change:
- New or renamed files/directories
- New or changed module exports, key functions, or data structures
- New service templates
- Changes to config.toml/state.toml shape
- Changes to data flows (install flow, detection, infra_root usage)
- New conventions or patterns

## Research

Research entries in `research/` follow the entry format from `D:\ai\the-archive\docs\initial-files\03-entry-format-and-metadata.md` — YAML frontmatter with `title`, `domain`, `created`, `last-verified`, `verified-against`, `sources`, `confidence`, `volatility`, `applicability`, `keywords`, `lifecycle` fields. Confidence hierarchy: source-code > empirical > official-docs > community-consensus. Never attribute user-authored documents to external sources.

### ComfyUI Research

- `research/fhs-service-filesystem-maps.md` — Complete path inventory for all 12 services (config, data, models, logs, runtime)
- `research/fhs-service-paths-research.md` — FHS analysis: what needs to change, what's fine as-is
- `research/comfyui-gfx1151-env-vars-and-flags.md` — Verified env vars and launch flags for gfx1151 (7+ sources cross-referenced)
- `research/comfyui-model-directory-architecture.md` — folder_paths.py architecture, extra_model_paths.yaml, Manager download integration
- `docs/comfyui-guide-review-2026-04-25.md` — 19 issues found in `docs/comfyui-gfx1151-setup-guide.md`, with fixes
- `docs/comfyui-reqs.txt` — User-authored requirements and research notes (not fetched from external sources)
- `docs/comfyui-gfx1151-setup-guide.md` — Install guide (needs updates per review doc)
- `docs/kyuz0-comfyui-toolbox-analysis.md` — Analysis of kyuz0's toolbox approach
