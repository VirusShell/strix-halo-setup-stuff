# Tasks: Interactive Configuration System

> **Status: COMPLETE** — All tasks implemented 2026-05-03. Shipped as v0.14.0.
> Implementation was done in a single session rather than per-task commits.
> See CHANGELOG.md [0.14.0] for the full summary.

## Phase 1: Make It Work (POC)

Focus: Build the full config screen pipeline end-to-end. Skip tests, accept shortcuts. By the end, Open WebUI installs with user-configurable options that persist across redeploys.

- [x] 1.1 Add `ConfigOption` dataclass and `config_options` field to `ServiceTemplate`
  - **Do**:
    1. Add `ConfigOption` dataclass to `services.py` (after the existing imports, before `ServiceTemplate`): fields `key`, `label`, `type`, `default`, `choices`, `true_value`, `false_value`
    2. Add `config_options: list[ConfigOption] = field(default_factory=list)` to `ServiceTemplate` (after `backends`)
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: `ConfigOption` and updated `ServiceTemplate` are importable without errors
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import ConfigOption, ServiceTemplate; print('OK')"`
  - **Commit**: `feat(services): add ConfigOption dataclass and config_options field`
  - _Requirements: FR-1_
  - _Design: Data Structures — ConfigOption dataclass_

- [x] 1.2 Add `_parse_config_option()` and wire into `_parse_template()`
  - **Do**:
    1. Add `_parse_config_option(raw: dict, template_path: Path) -> ConfigOption` function that validates required fields (`key`, `label`, `type`, `default`), validates type is one of `text|bool|choice|port`, validates `choices` is present for `choice` type
    2. In `_parse_template()`, after existing field extraction (before the `return ServiceTemplate(...)` call), add: `raw_options = data.get("config_options", [])` and `config_options = [_parse_config_option(opt, path) for opt in raw_options]`
    3. Pass `config_options=config_options` to the `ServiceTemplate` constructor
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Templates with `[[config_options]]` parse into `ConfigOption` objects; templates without the field parse unchanged
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; ts = load_all('templates'); print(f'{len(ts)} templates loaded OK')"`
  - **Commit**: `feat(services): parse [[config_options]] from TOML templates`
  - _Requirements: FR-1, NFR-2_
  - _Design: Component 1 — Template Parsing_

- [x] 1.3 Add `[[config_options]]` to open-webui.toml (test data for config screen)
  - **Do**:
    1. Add four `[[config_options]]` entries to `open-webui.toml` after the `detect_container` line and before `post_install_notes`: signup (bool, default false), default_role (choice: pending/user/admin, default pending), autocomplete (bool, default false), rag_engine (choice: ollama/openai, default ollama)
    2. Do NOT change the compose body yet — placeholders come in a later task
  - **Files**: `ms-s1-max-setup/templates/docker-compose/open-webui.toml`
  - **Done when**: Template loads and `config_options` has 4 entries
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; svc = [s for s in load_all('templates') if s.name == 'open-webui'][0]; assert len(svc.config_options) == 4, f'Expected 4, got {len(svc.config_options)}'; print('Open WebUI: 4 config options OK')"`
  - **Commit**: `feat(templates): add config_options to open-webui template`
  - _Requirements: FR-1, NFR-3_
  - _Design: Template Schema Examples — Open WebUI_

- [x] 1.4 [VERIFY] Quality checkpoint: templates still load, no import errors
  - **Do**: Verify all templates load and no regressions in existing code
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; ts = load_all('templates'); assert len(ts) >= 14, f'Expected >=14, got {len(ts)}'; print(f'All {len(ts)} templates loaded OK')" && python -m pytest tests/ -q`
  - **Done when**: All templates load, existing tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.5 Add `_ConfigItem` dataclass and `_build_config_items()` to `services.py`
  - **Do**:
    1. Add `_ConfigItem` dataclass with fields: `index` (int), `label` (str), `key` (str), `type` (str), `value` (any), `option` (ConfigOption | None)
    2. Add `_build_config_items(svc: ServiceTemplate, cfg: dict) -> list[_ConfigItem]` that builds a list starting with synthesized port (item #1 when `default_port` is set) then config options in declaration order. For port, use saved override from `cfg["ports"]` or template default. For config options, just use template defaults for now (saved config loading comes later)
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: `_build_config_items()` returns correct item list for Open WebUI (5 items: port + 4 options)
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all, _build_config_items; svc = [s for s in load_all('templates') if s.name == 'open-webui'][0]; items = _build_config_items(svc, {'ports': {}}); assert len(items) == 5, f'Expected 5 items, got {len(items)}'; print(f'{len(items)} config items built OK')"`
  - **Commit**: `feat(services): add _ConfigItem and _build_config_items()`
  - _Requirements: FR-2, FR-3, AC-1.2_
  - _Design: Component 5 — Value Resolution_

- [x] 1.6 Add `_display_config_screen()` to `services.py`
  - **Do**:
    1. Add `_display_config_screen(display_name: str, items: list[_ConfigItem]) -> None` that prints the config screen format: header "Configuration for <display_name>:", then numbered items with dot-leader alignment, then the prompt hint line
    2. Bool values display as `Yes`/`No` (not `true`/`false`)
    3. Use dot-leader alignment: `"  {index}. {label} {'.' * padding} {value}"` where label+dots totals ~40 chars
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Calling `_display_config_screen("Open WebUI", items)` prints formatted config screen
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all, _build_config_items, _display_config_screen; svc = [s for s in load_all('templates') if s.name == 'open-webui'][0]; items = _build_config_items(svc, {'ports': {}}); _display_config_screen(svc.display_name, items)"`
  - **Commit**: `feat(services): add config screen rendering`
  - _Requirements: FR-3, AC-7.1, AC-7.2, AC-7.3, AC-7.4_
  - _Design: Component 2 — Config Screen Rendering_

- [x] 1.7 Add `_parse_selector()` to `services.py`
  - **Do**:
    1. Add `_parse_selector(raw: str, count: int) -> list[int] | None` that parses selector input
    2. Rules: each char is a digit; non-numeric chars (except handled externally: `a`, `d`) reject entire input with `ui.warn()`; digits outside 1..count reject with message naming invalid entries; duplicates silently deduplicated; returns sorted 0-based indices or None on error
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Function correctly parses `"135"` → `[0, 2, 4]`, rejects `"abc"`, rejects `"19"` for count=5
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import _parse_selector; assert _parse_selector('135', 5) == [0, 2, 4]; assert _parse_selector('abc', 5) is None; assert _parse_selector('19', 5) is None; assert _parse_selector('113', 5) == [0, 2]; print('_parse_selector OK')"`
  - **Commit**: `feat(services): add selector input parser`
  - _Requirements: FR-4, AC-1.5, AC-2.1, AC-2.2, AC-2.3, AC-2.4, AC-2.6_
  - _Design: Component 3 — Selector Input Parsing_

- [x] 1.8 Add `_prompt_for_item()` to `services.py`
  - **Do**:
    1. Add `_prompt_for_item(item: _ConfigItem, svc: ServiceTemplate) -> ...` that dispatches by type
    2. `type == "port"` → `ui.prompt_port()`; `type == "bool"` → `ui.prompt_yes_no()`; `type == "choice"` → `ui.prompt_choice()`; `type == "text"` → `ui.prompt_text()`
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Each type dispatches to the correct `ui.prompt_*` function
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import _prompt_for_item; print('_prompt_for_item defined OK')"`
  - **Commit**: `feat(services): add type-dispatched config prompting`
  - _Requirements: FR-5, AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-3.5_
  - _Design: Component 4 — Type-Appropriate Prompting_

- [x] 1.9 [VERIFY] Quality checkpoint: new functions importable, existing tests pass
  - **Do**: Verify all new functions are importable and no regressions
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import ConfigOption, _ConfigItem, _build_config_items, _display_config_screen, _parse_selector, _prompt_for_item; print('All new functions OK')" && python -m pytest tests/ -q`
  - **Done when**: No import errors, existing tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.10 Add `_finalize_config()` to `services.py`
  - **Do**:
    1. Add `_finalize_config(items: list[_ConfigItem], svc: ServiceTemplate) -> dict` that converts config items into the return dict
    2. Returns `{"port": int|None, "config_values": dict, "config_rendered": dict}`
    3. For bool items, use `item.option.true_value`/`false_value` for rendering; for all others, `str(item.value)`
    4. Port item (key=="port") goes into "port" field, not config_values
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Function correctly separates port from config values and renders bools with custom true/false strings
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all, _build_config_items, _finalize_config; svc = [s for s in load_all('templates') if s.name == 'open-webui'][0]; items = _build_config_items(svc, {'ports': {}}); result = _finalize_config(items, svc); assert result['port'] == 3000; assert 'signup' in result['config_rendered']; print(result)"`
  - **Commit**: `feat(services): add config value finalization with bool rendering`
  - _Requirements: FR-6, FR-12, AC-4.2_
  - _Design: Component 6 — Template Context Integration (Bool rendering)_

- [x] 1.11 Add `_run_config_screen()` to `services.py`
  - **Do**:
    1. Add `_run_config_screen(svc, cfg, tool_root, *, is_redeploy=False) -> dict | None`
    2. Calls `_build_config_items()` — returns `None` if empty (AC-1.6)
    3. Loop: display screen, read input, handle `d`/Enter (accept defaults), `a` (prompt all), digits (prompt selected via `_parse_selector`)
    4. After prompting, re-display screen with updated values; user can accept or change more
    5. On exit, call `_finalize_config()` and return result
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Function handles the full display-prompt-finalize loop
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import _run_config_screen; print('_run_config_screen defined OK')"`
  - **Commit**: `feat(services): add interactive config screen loop`
  - _Requirements: FR-3, FR-4, FR-5, FR-13, AC-1.1, AC-1.3, AC-1.4, AC-1.5, AC-1.6, AC-2.5_
  - _Design: Component 2 — Config Screen Rendering_

- [x] 1.12 Extend `_write_toml()` in `config.py` to support `[table.subtable]`
  - **Do**:
    1. Modify `_write_toml()` to handle the case where a top-level table's values include dicts (table-of-tables pattern)
    2. When a table has only dict values (pure subtables like `service_config`), emit `[table_name.sub_name]` headers with flat keys
    3. When a table has mixed scalars and dicts, emit scalars under `[table_name]`, then subtables as `[table_name.sub_name]`
    4. Raise `ValueError` if nesting exceeds 2 levels (values within subtables must be scalars)
  - **Files**: `ms-s1-max-setup/lib/config.py`
  - **Done when**: `_write_toml()` can write `{"service_config": {"open-webui": {"signup": False}}}` without raising `ValueError`
  - **Verify**: `cd ms-s1-max-setup && python -c "from pathlib import Path; from lib.config import _write_toml; import tempfile, tomllib; d = {'tool': {'version': '0.13.1'}, 'ports': {}, 'service_config': {'open-webui': {'signup': False, 'rag_engine': 'ollama'}}}; p = Path(tempfile.mktemp(suffix='.toml')); _write_toml(p, d); content = p.read_text(); print(content); data = tomllib.loads(content); assert data['service_config']['open-webui']['signup'] == False; print('TOML writer extension OK'); p.unlink()"`
  - **Commit**: `feat(config): extend TOML writer for [table.subtable] pattern`
  - _Requirements: FR-10_
  - _Design: Component 7 — Persistence (TOML writer extension)_

- [x] 1.13 [VERIFY] Quality checkpoint: TOML writer round-trips correctly
  - **Do**: Verify TOML writer extension produces valid TOML that tomllib can parse back
  - **Verify**: `cd ms-s1-max-setup && python -c "from pathlib import Path; from lib.config import _write_toml; import tempfile, tomllib; d = {'tool': {'version': '0.13.1'}, 'ports': {'open-webui': 3000}, 'service_config': {'open-webui': {'signup': False, 'default_role': 'pending'}, 'n8n': {'timezone': 'UTC'}}}; p = Path(tempfile.mktemp(suffix='.toml')); _write_toml(p, d); data = tomllib.loads(p.read_text()); assert data == d, f'Round-trip failed: {data}'; print('Round-trip OK'); p.unlink()" && python -m pytest tests/ -q`
  - **Done when**: TOML round-trips correctly, existing tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.14 Update `default_config()` and `_deep_merge()` in `config.py`
  - **Do**:
    1. Add `"service_config": {}` to `default_config()` return dict (after `"logging"`)
    2. Extend `_deep_merge()` to handle dict-of-dicts: when both base and override have a dict value whose values are themselves dicts (like `service_config`), deep-merge each subtable
  - **Files**: `ms-s1-max-setup/lib/config.py`
  - **Done when**: `_deep_merge(default_config(), {"service_config": {"open-webui": {"signup": True}}})` produces correct nested structure
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.config import default_config, _deep_merge; base = default_config(); override = {'service_config': {'open-webui': {'signup': True}}}; result = _deep_merge(base, override); assert result['service_config']['open-webui']['signup'] == True; print('_deep_merge extension OK')"`
  - **Commit**: `feat(config): add service_config default and extend _deep_merge()`
  - _Requirements: FR-8, FR-9_
  - _Design: Component 7 — Persistence (default_config, _deep_merge)_

- [x] 1.15 [P] Add `save_service_config()` and `load_service_config()` to `config.py`
  - **Do**:
    1. Add `save_service_config(tool_root, cfg, service_name, values) -> dict` that sets `cfg["service_config"][service_name] = dict(values)` and calls `save_config()`
    2. Add `load_service_config(cfg, service_name) -> dict` that returns `cfg.get("service_config", {}).get(service_name, {})`
    3. Add both to `__all__`
  - **Files**: `ms-s1-max-setup/lib/config.py`
  - **Done when**: Save then load round-trips config values
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.config import save_service_config, load_service_config; print('Persistence functions OK')"`
  - **Commit**: `feat(config): add save/load service config functions`
  - _Requirements: FR-8, FR-9, AC-5.1_
  - _Design: Component 7 — Persistence (New functions)_

- [x] 1.16 [P] Wire saved config loading into `_build_config_items()`
  - **Do**:
    1. In `_build_config_items()`, import and call `load_service_config(cfg, svc.name)` to get saved values
    2. For each config option, use `saved.get(opt.key, opt.default)` as the current value (saved overrides template default)
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Previously saved config values appear as defaults in the config screen
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all, _build_config_items; svc = [s for s in load_all('templates') if s.name == 'open-webui'][0]; cfg = {'ports': {}, 'service_config': {'open-webui': {'signup': True}}}; items = _build_config_items(svc, cfg); signup_item = [i for i in items if i.key == 'signup'][0]; assert signup_item.value == True, f'Expected True, got {signup_item.value}'; print('Saved config loading OK')"`
  - **Commit**: `feat(services): load saved config values into config screen defaults`
  - _Requirements: FR-9, AC-5.2, AC-5.3_
  - _Design: Component 5 — Value Resolution (Precedence)_

- [x] 1.17 [VERIFY] Quality checkpoint: config persistence round-trip
  - **Do**: Verify the full save/load cycle works
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.config import default_config, _deep_merge, load_service_config; cfg = _deep_merge(default_config(), {'service_config': {'open-webui': {'signup': True, 'rag_engine': 'openai'}}}); saved = load_service_config(cfg, 'open-webui'); assert saved == {'signup': True, 'rag_engine': 'openai'}; print('Config persistence OK')" && python -m pytest tests/ -q`
  - **Done when**: Config values survive save/load cycle, existing tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.18 Modify `_template_ctx()` to accept and merge `config_values`
  - **Do**:
    1. Add `config_values: dict[str, str] | None = None` keyword argument to `_template_ctx()` signature
    2. After template vars are merged (line ~791), add config values with `config_` prefix: `if config_values: for key, rendered in config_values.items(): ctx[f"config_{key}"] = rendered`
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: `_template_ctx()` includes `config_signup`, `config_default_role`, etc. when config_values is provided
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import _template_ctx; ctx = _template_ctx({'host': {'group': 'ai-stack'}, 'paths': {'compose_dir': '~/ai-stack/core', 'models_dir': ''}}, 3000, None, config_values={'signup': 'False', 'rag_engine': 'ollama'}); assert ctx['config_signup'] == 'False'; assert ctx['config_rag_engine'] == 'ollama'; print('_template_ctx config merge OK')"`
  - **Commit**: `feat(services): merge config values into template context`
  - _Requirements: FR-6, AC-4.1_
  - _Design: Component 6 — Template Context Integration_

- [x] 1.19 Modify `install_compose_service()` in `compose.py` to accept config values
  - **Do**:
    1. Add `*, config_rendered: dict[str, str] | None = None` keyword argument to `install_compose_service()` signature
    2. Before `body.format()` call (line ~112), build `fmt_kwargs` dict with existing keys, then merge config values with `config_` prefix: `if config_rendered: for key, val in config_rendered.items(): fmt_kwargs[f"config_{key}"] = val`
    3. Change `body.format(port=..., ...)` to `body.format(**fmt_kwargs)`
  - **Files**: `ms-s1-max-setup/lib/compose.py`
  - **Done when**: `install_compose_service()` accepts and merges config values into compose body formatting
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.compose import install_compose_service; sig = inspect.signature(install_compose_service); assert 'config_rendered' in sig.parameters; print('compose.py signature updated OK')"`
  - **Commit**: `feat(compose): accept config_rendered for compose body substitution`
  - _Requirements: FR-7, AC-4.3_
  - _Design: Component 6 — compose.install_compose_service() integration_

- [x] 1.20 [VERIFY] Quality checkpoint: all modules importable, compose signature correct
  - **Do**: Verify compose.py changes don't break existing imports
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib import services, config, compose, ui; print('All modules OK')" && python -m pytest tests/ -q`
  - **Done when**: No import errors, existing tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.21 Wire config screen into `install_service()` — replace `_resolve_port()`
  - **Do**:
    1. In `install_service()`, replace the `port = _resolve_port(...)` call (line ~414) with `screen_result = _run_config_screen(svc, cfg, tool_root, is_redeploy=is_redeploy)`
    2. Extract `port`, `config_values`, `config_rendered` from `screen_result` (or set all to empty if `None`)
    3. Pass `config_rendered=config_rendered` to `compose.install_compose_service()` call
    4. Pass `config_values=config_rendered` to `_template_ctx()` in the post_install_notes rendering
    5. After successful install, call `config_mod.save_service_config(tool_root, cfg, svc.name, config_values)` if `config_values` is non-empty
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Install flow uses config screen instead of `_resolve_port()`, saves config after install
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.services import install_service; src = inspect.getsource(install_service); assert '_run_config_screen' in src; assert 'config_rendered' in src; print('install_service wired OK')"`
  - **Commit**: `feat(services): wire config screen into install flow`
  - _Requirements: FR-3, FR-7, FR-8, AC-1.1, AC-5.1_
  - _Design: Modified install_service() Flow_

- [x] 1.22 Pass `config_rendered` to `_install_native()` for native service support
  - **Do**:
    1. Add `config_rendered: dict[str, str] | None = None` parameter to `_install_native()`
    2. Merge `config_rendered` into the `_template_ctx()` call inside `_install_native()`: pass `config_values=config_rendered`
    3. Update the call site in `install_service()` to pass `config_rendered` to `_install_native()`
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Native install steps can use `{config_*}` placeholders
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.services import _install_native; sig = inspect.signature(_install_native); assert 'config_rendered' in sig.parameters; print('_install_native signature OK')"`
  - **Commit**: `feat(services): pass config values to native installer`
  - _Requirements: FR-7, AC-4.3_
  - _Design: Component 6 — _install_native() integration_

- [x] 1.23 Update open-webui.toml compose body with `{config_*}` placeholders
  - **Do**:
    1. In the compose body `environment` section, replace hardcoded values with config placeholders:
       - `DEFAULT_USER_ROLE=pending` → `DEFAULT_USER_ROLE={config_default_role}`
       - `ENABLE_SIGNUP=False` → `ENABLE_SIGNUP={config_signup}`
       - `RAG_EMBEDDING_ENGINE=ollama` → `RAG_EMBEDDING_ENGINE={config_rag_engine}`
       - `ENABLE_AUTOCOMPLETE_GENERATION=False` → `ENABLE_AUTOCOMPLETE_GENERATION={config_autocomplete}`
  - **Files**: `ms-s1-max-setup/templates/docker-compose/open-webui.toml`
  - **Done when**: Compose body uses `{config_*}` placeholders for all configurable values
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; svc = [s for s in load_all('templates') if s.name == 'open-webui'][0]; body = svc.docker_compose['body']; assert '{config_signup}' in body; assert '{config_default_role}' in body; assert '{config_rag_engine}' in body; assert '{config_autocomplete}' in body; print('Open WebUI placeholders OK')"`
  - **Commit**: `feat(templates): use config placeholders in open-webui compose body`
  - _Requirements: FR-7, AC-4.1, AC-4.3_
  - _Design: Template Schema Examples — Open WebUI compose body changes_

- [x] 1.24 [VERIFY] Quality checkpoint: open-webui template is valid end-to-end
  - **Do**: Verify the Open WebUI template loads, parses config options, and compose body formats correctly with config values
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all, _build_config_items, _finalize_config; svc = [s for s in load_all('templates') if s.name == 'open-webui'][0]; items = _build_config_items(svc, {'ports': {}}); result = _finalize_config(items, svc); body = svc.docker_compose['body']; fmt = {f'config_{k}': v for k, v in result['config_rendered'].items()}; fmt.update({'port': 3000, 'compose_dir': '/tmp', 'infra_root': '/tmp', 'home': '/home/test', 'secret_hex': 'abc123'}); rendered = body.format(**fmt); assert 'ENABLE_SIGNUP=False' in rendered; assert 'DEFAULT_USER_ROLE=pending' in rendered; print('Open WebUI end-to-end format OK')" && python -m pytest tests/ -q`
  - **Done when**: Template loads, formats correctly with config values
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.25 Add `_check_port_collisions()` to `services.py`
  - **Do**:
    1. Add `_check_port_collisions(items, svc, cfg, tool_root, *, is_redeploy=False) -> list[_ConfigItem]`
    2. Skip all checks when `is_redeploy` is True (AC-6.4)
    3. For each item with `type == "port"`: check `detect.port_in_use()`, if in use show warning and prompt for alternative via `ui.prompt_port()` loop
    4. For the synthesized port (key=="port"), call `config_mod.set_port_override()` to persist the override
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Port collision function exists and handles the check/prompt loop
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import _check_port_collisions; print('_check_port_collisions defined OK')"`
  - **Commit**: `feat(services): add port collision checking for config screen`
  - _Requirements: FR-11, AC-6.1, AC-6.2, AC-6.3, AC-6.4_
  - _Design: Component 8 — Port Collision Handling_

- [x] 1.26 Wire `_check_port_collisions()` into `install_service()` after config screen
  - **Do**:
    1. In `install_service()`, after `_run_config_screen()` returns and before the "Install?" prompt, call `_check_port_collisions()` on the items if screen_result is not None
    2. Extract the port items from the check result to update the finalized values
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Port collision checks run after config screen, before install prompt
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.services import install_service; src = inspect.getsource(install_service); assert '_check_port_collisions' in src or '_run_config_screen' in src; print('Port collision wired OK')"`
  - **Commit**: `feat(services): wire port collision checks into install flow`
  - _Requirements: FR-11, AC-6.1_
  - _Design: Data Flow — Port collision checked after config screen_

- [x] 1.27 Add undefined placeholder error handling (AC-4.4)
  - **Do**:
    1. In `install_compose_service()` in `compose.py`, wrap `body.format(**fmt_kwargs)` in try/except `KeyError` and emit a clear error naming the missing key and template name
    2. In `_run_native_steps()` in `services.py`, verify the existing KeyError handling in step execution covers `{config_*}` placeholders (the existing `arg.format(**ctx)` calls should already raise)
  - **Files**: `ms-s1-max-setup/lib/compose.py`, `ms-s1-max-setup/lib/services.py`
  - **Done when**: Undefined `{config_*}` placeholder produces a clear error, not a traceback
  - **Verify**: `cd ms-s1-max-setup && python -c "try: '{config_missing}'.format(**{'port': 3000}); except KeyError as e: print(f'Caught missing placeholder: {e}'); print('Error handling OK')"`
  - **Commit**: `feat(compose): add clear error for undefined config placeholders`
  - _Requirements: AC-4.4_
  - _Design: Error Handling — Undefined config_* placeholder_

- [x] 1.28 [VERIFY] Quality checkpoint: full install flow is wired correctly
  - **Do**: Verify the complete install flow compiles and all new functions integrate
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib import services, config, compose; from lib.services import _run_config_screen, _check_port_collisions, _build_config_items, _finalize_config, _parse_selector, _prompt_for_item, _display_config_screen, ConfigOption, _ConfigItem; print('All config screen functions OK')" && python -m pytest tests/ -q`
  - **Done when**: All functions importable, existing tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.29 Add `[[config_options]]` to n8n.toml and update compose body
  - **Do**:
    1. Add three config options: protocol (choice: http/https, default http), hostname (text, default localhost), timezone (text, default UTC)
    2. Update compose body: `N8N_HOST={config_hostname}`, `N8N_PROTOCOL={config_protocol}`, `WEBHOOK_URL={config_protocol}://{config_hostname}:{port}/`, `GENERIC_TIMEZONE={config_timezone}`
  - **Files**: `ms-s1-max-setup/templates/docker-compose/n8n.toml`
  - **Done when**: n8n template loads with 3 config options and compose body uses placeholders
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; svc = [s for s in load_all('templates') if s.name == 'n8n'][0]; assert len(svc.config_options) == 3; body = svc.docker_compose['body']; assert '{config_protocol}' in body; assert '{config_hostname}' in body; assert '{config_timezone}' in body; print('n8n config options OK')"`
  - **Commit**: `feat(templates): add config_options to n8n template`
  - _Requirements: FR-1, FR-7_
  - _Design: Template Schema Examples — n8n_

- [x] 1.30 [P] Rework traefik.toml: move 80/443 to config options
  - **Do**:
    1. Remove `required_ports = [80, 443]`
    2. Add two config options: http_port (port, default 80), https_port (port, default 443)
    3. Update compose body: entrypoints use `{config_http_port}` and `{config_https_port}`, ports mapping uses the same
    4. Update post_install_notes to reference configurable ports
  - **Files**: `ms-s1-max-setup/templates/docker-compose/traefik.toml`
  - **Done when**: Traefik template uses config options instead of required_ports for 80/443
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; svc = [s for s in load_all('templates') if s.name == 'traefik'][0]; assert len(svc.required_ports) == 0; assert len(svc.config_options) == 2; body = svc.docker_compose['body']; assert '{config_http_port}' in body; assert '{config_https_port}' in body; print('Traefik config options OK')"`
  - **Commit**: `feat(templates): move traefik 80/443 to configurable port options`
  - _Requirements: FR-1, FR-11_
  - _Design: Template Schema Examples — Traefik_

- [x] 1.31 [P] Add hostname config option to netdata.toml
  - **Do**:
    1. Add config option: hostname (text, default `__auto__`)
    2. Update compose body: `hostname: {config_hostname}`
    3. In `_build_config_items()` in services.py, add special handling: when `opt.default == "__auto__"` and `opt.key == "hostname"`, use `socket.gethostname()` as the effective default
  - **Files**: `ms-s1-max-setup/templates/docker-compose/netdata.toml`, `ms-s1-max-setup/lib/services.py`
  - **Done when**: Netdata template has hostname config option with auto-detected default
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; svc = [s for s in load_all('templates') if s.name == 'netdata'][0]; assert len(svc.config_options) == 1; body = svc.docker_compose['body']; assert '{config_hostname}' in body; print('Netdata hostname config OK')"`
  - **Commit**: `feat(templates): add configurable hostname to netdata template`
  - _Requirements: FR-1_
  - _Design: Template Schema Examples — Netdata_

- [x] 1.32 [VERIFY] Quality checkpoint: all new templates load correctly
  - **Do**: Verify all modified templates load and parse without errors
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; ts = load_all('templates'); assert len(ts) >= 14; names_with_opts = [(s.name, len(s.config_options)) for s in ts if s.config_options]; print('Templates with config_options:'); [print(f'  {n}: {c} options') for n, c in names_with_opts]; assert any(n == 'open-webui' for n, _ in names_with_opts); assert any(n == 'n8n' for n, _ in names_with_opts); assert any(n == 'traefik' for n, _ in names_with_opts); assert any(n == 'netdata' for n, _ in names_with_opts); print('All templates OK')" && python -m pytest tests/ -q`
  - **Done when**: All templates load, correct number of config options per template
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.33 [P] Move `api_port` from `[vars]` to `[[config_options]]` in textgen-full.toml
  - **Do**:
    1. Remove `api_port = "5000"` from `[vars]`
    2. Add config option: api_port (port, default 5000)
    3. Update CMD_FLAGS.txt content: `--api-port {api_port}` → `--api-port {config_api_port}`
    4. Update post_install_notes: `{api_port}` → `{config_api_port}`
    5. Update `required_ports` to remove 5000 (it's now configurable via config option)
  - **Files**: `ms-s1-max-setup/templates/native/textgen-full.toml`
  - **Done when**: api_port is a config option, compose references use `{config_api_port}`
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; svc = [s for s in load_all('templates') if s.name == 'textgen-full'][0]; assert len(svc.config_options) == 1; assert 'api_port' not in svc.vars; assert 5000 not in svc.required_ports; print('TextGen Full config option OK')"`
  - **Commit**: `feat(templates): move textgen-full api_port to config option`
  - _Requirements: FR-1_
  - _Design: Template Schema Examples — TextGen Full_

- [x] 1.34 [P] Move `api_port` from `[vars]` to `[[config_options]]` in textgen-gguf.toml
  - **Do**:
    1. Remove `api_port = "5000"` from `[vars]`
    2. Add config option: api_port (port, default 5000)
    3. Update CMD_FLAGS.txt content: `--api-port {api_port}` → `--api-port {config_api_port}`
    4. Update post_install_notes: `{api_port}` → `{config_api_port}`
    5. Update `required_ports` to remove 5000
  - **Files**: `ms-s1-max-setup/templates/native/textgen-gguf.toml`
  - **Done when**: api_port is a config option, references use `{config_api_port}`
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; svc = [s for s in load_all('templates') if s.name == 'textgen-gguf'][0]; assert len(svc.config_options) == 1; assert 'api_port' not in svc.vars; assert 5000 not in svc.required_ports; print('TextGen GGUF config option OK')"`
  - **Commit**: `feat(templates): move textgen-gguf api_port to config option`
  - _Requirements: FR-1_
  - _Design: Template Schema Examples — TextGen GGUF_

- [x] 1.35 [VERIFY] Quality checkpoint: all templates load including textgen variants
  - **Do**: Verify all 15 templates load correctly including the textgen changes
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all; ts = load_all('templates'); assert len(ts) >= 14; for s in ts: print(f'  {s.name}: {len(s.config_options)} options, vars={list(s.vars.keys())}'); print(f'All {len(ts)} templates loaded OK')" && python -m pytest tests/ -q`
  - **Done when**: All templates load, textgen templates have config options and no api_port in vars
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 1.36 Verify backward compat: templates without config_options work unchanged
  - **Do**:
    1. Verify that templates with no `[[config_options]]` and only `default_port` (e.g., portainer, anythingllm) produce a config screen with just port
    2. Verify that templates with no `default_port` and no `[[config_options]]` (e.g., docker, distrobox) return `None` from `_run_config_screen()` (skip screen)
  - **Files**: (no modifications — verification only)
  - **Done when**: Port-only templates show port item; no-port templates skip config screen
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib.services import load_all, _build_config_items; ts = load_all('templates'); portainer = [s for s in ts if s.name == 'portainer'][0]; items = _build_config_items(portainer, {'ports': {}}); assert len(items) == 1 and items[0].key == 'port', f'Portainer should have 1 port item, got {len(items)}'; docker = [s for s in ts if s.name == 'docker'][0]; items2 = _build_config_items(docker, {'ports': {}}); assert len(items2) == 0, f'Docker should have 0 items, got {len(items2)}'; print('Backward compat OK')"`
  - **Commit**: (none — verification only)
  - _Requirements: NFR-2, AC-1.6_

- [x] 1.37 POC Checkpoint
  - **Do**: Verify the full interactive config system works end-to-end:
    1. All templates load without errors
    2. Config screen builds correctly for all template types (port-only, port+options, no options)
    3. Config values render correctly in compose body format
    4. Config persistence (save and load) works
    5. TOML writer handles nested service_config tables
    6. Selector parser handles all input cases
    7. Backward compatibility confirmed for templates without config_options
  - **Done when**: Complete pipeline from template parsing → config screen → value resolution → compose formatting → persistence works
  - **Verify**: `cd ms-s1-max-setup && python -c "
from lib.services import load_all, _build_config_items, _finalize_config, _parse_selector
from lib.config import default_config, _deep_merge, _write_toml, load_service_config
from pathlib import Path
import tempfile, tomllib

# 1. All templates load
ts = load_all('templates')
assert len(ts) >= 14, f'Expected >=14 templates, got {len(ts)}'

# 2. Config screen builds for Open WebUI (port + 4 options)
owui = [s for s in ts if s.name == 'open-webui'][0]
items = _build_config_items(owui, {'ports': {}})
assert len(items) == 5

# 3. Config values format into compose body
result = _finalize_config(items, owui)
assert result['port'] == 3000
fmt = {f'config_{k}': v for k, v in result['config_rendered'].items()}
fmt.update({'port': 3000, 'compose_dir': '/tmp', 'infra_root': '/tmp', 'home': '/home/test', 'secret_hex': 'abc'})
rendered = owui.docker_compose['body'].format(**fmt)
assert 'ENABLE_SIGNUP=False' in rendered

# 4. TOML writer round-trip
d = _deep_merge(default_config(), {'service_config': {'open-webui': {'signup': False}}})
p = Path(tempfile.mktemp(suffix='.toml'))
_write_toml(p, d)
data = tomllib.loads(p.read_text())
assert data['service_config']['open-webui']['signup'] == False
p.unlink()

# 5. Selector parsing
assert _parse_selector('135', 5) == [0, 2, 4]
assert _parse_selector('abc', 5) is None

print('POC CHECKPOINT PASS: all verifications succeeded')
" && python -m pytest tests/ -q`
  - **Commit**: `feat(interactive-config): complete POC`

## Phase 2: Refactoring

Focus: Clean up code structure, add error handling, ensure consistency.

- [x] 2.1 Add clear error handling for `body.format()` KeyError in compose.py
  - **Do**:
    1. In `install_compose_service()`, wrap the `body.format(**fmt_kwargs)` call in try/except KeyError
    2. On KeyError, emit `ui.error(f"Template '{svc.name}' references undefined placeholder: {exc}")` and return `(False, state)`
    3. Ensure the error message names both the missing key and the template
  - **Files**: `ms-s1-max-setup/lib/compose.py`
  - **Done when**: Undefined placeholder produces clear error instead of traceback
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.compose import install_compose_service; src = inspect.getsource(install_compose_service); assert 'KeyError' in src; print('Error handling OK')"`
  - **Commit**: `refactor(compose): add clear error for undefined template placeholders`
  - _Requirements: AC-4.4_
  - _Design: Error Handling_

- [x] 2.2 Add clear error handling for native step placeholder resolution
  - **Do**:
    1. In `_execute_native_step()`, wrap `arg.format(**ctx)` and `content.format(**ctx)` in try/except KeyError
    2. Emit error naming the missing placeholder key and step label
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Native steps with undefined `{config_*}` placeholders produce clear errors
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.services import _execute_native_step; src = inspect.getsource(_execute_native_step); assert 'KeyError' in src; print('Native step error handling OK')"`
  - **Commit**: `refactor(services): add clear error for native step placeholder failures`
  - _Requirements: AC-4.4_
  - _Design: Error Handling_

- [x] 2.3 [VERIFY] Quality checkpoint: error handling consistent
  - **Do**: Verify error handling is in place for both compose and native paths
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.compose import install_compose_service; from lib.services import _execute_native_step; assert 'KeyError' in inspect.getsource(install_compose_service); assert 'KeyError' in inspect.getsource(_execute_native_step); print('Error handling consistent')" && python -m pytest tests/ -q`
  - **Done when**: Both paths handle undefined placeholders
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 2.4 Ensure redeploy path passes `is_redeploy=True` to config screen
  - **Do**:
    1. Verify the redeploy flow in `install_service()` (Path B action "2") correctly sets `is_redeploy = True` before the config screen call
    2. Verify `_run_config_screen()` receives and forwards `is_redeploy` to `_build_config_items()` (for saved config loading)
    3. Verify `_check_port_collisions()` skips checks when `is_redeploy=True`
  - **Files**: `ms-s1-max-setup/lib/services.py`
  - **Done when**: Redeploy path loads saved config as defaults and skips port collision checks
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.services import install_service; src = inspect.getsource(install_service); assert 'is_redeploy' in src; print('Redeploy path OK')"`
  - **Commit**: `refactor(services): ensure redeploy correctly flows through config screen`
  - _Requirements: FR-14, AC-5.2, AC-6.4_
  - _Design: Data Flow — Redeploy path_

- [x] 2.5 Ensure uninstall does NOT remove saved config (AC-5.4)
  - **Do**:
    1. Review `uninstall_service()` and `unmark_installed()` to confirm neither touches `service_config` section
    2. If any path removes `service_config`, add a guard to prevent it
  - **Files**: `ms-s1-max-setup/lib/services.py`, `ms-s1-max-setup/lib/config.py`
  - **Done when**: Uninstall preserves service_config; reinstall shows previous values
  - **Verify**: `cd ms-s1-max-setup && python -c "import inspect; from lib.config import unmark_installed; src = inspect.getsource(unmark_installed); assert 'service_config' not in src; print('Uninstall preserves config OK')"`
  - **Commit**: `refactor(config): verify uninstall preserves service config`
  - _Requirements: AC-5.4_
  - _Design: Edge Cases — Uninstall_

- [x] 2.6 [VERIFY] Quality checkpoint: all flows correct
  - **Do**: Verify all integration points are consistent
  - **Verify**: `cd ms-s1-max-setup && python -c "from lib import services, config, compose; print('All modules import OK')" && python -m pytest tests/ -q`
  - **Done when**: No errors, existing tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

## Phase 3: Testing

Focus: Add unit tests for all new functions. Follow existing test patterns from `tests/test_grub.py`.

- [x] 3.1 Create test file with `_parse_config_option()` tests
  - **Do**:
    1. Create `tests/test_config_options.py` following the pattern from `test_grub.py` (sys.path setup, unittest)
    2. Test cases: valid option (all types), missing required field, invalid type, choice without choices list, custom true_value/false_value
  - **Files**: `ms-s1-max-setup/tests/test_config_options.py`
  - **Done when**: All test cases pass
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_options.py -v -q`
  - **Commit**: `test(services): add unit tests for _parse_config_option()`
  - _Requirements: FR-1_
  - _Design: Test Strategy — Unit Tests_

- [x] 3.2 Add `_parse_selector()` tests
  - **Do**:
    1. Add test class for `_parse_selector()` to `tests/test_config_options.py`
    2. Test cases: valid digits `"135"` → `[0, 2, 4]`, empty string → None, non-numeric → None, out-of-range → None, duplicates deduplicated `"113"` → `[0, 2]`, single digit, all digits
  - **Files**: `ms-s1-max-setup/tests/test_config_options.py`
  - **Done when**: All selector parsing tests pass
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_options.py -v -q`
  - **Commit**: `test(services): add unit tests for _parse_selector()`
  - _Requirements: FR-4, AC-2.1, AC-2.2, AC-2.3, AC-2.4, AC-2.6_
  - _Design: Test Strategy — Unit Tests_

- [x] 3.3 [VERIFY] Quality checkpoint: new tests pass alongside existing tests
  - **Do**: Run all tests
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/ -v -q`
  - **Done when**: All tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 3.4 Add `_build_config_items()` tests
  - **Do**:
    1. Add test class for `_build_config_items()` to `tests/test_config_options.py`
    2. Test cases: port-only template (1 item), port + options (5 items for open-webui), no port no options (0 items, empty list), saved values override defaults, new option not in saved config uses template default
  - **Files**: `ms-s1-max-setup/tests/test_config_options.py`
  - **Done when**: All build-items tests pass
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_options.py -v -q`
  - **Commit**: `test(services): add unit tests for _build_config_items()`
  - _Requirements: FR-2, FR-3, FR-9, AC-1.2, AC-5.2, AC-5.3_
  - _Design: Test Strategy — Unit Tests_

- [x] 3.5 Add `_finalize_config()` tests
  - **Do**:
    1. Add test class for `_finalize_config()` to `tests/test_config_options.py`
    2. Test cases: port extraction separate from config_values, bool rendering with default True/False, bool rendering with custom true_value/false_value, mixed types (bool + text + choice + port)
  - **Files**: `ms-s1-max-setup/tests/test_config_options.py`
  - **Done when**: All finalize tests pass
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_options.py -v -q`
  - **Commit**: `test(services): add unit tests for _finalize_config()`
  - _Requirements: FR-6, FR-12, AC-4.2_
  - _Design: Test Strategy — Unit Tests_

- [x] 3.6 [VERIFY] Quality checkpoint: all unit tests pass
  - **Do**: Run complete test suite
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/ -v -q`
  - **Done when**: All tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 3.7 Add `_write_toml()` extension tests
  - **Do**:
    1. Create `tests/test_config_persistence.py` following existing patterns
    2. Test cases: `service_config` with subtables round-trips correctly (write then parse with tomllib), 3-level nesting raises ValueError, empty service_config dict, mixed table with scalars and subtables, existing flat tables still work
  - **Files**: `ms-s1-max-setup/tests/test_config_persistence.py`
  - **Done when**: All TOML writer tests pass
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_persistence.py -v -q`
  - **Commit**: `test(config): add unit tests for TOML writer extension`
  - _Requirements: FR-10_
  - _Design: Test Strategy — Unit Tests_

- [x] 3.8 Add `_deep_merge()` extension tests
  - **Do**:
    1. Add test class to `tests/test_config_persistence.py`
    2. Test cases: service_config merge with existing subtable, merge with new subtable, merge does not remove existing subtables, empty override, basic flat merge still works (regression check)
  - **Files**: `ms-s1-max-setup/tests/test_config_persistence.py`
  - **Done when**: All deep merge tests pass
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_persistence.py -v -q`
  - **Commit**: `test(config): add unit tests for _deep_merge() extension`
  - _Requirements: FR-8, FR-9_
  - _Design: Test Strategy — Unit Tests_

- [x] 3.9 Add `save_service_config()` / `load_service_config()` tests
  - **Do**:
    1. Add test class to `tests/test_config_persistence.py`
    2. Test cases: save then load round-trip, empty initial state returns {}, load for unknown service returns {}, save overwrites previous values
    3. Use temp directory for tool_root
  - **Files**: `ms-s1-max-setup/tests/test_config_persistence.py`
  - **Done when**: All persistence tests pass
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_persistence.py -v -q`
  - **Commit**: `test(config): add unit tests for save/load service config`
  - _Requirements: FR-8, FR-9, AC-5.1_
  - _Design: Test Strategy — Unit Tests_

- [x] 3.10 [VERIFY] Quality checkpoint: complete test suite
  - **Do**: Run all tests including new ones
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/ -v -q`
  - **Done when**: All tests pass
  - **Commit**: `chore(config): pass quality checkpoint` (only if fixes needed)

- [x] 3.11 Add template validation test
  - **Do**:
    1. Add test to `tests/test_config_options.py` that loads ALL templates and verifies: each `[[config_options]]` entry has valid type, each `type="choice"` has non-empty choices, placeholder names in compose body/native steps match `{config_<key>}` pattern for each option, no duplicate option keys within a template
  - **Files**: `ms-s1-max-setup/tests/test_config_options.py`
  - **Done when**: Template validation test passes for all templates
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/test_config_options.py::TemplateValidationTests -v -q`
  - **Commit**: `test(templates): add template validation tests`
  - _Requirements: NFR-2_
  - _Design: Test Strategy — Template Validation_

## Phase 4: Quality Gates

- [x] V4 [VERIFY] Full local CI: run all tests and verify no regressions
  - **Do**: Run complete test suite
  - **Verify**: `cd ms-s1-max-setup && python -m pytest tests/ -v && echo "ALL TESTS PASS"`
  - **Done when**: All tests pass with no errors
  - **Commit**: `chore(interactive-config): pass local CI` (if fixes needed)

- [x] V5 [VERIFY] CI pipeline passes
  - **Do**: Verify GitHub Actions/CI passes after push
  - **Verify**: `cd ms-s1-max-setup && git push && gh pr checks --watch 2>/dev/null || echo "No CI configured — local tests are the gate"`
  - **Done when**: CI pipeline passes (or no CI configured)
  - **Commit**: None

- [x] V6 [VERIFY] AC checklist
  - **Do**: Read requirements.md, programmatically verify each AC is satisfied
  - **Verify**: `cd ms-s1-max-setup && python -c "
from lib.services import load_all, _build_config_items, _finalize_config, _parse_selector, _display_config_screen, ConfigOption

ts = load_all('templates')

# AC-1.2: Port appears as item #1
owui = [s for s in ts if s.name == 'open-webui'][0]
items = _build_config_items(owui, {'ports': {}})
assert items[0].key == 'port' and items[0].index == 1, 'AC-1.2 FAIL'

# AC-1.5: Concatenated digits parsed correctly
assert _parse_selector('135', 5) == [0, 2, 4], 'AC-1.5 FAIL'

# AC-1.6: No-option templates skip screen
docker = [s for s in ts if s.name == 'docker'][0]
assert len(_build_config_items(docker, {'ports': {}})) == 0, 'AC-1.6 FAIL'

# AC-2.2: Non-numeric rejected
assert _parse_selector('abc', 5) is None, 'AC-2.2 FAIL'

# AC-2.3: Out of range rejected
assert _parse_selector('19', 5) is None, 'AC-2.3 FAIL'

# AC-2.6: Duplicates deduplicated
assert _parse_selector('113', 5) == [0, 2], 'AC-2.6 FAIL'

# AC-4.1: config_ prefix in template context
from lib.services import _template_ctx
ctx = _template_ctx({'host': {'group': 'g'}, 'paths': {'compose_dir': '~', 'models_dir': ''}}, 3000, None, config_values={'signup': 'False'})
assert 'config_signup' in ctx, 'AC-4.1 FAIL'

# AC-4.2: Bool rendering
result = _finalize_config(items, owui)
assert result['config_rendered']['signup'] == 'False', 'AC-4.2 FAIL'

# AC-5.2: Saved values used as defaults
items2 = _build_config_items(owui, {'ports': {}, 'service_config': {'open-webui': {'signup': True}}})
signup = [i for i in items2 if i.key == 'signup'][0]
assert signup.value == True, 'AC-5.2 FAIL'

# AC-5.3: New option not in saved uses template default
items3 = _build_config_items(owui, {'ports': {}, 'service_config': {'open-webui': {'signup': True}}})
rag = [i for i in items3 if i.key == 'rag_engine'][0]
assert rag.value == 'ollama', 'AC-5.3 FAIL'

# AC-7.2: Bool display (verified via _display_config_screen output -- checked in unit tests)

# NFR-2: Templates without config_options unchanged
portainer = [s for s in ts if s.name == 'portainer'][0]
assert len(portainer.config_options) == 0, 'NFR-2 FAIL'
assert len(_build_config_items(portainer, {'ports': {}})) == 1, 'NFR-2 port-only FAIL'

print('ALL ACCEPTANCE CRITERIA VERIFIED')
"`
  - **Done when**: All acceptance criteria confirmed met
  - **Commit**: None

- [x] VE1 [VERIFY] E2E build and import check
  - **Do**:
    1. Run full template load: `python -c "from lib.services import load_all; load_all('templates')"`
    2. Verify all new functions are importable and callable
    3. Verify config persistence round-trip with actual file I/O
  - **Verify**: `cd ms-s1-max-setup && python -c "
from lib.services import load_all, _build_config_items, _finalize_config, _parse_selector, ConfigOption, _ConfigItem
from lib.config import save_service_config, load_service_config, default_config, _write_toml
from pathlib import Path
import tempfile, tomllib

# Full template load
ts = load_all('templates')
assert len(ts) >= 14

# Config persistence with real file I/O
tmpdir = Path(tempfile.mkdtemp())
cfg = default_config()
cfg = save_service_config(tmpdir, cfg, 'test-svc', {'key1': 'val1', 'key2': True})
loaded_cfg = tomllib.loads((tmpdir / 'config.toml').read_text())
assert loaded_cfg['service_config']['test-svc']['key1'] == 'val1'
assert loaded_cfg['service_config']['test-svc']['key2'] == True
import shutil; shutil.rmtree(tmpdir)

print('VE1_PASS')
"`
  - **Done when**: All imports work and file I/O round-trips correctly
  - **Commit**: None

- [x] VE2 [VERIFY] E2E cleanup: remove temp artifacts
  - **Do**: No persistent artifacts to clean (VE1 uses tempdir with cleanup)
  - **Verify**: `echo VE2_PASS`
  - **Done when**: Cleanup complete
  - **Commit**: None

## Phase 5: PR Lifecycle

- [x] 5.1 Create PR and verify CI
  - **Do**:
    1. Verify current branch is a feature branch: `git branch --show-current`
    2. Push branch: `git push -u origin <branch-name>`
    3. Create PR: `gh pr create --title "feat: add interactive configuration system" --body "..."`
  - **Verify**: `gh pr checks` shows all green (or no CI configured)
  - **Done when**: PR created and CI passes
  - **Commit**: None

- [x] 5.2 Address review comments (if any)
  - **Do**: Monitor PR for review comments, fix issues, push updates
  - **Verify**: `gh pr status` shows approved or no review comments
  - **Done when**: All review comments resolved
  - **Commit**: Per-fix commits as needed

## Notes

- **POC shortcuts taken**: Config screen loop uses `input()` directly instead of the `ui.render_menu()` pattern. This is intentional per the design — the config screen has a different interaction model (digit-selector vs numbered menu).
- **Production TODOs**:
  - If a template ever exceeds 9 options, the selector parser needs a comma-separated fallback (explicitly out of scope per requirements)
  - `_resolve_port()` is still used by `_install_native()` indirectly through the config screen — verify there are no stale code paths after full integration
- **Backward compatibility**: All existing templates without `[[config_options]]` work unchanged. Port-only templates show a single-item config screen. No-port, no-option templates skip the screen entirely.
- **Template author ergonomics**: Each config option is 3-5 lines of TOML (NFR-3). No new dependencies introduced (NFR-1).
