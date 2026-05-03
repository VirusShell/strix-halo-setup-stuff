# Design: Interactive Configuration System

## Overview

Templates declare `[[config_options]]` entries that are parsed into a `config_options` field on `ServiceTemplate`. At install time, a config screen renders all options (port as #1, then config options in order), accepts selector input, prompts selected items with type-appropriate UI, merges values into `_template_ctx()` and `body.format()`, and persists them under `[service_config.<name>]` in `config.toml`.

## Architecture

```mermaid
graph TB
    subgraph Template["Template TOML"]
        CO["[[config_options]]"]
        DP["default_port"]
    end

    subgraph Parsing["_parse_template()"]
        CO --> P["ConfigOption list"]
        DP --> SYN["Synthesized port item"]
    end

    subgraph ConfigScreen["Config Screen (services.py)"]
        P --> RCS["render_config_screen()"]
        SYN --> RCS
        SAVED["config.toml<br>[service_config.*]"] --> RCS
        RCS --> INPUT["parse_selector()"]
        INPUT --> PROMPT["prompt_config_option()"]
        PROMPT --> VALUES["resolved values dict"]
    end

    subgraph Persistence["config.py"]
        VALUES --> SAVE["save_service_config()"]
        SAVE --> SAVED
    end

    subgraph Substitution["Template Context"]
        VALUES --> CTX["_template_ctx()"]
        CTX --> BODY["compose body.format()"]
        CTX --> STEPS["native steps"]
        CTX --> NOTES["post_install_notes"]
    end
```

## Data Structures

### `ConfigOption` dataclass

```python
@dataclass
class ConfigOption:
    key: str                           # unique within template; becomes config_<key> placeholder
    label: str                         # display label in config screen
    type: str                          # "text" | "bool" | "choice" | "port"
    default: str | int | bool          # template default value
    choices: list[str] | None = None   # required when type="choice"
    true_value: str = "True"           # bool rendering for template substitution
    false_value: str = "False"         # bool rendering for template substitution
```

### `ServiceTemplate` addition

```python
@dataclass
class ServiceTemplate:
    # ... existing fields ...
    config_options: list[ConfigOption] = field(default_factory=list)  # NEW
```

### Config screen item (internal, not persisted)

Port is NOT a `ConfigOption`. It's synthesized into the display list at render time.

```python
@dataclass
class _ConfigItem:
    """Unified display item for the config screen. Internal to the config screen flow."""
    index: int           # 1-based display number
    label: str
    key: str             # "port" for synthesized port, config option key otherwise
    type: str            # "port", "text", "bool", "choice"
    value: ...           # current value (may be saved override or template default)
    option: ConfigOption | None  # None for synthesized port
```

## Components

### 1. Template Parsing — `_parse_template()` in `services.py`

Reads `config_options` from TOML array-of-tables into `ConfigOption` list.

```python
# In _parse_template(), after existing field extraction:
raw_options = data.get("config_options", [])
config_options = [_parse_config_option(opt, path) for opt in raw_options]
# Pass to ServiceTemplate constructor:
#   config_options=config_options
```

```python
def _parse_config_option(raw: dict, template_path: Path) -> ConfigOption:
    """Validate and construct a ConfigOption from a [[config_options]] table."""
    required = ("key", "label", "type", "default")
    for field in required:
        if field not in raw:
            raise KeyError(f"config_option missing '{field}' in {template_path.name}")
    opt_type = raw["type"]
    if opt_type not in ("text", "bool", "choice", "port"):
        raise ValueError(f"config_option type must be text|bool|choice|port, got '{opt_type}'")
    if opt_type == "choice" and not raw.get("choices"):
        raise ValueError(f"config_option '{raw['key']}' type=choice requires 'choices' list")
    return ConfigOption(
        key=raw["key"],
        label=raw["label"],
        type=raw["type"],
        default=raw["default"],
        choices=raw.get("choices"),
        true_value=raw.get("true_value", "True"),
        false_value=raw.get("false_value", "False"),
    )
```

### 2. Config Screen Rendering — `_run_config_screen()` in `services.py`

Single function that handles the full config screen lifecycle: build items, display, accept input, prompt selected options, return final values.

```python
def _run_config_screen(
    svc: ServiceTemplate,
    cfg: dict,
    tool_root: Path,
    *,
    is_redeploy: bool = False,
) -> dict | None:
    """Show the config screen, prompt for changes, return resolved values.

    Returns a dict with:
      - "port": int | None (resolved port value)
      - "config_values": dict[str, str|int|bool] (keyed by option key, raw values)
      - "config_rendered": dict[str, str] (keyed by config_<key>, rendered for substitution)

    Returns None if the template has no port and no config options (skip screen).
    """
```

**Display format** (AC-7.1 through AC-7.4):

```
Configuration for Open WebUI:

  1. Port ........................ 3000
  2. Signup ...................... No
  3. Default role ................ pending
  4. Autocomplete ................ No
  5. RAG engine .................. ollama

  [a]ll / [d]efaults / numbers to change: _
```

**Implementation outline:**

```python
def _run_config_screen(svc, cfg, tool_root, *, is_redeploy=False):
    items = _build_config_items(svc, cfg)
    if not items:
        return None  # AC-1.6

    while True:
        _display_config_screen(svc.display_name, items)
        raw = input("  [a]ll / [d]efaults / numbers to change: ").strip().lower()

        if raw in ("", "d"):
            break  # accept defaults

        if raw == "a":
            selected = list(range(len(items)))
        else:
            selected = _parse_selector(raw, len(items))
            if selected is None:
                continue  # validation failed, re-display

        for idx in selected:
            items[idx].value = _prompt_for_item(items[idx], svc)

        # After prompting, re-display to confirm; loop continues
        # (user sees updated values and can accept or change more)

    return _finalize_config(items, svc)
```

### 3. Selector Input Parsing — `_parse_selector()` in `services.py`

```python
def _parse_selector(raw: str, count: int) -> list[int] | None:
    """Parse selector input. Returns sorted unique 0-based indices, or None on error.

    Rules (AC-2.1 through AC-2.6):
    - Each character is a digit (single-char per option, <10 options max)
    - Non-numeric chars → reject entire input
    - Digits outside 1..count → reject, naming invalid entries
    - Duplicates silently deduplicated
    """
    if not raw:
        return None
    for ch in raw:
        if not ch.isdigit():
            ui.warn(f"Invalid input '{raw}' — enter 'a', 'd', or option numbers (e.g., '13').")
            return None
    indices = sorted(set(int(ch) for ch in raw))
    invalid = [str(i) for i in indices if i < 1 or i > count]
    if invalid:
        ui.warn(f"No option {', '.join(invalid)} — valid range is 1..{count}.")
        return None
    return [i - 1 for i in indices]  # 0-based
```

### 4. Type-Appropriate Prompting — `_prompt_for_item()` in `services.py`

```python
def _prompt_for_item(item: _ConfigItem, svc: ServiceTemplate) -> ...:
    """Prompt the user for a new value, dispatching by type."""
    if item.type == "port":
        return ui.prompt_port(f"  {item.label}", default=item.value)
    if item.type == "bool":
        return ui.prompt_yes_no(f"  {item.label}?", default=item.value)
    if item.type == "choice":
        return ui.prompt_choice(f"  {item.label}", choices=item.option.choices, default=item.value)
    # type == "text"
    return ui.prompt_text(f"  {item.label}", default=str(item.value))
```

### 5. Value Resolution — `_build_config_items()` in `services.py`

Precedence: saved config.toml value > template default.

```python
def _build_config_items(svc: ServiceTemplate, cfg: dict) -> list[_ConfigItem]:
    """Build the ordered list of config items with resolved current values."""
    from . import config as config_mod

    saved = config_mod.load_service_config(cfg, svc.name)
    items: list[_ConfigItem] = []
    idx = 1

    # Synthesized port as item #1 (FR-2)
    if svc.default_port is not None:
        port_saved = cfg.get("ports", {}).get(svc.name)
        items.append(_ConfigItem(
            index=idx, label="Port", key="port", type="port",
            value=port_saved or svc.default_port, option=None,
        ))
        idx += 1

    # Config options in declaration order
    for opt in svc.config_options:
        value = saved.get(opt.key, opt.default)
        items.append(_ConfigItem(
            index=idx, label=opt.label, key=opt.key, type=opt.type,
            value=value, option=opt,
        ))
        idx += 1

    return items
```

### 6. Template Context Integration

**`_template_ctx()` signature change** — add `config_values` parameter:

```python
def _template_ctx(
    cfg: dict, port: int | None, template_vars: dict | None = None,
    *, state: dict | None = None, backends: list[dict] | None = None,
    config_values: dict[str, str] | None = None,  # NEW
) -> dict:
    # ... existing context building ...
    # After vars are merged, add config values with config_ prefix:
    if config_values:
        for key, rendered in config_values.items():
            ctx[f"config_{key}"] = rendered
    return ctx
```

**Bool rendering** — in `_finalize_config()`:

```python
def _finalize_config(items: list[_ConfigItem], svc: ServiceTemplate) -> dict:
    """Convert config items into the return dict for install flow."""
    port = None
    config_values: dict[str, ...] = {}
    config_rendered: dict[str, str] = {}

    for item in items:
        if item.key == "port":
            port = item.value
            continue
        config_values[item.key] = item.value
        if item.type == "bool" and item.option:
            config_rendered[item.key] = (
                item.option.true_value if item.value else item.option.false_value
            )
        else:
            config_rendered[item.key] = str(item.value)

    return {
        "port": port,
        "config_values": config_values,     # raw, for persistence
        "config_rendered": config_rendered,  # string, for substitution
    }
```

**`compose.install_compose_service()` integration** — accept and merge config values:

```python
def install_compose_service(
    svc, tool_root: Path, cfg: dict, port: int | None, state: dict,
    *, config_rendered: dict[str, str] | None = None,  # NEW
) -> tuple[bool, dict]:
    # ... existing code ...
    # At line 112, change body.format() to include config values:
    fmt_kwargs = {
        "port": port if port is not None else "",
        "compose_dir": str(compose_dir),
        "infra_root": str(compose_dir.parent),
        "home": home,
        "secret_hex": secrets.token_hex(32),
    }
    if config_rendered:
        for key, val in config_rendered.items():
            fmt_kwargs[f"config_{key}"] = val
    resolved = body.format(**fmt_kwargs)
```

### 7. Persistence — `config.py`

**New functions:**

```python
def save_service_config(
    tool_root: Path, cfg: dict, service_name: str, values: dict,
) -> dict:
    """Save config values under [service_config.<service_name>] in config.toml.

    Values is a flat dict of option key -> raw value (str|int|bool).
    Returns updated cfg.
    """
    cfg.setdefault("service_config", {})[service_name] = dict(values)
    save_config(tool_root, cfg)
    return cfg


def load_service_config(cfg: dict, service_name: str) -> dict:
    """Load saved config values for a service. Returns {} if none saved."""
    return dict(cfg.get("service_config", {}).get(service_name, {}))
```

**TOML writer extension** — `_write_toml()` modification:

The current writer iterates top-level tables and raises `ValueError` on nested dicts within a table. The extension adds one pattern: when a top-level table's value is itself a dict-of-dicts (like `service_config`), emit `[table.subtable]` headers with flat keys underneath.

```python
def _write_toml(path: Path, data: dict, *, header: str = "") -> None:
    out_lines: list[str] = []
    if header:
        out_lines.append(header.rstrip() + "\n")

    # Top-level scalars
    top_scalars = {k: v for k, v in data.items() if not isinstance(v, dict)}
    if top_scalars:
        for k, v in top_scalars.items():
            out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
        out_lines.append("")

    # Tables (one level of nesting)
    for table_name, table in data.items():
        if not isinstance(table, dict):
            continue

        # Check if this is a table-of-tables (service_config pattern)
        has_subtables = any(isinstance(v, dict) for v in table.values())
        has_scalars = any(not isinstance(v, dict) for v in table.values())

        if has_subtables and has_scalars:
            # Mixed: emit flat scalars under [table], then subtables
            out_lines.append(f"[{_toml_key(table_name)}]")
            for k, v in table.items():
                if not isinstance(v, dict):
                    out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
            out_lines.append("")
            for sub_name, sub in table.items():
                if isinstance(sub, dict):
                    out_lines.append(f"[{_toml_key(table_name)}.{_toml_key(sub_name)}]")
                    for k, v in sub.items():
                        if isinstance(v, dict):
                            raise ValueError(
                                f"Nested table [{table_name}.{sub_name}.{k}] too deep."
                            )
                        out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
                    out_lines.append("")
        elif has_subtables:
            # Pure table-of-tables (service_config with no top-level scalars)
            for sub_name, sub in table.items():
                if not isinstance(sub, dict):
                    continue
                out_lines.append(f"[{_toml_key(table_name)}.{_toml_key(sub_name)}]")
                for k, v in sub.items():
                    if isinstance(v, dict):
                        raise ValueError(
                            f"Nested table [{table_name}.{sub_name}.{k}] too deep."
                        )
                    out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
                out_lines.append("")
        else:
            # Flat table (existing behavior)
            out_lines.append(f"[{_toml_key(table_name)}]")
            for k, v in table.items():
                out_lines.append(f"{_toml_key(k)} = {_toml_scalar(v)}")
            out_lines.append("")

    path.write_text("\n".join(out_lines), encoding="utf-8")
```

**config.toml after save:**

```toml
[ports]
open-webui = 3000

[service_config.open-webui]
signup = false
default_role = "pending"
autocomplete = false
rag_engine = "ollama"

[service_config.n8n]
timezone = "UTC"
protocol = "http"
```

**`default_config()` update:**

```python
def default_config() -> dict:
    return {
        # ... existing ...
        "service_config": {},  # NEW — per-service config options
    }
```

**`_deep_merge()` update** — needs to handle the `service_config` table-of-tables:

```python
def _deep_merge(base: dict, override: dict) -> dict:
    result = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.items()}
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            # For table-of-tables (service_config), deep-merge each subtable
            for sk, sv in v.items():
                if isinstance(sv, dict) and isinstance(result[k].get(sk), dict):
                    result[k][sk].update(sv)
                else:
                    result[k][sk] = sv
        else:
            result[k] = v
    return result
```

### 8. Port Collision Handling

Port collision is checked AFTER the config screen, before the install confirmation prompt.

**For `default_port` (item #1):** The existing `_resolve_port()` is replaced by the config screen's port item. Collision check runs post-screen.

**For `type = "port"` config options:** Same collision check loop.

```python
def _check_port_collisions(
    items: list[_ConfigItem],
    svc: ServiceTemplate,
    cfg: dict,
    tool_root: Path,
    *,
    is_redeploy: bool = False,
) -> list[_ConfigItem]:
    """Check all port-type items for collisions. Prompts for alternatives.

    Modifies items in place and returns them. Skips checks during redeploy (AC-6.4).
    """
    if is_redeploy:
        return items

    from . import config as config_mod

    for item in items:
        if item.type != "port":
            continue
        port = item.value
        if not detect.port_in_use(port):
            continue
        holder = detect.what_uses_port(port)
        holder_note = f" (held by: {holder})" if holder else ""
        ui.warn(f"Port {port} is already in use{holder_note}.")
        while True:
            new_port = ui.prompt_port(
                f"Choose an alternative port for {item.label}",
                default=port,
            )
            if new_port == port or not detect.port_in_use(new_port):
                item.value = new_port
                break
            ui.warn(f"Port {new_port} is also in use.")

        # Save port override for the primary port
        if item.key == "port":
            config_mod.set_port_override(tool_root, cfg, svc.name, item.value)

    return items
```

## Data Flow

```mermaid
sequenceDiagram
    participant User
    participant install_service
    participant config_screen as _run_config_screen
    participant config_py as config.py
    participant template_ctx as _template_ctx
    participant compose as compose.py

    User->>install_service: select service
    install_service->>config_py: load_service_config(cfg, svc.name)
    install_service->>config_screen: _run_config_screen(svc, cfg, tool_root)
    config_screen->>config_screen: _build_config_items (merge saved + defaults)
    config_screen->>User: display numbered options
    User->>config_screen: selector input ("13" or "a" or "d")
    config_screen->>User: type-specific prompts
    config_screen->>config_screen: _finalize_config → {port, config_values, config_rendered}
    config_screen->>install_service: return result
    install_service->>install_service: _check_port_collisions
    install_service->>User: "Install?" prompt
    User->>install_service: yes
    install_service->>template_ctx: _template_ctx(cfg, port, vars, config_values=rendered)
    install_service->>compose: install_compose_service(svc, ..., config_rendered=rendered)
    compose->>compose: body.format(**fmt_kwargs including config_*)
    install_service->>config_py: save_service_config(tool_root, cfg, svc.name, values)
    install_service->>config_py: mark_installed(...)
```

## Modified `install_service()` Flow

Current flow (Path A, lines 414-460 of `services.py`):
```
1. _resolve_port()
2. Check required_ports
3. "Install?" prompt
4. Dispatch installer
5. Show post_install_notes
6. mark_installed()
```

New flow:
```
1. _run_config_screen()           ← NEW (replaces _resolve_port)
   - Returns {port, config_values, config_rendered} or None
2. _check_port_collisions()       ← NEW (covers port + type=port options)
3. Check required_ports           (unchanged, but Traefik moves 80/443 to config_options)
4. "Install?" prompt              (unchanged)
5. Dispatch installer             (pass config_rendered to compose installer)
6. Show post_install_notes        (config values in template_ctx)
7. save_service_config()          ← NEW
8. mark_installed()               (unchanged)
```

**Integration points in `install_service()`:**

```python
def install_service(svc, tool_root, cfg, state, *, templates=None):
    # ... Path B/C handling unchanged ...

    # Path A — replace lines 414-415 (_resolve_port call)
    is_redeploy = locals().get("is_redeploy", False)

    screen_result = _run_config_screen(svc, cfg, tool_root, is_redeploy=is_redeploy)
    if screen_result is not None:
        port = screen_result["port"]
        config_values = screen_result["config_values"]
        config_rendered = screen_result["config_rendered"]
    else:
        port = None
        config_values = {}
        config_rendered = {}

    # Port collision checks (replaces existing _resolve_port collision logic)
    # _check_port_collisions runs on all port-type items including synthesized port

    # required_ports check — unchanged (line 416-428), but Traefik moves ports out

    if not ui.prompt_yes_no(f"Install {svc.display_name}?", default=False):
        return False, state

    # Dispatch — pass config_rendered to compose installer
    if svc.install_method == "docker-compose":
        ok, state = compose.install_compose_service(
            svc, tool_root, cfg, port, state,
            config_rendered=config_rendered,  # NEW
        )
    elif svc.install_method == "native":
        ok = _install_native(svc, port, cfg, config_rendered=config_rendered)  # NEW param
    # ... distrobox unchanged ...

    # After successful install, persist config
    if ok and config_values:
        config_mod.save_service_config(tool_root, cfg, svc.name, config_values)

    # post_install_notes — add config_rendered to template_ctx
    if ok and svc.post_install_notes:
        rendered = svc.post_install_notes.format(
            **_template_ctx(cfg, port, svc.vars, state=state,
                          backends=svc.backends, config_values=config_rendered)
        )
```

**Redeploy path** (Path B, action "2") — line 396-410: no structural change. The `is_redeploy=True` flag flows through to `_run_config_screen()` which loads saved config as defaults, and to `_check_port_collisions()` which skips checks.

## Technical Decisions

| Decision | Options Considered | Choice | Rationale |
|----------|-------------------|--------|-----------|
| Config screen location | New module vs. inline in services.py | Inline in `services.py` | Config screen is tightly coupled to `install_service()` flow; separate module would fragment the install logic for no reuse benefit |
| Port in config screen | Make port a ConfigOption vs. synthesize | Synthesize | Preserves `{port}` placeholder (no rename to `{config_port}`), existing `ports.<name>` persistence, and backward compat |
| TOML writer extension | Extend `_write_toml()` vs. flat key encoding | Extend writer | `[service_config.open-webui]` is human-readable TOML; flat encoding (`open-webui.signup`) is awkward |
| Config display loop | One-shot (accept or abort) vs. loop | Loop with re-display | User sees updated values after prompting; can change more or accept. Better UX per AC-1.3/1.4 |
| `_ConfigItem` scope | Public dataclass vs. private | Private (underscore prefix) | Only used within config screen functions; no external API needed |
| Bool default rendering | Always True/False vs. per-option override | Per-option with True/False default | Docker images vary: some want `True`, others `true`, others `1`. Template author controls via `true_value`/`false_value` |
| `_deep_merge` update | Recursive merge vs. special-case service_config | Extend existing one-level merge to handle dict-of-dicts | Minimal change; service_config is the only table-of-tables and the pattern won't recur |

## File Structure

| File | Action | Purpose |
|------|--------|---------|
| `lib/services.py` | Modify | Add `ConfigOption` dataclass, `_ConfigItem`, `_run_config_screen()`, `_build_config_items()`, `_display_config_screen()`, `_parse_selector()`, `_prompt_for_item()`, `_finalize_config()`, `_check_port_collisions()`, `_parse_config_option()`. Modify `_parse_template()`, `install_service()`, `_install_native()`, `_template_ctx()`, `ServiceTemplate` |
| `lib/config.py` | Modify | Add `save_service_config()`, `load_service_config()`. Modify `_write_toml()`, `default_config()`, `_deep_merge()` |
| `lib/compose.py` | Modify | Add `config_rendered` kwarg to `install_compose_service()`, merge into `body.format()` |
| `templates/docker-compose/open-webui.toml` | Modify | Add `[[config_options]]` entries, update compose body placeholders |
| `templates/docker-compose/n8n.toml` | Modify | Add `[[config_options]]` entries, update compose body |
| `templates/docker-compose/traefik.toml` | Modify | Move 80/443 from `required_ports` to `[[config_options]]` type=port, update compose body |
| `templates/docker-compose/netdata.toml` | Modify | Add hostname `[[config_options]]` entry, update compose body |
| `templates/native/textgen-full.toml` | Modify | Move `api_port` from `[vars]` to `[[config_options]]` type=port |
| `templates/native/textgen-gguf.toml` | Modify | Move `api_port` from `[vars]` to `[[config_options]]` type=port |

## Template Schema Examples

### Open WebUI — full example with all option types

```toml
[[config_options]]
key = "signup"
label = "Enable signup"
type = "bool"
default = false

[[config_options]]
key = "default_role"
label = "Default user role"
type = "choice"
default = "pending"
choices = ["pending", "user", "admin"]

[[config_options]]
key = "autocomplete"
label = "Autocomplete generation"
type = "bool"
default = false

[[config_options]]
key = "rag_engine"
label = "RAG embedding engine"
type = "choice"
default = "ollama"
choices = ["ollama", "openai"]
```

Compose body changes:
```yaml
    environment:
      - WEBUI_SECRET_KEY={secret_hex}
      - WEBUI_AUTH=True
      - DEFAULT_USER_ROLE={config_default_role}
      - ENABLE_SIGNUP={config_signup}
      - RAG_EMBEDDING_ENGINE={config_rag_engine}
      - OLLAMA_BASE_URL=http://host.docker.internal:11434
      - ENABLE_AUTOCOMPLETE_GENERATION={config_autocomplete}
```

### n8n — auto-derived WEBHOOK_URL

```toml
[[config_options]]
key = "protocol"
label = "Protocol"
type = "choice"
default = "http"
choices = ["http", "https"]

[[config_options]]
key = "hostname"
label = "Hostname"
type = "text"
default = "localhost"

[[config_options]]
key = "timezone"
label = "Timezone"
type = "text"
default = "UTC"
```

Compose body — WEBHOOK_URL uses `{config_protocol}`, `{config_hostname}`, `{port}`:
```yaml
    environment:
      - N8N_HOST={config_hostname}
      - N8N_PORT=5678
      - N8N_PROTOCOL={config_protocol}
      - WEBHOOK_URL={config_protocol}://{config_hostname}:{port}/
      - GENERIC_TIMEZONE={config_timezone}
```

### Traefik — ports as config options

```toml
# Remove: required_ports = [80, 443]
# Keep: default_port = 8080 (dashboard, synthesized as item #1)

[[config_options]]
key = "http_port"
label = "HTTP port"
type = "port"
default = 80

[[config_options]]
key = "https_port"
label = "HTTPS port"
type = "port"
default = 443
```

Compose body:
```yaml
    command:
      - "--api.insecure=true"
      - "--providers.docker=true"
      - "--providers.docker.exposedbydefault=false"
      - "--entrypoints.web.address=:{config_http_port}"
      - "--entrypoints.websecure.address=:{config_https_port}"
    ports:
      - "{config_http_port}:{config_http_port}"
      - "{config_https_port}:{config_https_port}"
      - "{port}:8080"
```

### Netdata — hostname with auto-detection default

The template default uses a static string. At runtime, `_build_config_items()` detects the system hostname and uses it as the default when no saved value exists.

```toml
[[config_options]]
key = "hostname"
label = "Display hostname"
type = "text"
default = "__auto__"
```

Special handling in `_build_config_items()`:
```python
# For netdata hostname auto-detection
if opt.key == "hostname" and opt.default == "__auto__":
    import socket
    effective_default = socket.gethostname()
```

Compose body:
```yaml
    hostname: {config_hostname}
```

### TextGen Full — api_port moves from vars to config_options

```toml
[vars]
textgen_root = "{home}/ai-stack/textgen"
textgen_repo = "https://github.com/oobabooga/textgen.git"
# REMOVED: api_port = "5000"  — now a config option

[[config_options]]
key = "api_port"
label = "API port"
type = "port"
default = 5000
```

Step references change from `{api_port}` to `{config_api_port}`:
```toml
[[native.steps]]
write_file = "{textgen_root}/textgen/user_data/CMD_FLAGS.txt"
content = """--no-mmap
--api
--listen --listen-port {port}
--api-port {config_api_port}"""
```

Post-install notes:
```
OpenAI-compatible API:
  http://localhost:{config_api_port}/v1
```

TextGen GGUF gets the same change.

## Error Handling

| Error Scenario | Handling Strategy | User Impact |
|----------------|-------------------|-------------|
| Undefined `{config_*}` placeholder in template | Catch `KeyError` in `str.format()`, emit error naming key and template (AC-4.4) | Clear error message, install aborted |
| Template `[[config_options]]` missing required field | `_parse_config_option()` raises `KeyError` → caught in `load_all()` → template skipped with error message | Template doesn't appear in menu; error logged |
| Invalid option type in template | `_parse_config_option()` raises `ValueError` → same handling | Same as above |
| `choice` type without `choices` list | Explicit check in `_parse_config_option()` → `ValueError` | Same as above |
| TOML writer encounters 3+ nesting levels | `ValueError` raised by extended `_write_toml()` | Should never happen — only `service_config` uses 2-level nesting |
| `_deep_merge` with new service_config shape | Extended to handle dict-of-dicts; no crash on first run (empty `service_config` default) | Transparent |
| Port collision on type=port config option | Same prompt loop as existing `_resolve_port()` | User prompted for alternative |

## Edge Cases

- **Template with no `[[config_options]]` and no `default_port`**: `_build_config_items()` returns empty list → `_run_config_screen()` returns `None` → config screen skipped entirely (AC-1.6). Examples: docker.toml, distrobox.toml.
- **Template with only `default_port`, no `[[config_options]]`**: Config screen shows single item (Port). Behavior matches current UX but in the config screen format. Examples: portainer.toml, anythingllm.toml.
- **New option added to template after first install**: Saved config doesn't have the key → `_build_config_items` uses template default for that option (AC-5.3).
- **Saved option removed from template**: Saved value ignored (not in `config_options` list → not rendered → not in `_finalize_config()` output). Orphaned key harmless in config.toml.
- **Uninstall**: Does NOT remove `[service_config.*]` section (AC-5.4). User can reinstall with same settings.
- **`__auto__` hostname default**: Only honored when no saved value exists. If user previously set a hostname and the template is updated, saved value wins.
- **Variant group (textgen)**: Each variant has its own `config_options` and its own `[service_config.textgen-full]` / `[service_config.textgen-gguf]` section. Config is per-template-name, not per-variant-group.
- **Empty `config_rendered` dict**: When no config options exist, empty dict is passed to `body.format()`. No `config_*` keys injected → existing templates work unchanged (backward compat).

## Test Strategy

### Unit Tests

- `_parse_config_option()`: valid input, missing required fields, invalid type, choice without choices
- `_parse_selector()`: valid digits, "a", "d", empty, non-numeric, out-of-range, duplicates
- `_build_config_items()`: port-only template, port+options, no port no options, saved values override defaults, new option not in saved
- `_finalize_config()`: bool rendering with default true/false, custom true_value/false_value, port extraction, mixed types
- `_write_toml()` extension: `service_config` with subtables round-trips correctly, 3-level nesting raises ValueError
- `_deep_merge()`: service_config merge with existing + new subtable
- `load_service_config()` / `save_service_config()`: save then load round-trip, empty initial state

### Integration Tests

- Full `install_service()` path with mocked UI input: verify config values appear in generated compose YAML
- Redeploy path: verify saved values used as defaults

### Template Validation (manual)

- Each template with `[[config_options]]` loads without error
- Placeholder names in compose body/steps match `config_<key>` pattern
- Bool defaults produce correct Docker env var strings

## Performance Considerations

- Config screen is pure in-memory operations — no I/O until user commits (NFR-4)
- `load_service_config()` reads from already-loaded `cfg` dict — no additional disk read
- `save_service_config()` writes once after install completes — same pattern as existing `mark_installed()`

## Security Considerations

- No sensitive values stored in `[[config_options]]` — passwords and secrets continue using `{secret_hex}` auto-generation (out of scope per requirements)
- Port validation uses existing `prompt_port()` range check (1-65535)
- Config values pass through `str.format()` — no shell injection risk since compose bodies are written to files, not executed as shell commands

## Existing Patterns to Follow

- `ServiceTemplate` field additions follow existing pattern (optional field with default_factory or None)
- `_parse_template()` field extraction follows `data.get(key, default)` pattern
- State mutations (`save_service_config`) follow existing `mark_installed` pattern: mutate dict + save immediately
- Error handling in template parsing follows existing `try/except` in `load_all()`
- Private helper naming follows `_underscore` convention used throughout services.py
- `_template_ctx()` accumulation pattern: build ctx dict, merge vars, now merge config_values — same layering approach

## Implementation Steps

1. Add `ConfigOption` dataclass and `config_options` field to `ServiceTemplate` in `services.py`
2. Add `_parse_config_option()` and wire into `_parse_template()`
3. Extend `_write_toml()` in `config.py` to support `[table.subtable]` pattern
4. Update `_deep_merge()` and `default_config()` in `config.py` for `service_config`
5. Add `save_service_config()` and `load_service_config()` to `config.py`
6. Add `_ConfigItem`, `_build_config_items()`, `_display_config_screen()`, `_parse_selector()`, `_prompt_for_item()`, `_finalize_config()` to `services.py`
7. Add `_run_config_screen()` and `_check_port_collisions()` to `services.py`
8. Modify `_template_ctx()` to accept and merge `config_values`
9. Modify `install_service()` to use config screen instead of `_resolve_port()`, pass config to installers, save after install
10. Modify `install_compose_service()` in `compose.py` to accept `config_rendered` and merge into `body.format()`
11. Add `[[config_options]]` to open-webui.toml and update its compose body placeholders
12. Add `[[config_options]]` to n8n.toml with WEBHOOK_URL derivation
13. Rework traefik.toml: move 80/443 from `required_ports` to config options
14. Add hostname config option to netdata.toml with `__auto__` default
15. Move `api_port` from `[vars]` to `[[config_options]]` in textgen-full.toml and textgen-gguf.toml
16. Add unit tests for `_parse_selector()`, `_parse_config_option()`, `_write_toml()` extension
