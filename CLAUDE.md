# Strix Halo Setup Tool

## Codebase Reference

See `CODEBASE_MAP.md` at the project root for full architecture, module responsibilities, data flows, template schema, and service catalog. Read it before making changes.

## After Completing Tasks

When a task adds, removes, or modifies any of the following, update `CODEBASE_MAP.md` to reflect the change:
- New or renamed files/directories
- New or changed module exports, key functions, or data structures
- New service templates
- Changes to config.toml/state.toml shape
- Changes to data flows (install flow, detection, path config usage)
- New conventions or patterns

## Research

Research entries in `research/` follow the entry format from `D:\ai\the-archive\docs\initial-files\03-entry-format-and-metadata.md` — YAML frontmatter with `title`, `domain`, `created`, `last-verified`, `verified-against`, `sources`, `confidence`, `volatility`, `applicability`, `keywords`, `lifecycle` fields. Confidence hierarchy: source-code > empirical > official-docs > community-consensus. Never attribute user-authored documents to external sources.

### ComfyUI Research

- `research/fhs-service-filesystem-maps.md` — Complete path inventory for all 12 services (config, data, models, logs, runtime)
- `research/fhs-service-paths-research.md` — FHS analysis: what needs to change, what's fine as-is
- `research/comfyui-gfx1151-env-vars-and-flags.md` — Verified env vars and launch flags for gfx1151 (7+ sources cross-referenced)
- `research/comfyui-model-directory-architecture.md` — folder_paths.py architecture, extra_model_paths.yaml, Manager download integration
- `docs/comfyui/guide-review-2026-04-25.md` — 19 issues found in `docs/archive/comfyui/setup-guide.md`, with fixes
- `docs/comfyui/comfyui-reqs.txt` — User-authored requirements and research notes (not fetched from external sources)
- `docs/archive/comfyui/setup-guide.md` — Install guide, archived (superseded; see review doc)
- `docs/archive/comfyui/kyuz0-toolbox-analysis.md` — Analysis of kyuz0's toolbox approach (archived)

### Cross-Service Research

- `research/rocm-gfx1151-env-var-audit.md` — Env var consistency audit across all ROCm templates, cargo-cult candidates, template vs live config drift

### TextGen Research

- `research/textgen-installer-architecture.md` — Installer internals: one_click.py flows, hardcoded PyTorch URLs, custom Gradio fork, torchao problem, dependency lifecycle risks. Some recommendations may be superseded by the rework plan.
- `research/textgen/PLAN-textgen-template-rework.md` — Investigation plan for reworking the template to work WITH TextGen's design instead of bypassing it. Covers portable build analysis, Vulkan vs ROCm evaluation, CMD_FLAGS.txt, and integration options.
- `research/textgen/textgen-requirements-and-backends.md` — Complete analysis of portable vs full requirements, backend availability by tier, PyTorch sourcing, ExLlamaV3 gap, and whether custom ROCm builds are needed
- `research/textgen/` — Source material: main branch (4.6.2), ROCm portable, Vulkan portable builds for comparison
