# Requirements: Interactive Configuration System

## Goal

Let service templates declare user-configurable settings (`[[config_options]]`) that are presented in a compact config screen before install, stored in `config.toml`, and substituted into compose bodies, native steps, and post-install notes -- extending the existing port-override pattern to arbitrary settings.

## User Stories

### US-1: Configure a service before install

**As a** user installing a service
**I want to** review and selectively change settings before the install runs
**So that** I get the right configuration without editing files afterward

**Acceptance Criteria:**
- [ ] AC-1.1: After selecting a service to install, a config screen displays all options with current values before the "Install?" prompt
- [ ] AC-1.2: Port (from `default_port`) appears as item #1 when present; `[[config_options]]` items follow in declaration order
- [ ] AC-1.3: Pressing Enter or `d` accepts all shown values and proceeds to install confirmation
- [ ] AC-1.4: Entering `a` prompts through every option sequentially in display order
- [ ] AC-1.5: Entering concatenated digits (e.g., `135`) prompts only items 1, 3, 5 in display order regardless of input order
- [ ] AC-1.6: Templates with zero `[[config_options]]` and no `default_port` skip the config screen entirely

### US-2: Input validation on the config screen selector

**As a** user
**I want** invalid input to be rejected clearly without partial application
**So that** I don't accidentally skip options I intended to change

**Acceptance Criteria:**
- [ ] AC-2.1: Each character in the input is treated as a separate digit (no comma/space parsing needed for <10 options)
- [ ] AC-2.2: Non-numeric input other than `a` and `d` is rejected with an error message
- [ ] AC-2.3: Digits outside the range 1..N are rejected, naming the invalid entries
- [ ] AC-2.4: Invalid input rejects the entire input string -- no options are prompted
- [ ] AC-2.5: After rejection, the config screen re-displays and re-prompts
- [ ] AC-2.6: Duplicate digits in input (e.g., `113`) are deduplicated silently

### US-3: Type-specific prompts for each option type

**As a** user changing a config option
**I want** the prompt to match the option's type (yes/no, pick-from-list, free text, port)
**So that** I can't enter invalid values

**Acceptance Criteria:**
- [ ] AC-3.1: `type = "bool"` uses `prompt_yes_no()` with the current value as default
- [ ] AC-3.2: `type = "choice"` uses `prompt_choice()` showing all `choices` with current value as default
- [ ] AC-3.3: `type = "text"` uses `prompt_text()` with current value as default
- [ ] AC-3.4: `type = "port"` uses `prompt_port()` with current value as default
- [ ] AC-3.5: Port (synthesized from `default_port`) uses `prompt_port()` with the override or template default

### US-4: Config values flow into template substitution

**As a** template author
**I want** config option values available as `{config_<key>}` placeholders
**So that** I can use them in compose bodies, native steps, and post-install notes

**Acceptance Criteria:**
- [ ] AC-4.1: A config option with `key = "signup"` is available as `{config_signup}` in template substitution
- [ ] AC-4.2: Bool values render as the string expected by the target (e.g., `True`/`False` for Docker env vars -- controlled by an optional `true_value`/`false_value` on the option)
- [ ] AC-4.3: Placeholders work in `docker_compose.body`, `native.steps` commands and file content, and `post_install_notes`
- [ ] AC-4.4: An undefined placeholder raises a clear error naming the key and template, not a Python `KeyError` traceback

### US-5: Config values persist across redeploys

**As a** user redeploying a service
**I want** my previously chosen config values to be the defaults shown
**So that** I don't have to re-enter everything

**Acceptance Criteria:**
- [ ] AC-5.1: After install, chosen values are saved to `config.toml` under a `[service_config.<service_name>]` section (or equivalent flat encoding)
- [ ] AC-5.2: On redeploy, saved values replace template defaults in the config screen
- [ ] AC-5.3: Template defaults are used for any option not found in saved config (new option added to template after first install)
- [ ] AC-5.4: Uninstall does NOT remove saved config -- user can reinstall with same settings

### US-6: Port collision detection for all port-type options

**As a** user
**I want** port collision checks to cover extra ports (like TextGen's API port), not just `default_port`
**So that** I don't get a startup failure from a port conflict

**Acceptance Criteria:**
- [ ] AC-6.1: After the config screen, `detect.port_in_use()` runs for every port-type option's chosen value
- [ ] AC-6.2: For `default_port` (item #1), the existing `_resolve_port()` collision-check-and-prompt flow applies
- [ ] AC-6.3: For `type = "port"` config options, collisions trigger a similar prompt loop offering an alternative
- [ ] AC-6.4: During redeploy, port collision checks are skipped (the service was just torn down)

### US-7: Config screen display formatting

**As a** user
**I want** the config screen to be scannable at a glance
**So that** I can quickly decide what to change

**Acceptance Criteria:**
- [ ] AC-7.1: Options displayed as numbered list with dot-leader alignment between label and value
- [ ] AC-7.2: Bool values display as `Yes`/`No`, not `true`/`false`
- [ ] AC-7.3: The prompt line shows available commands: `[a]ll / [d]efaults / numbers to change`
- [ ] AC-7.4: Section header reads `Configuration for <display_name>:`

## Functional Requirements

| ID | Requirement | Priority | Acceptance Criteria |
|----|-------------|----------|---------------------|
| FR-1 | Parse `[[config_options]]` from TOML templates into `ServiceTemplate` | High | Template loads without error; options accessible on dataclass |
| FR-2 | Synthesize port as item #1 from `default_port` (not declared in `[[config_options]]`) | High | Port appears first; existing port-only templates work unchanged |
| FR-3 | Render config screen with numbered options and current values | High | AC-7.1 through AC-7.4 |
| FR-4 | Parse selector input: `d`/Enter, `a`, or concatenated digits | High | AC-1.3 through AC-1.5, AC-2.1 through AC-2.6 |
| FR-5 | Prompt selected options using type-appropriate UI functions | High | AC-3.1 through AC-3.5 |
| FR-6 | Merge config values into `_template_ctx()` with `config_` prefix | High | AC-4.1 through AC-4.4 |
| FR-7 | Pass config values to `compose.install_compose_service()` for `body.format()` | High | Compose body resolves `{config_*}` placeholders |
| FR-8 | Save chosen values to `config.toml` | High | AC-5.1 |
| FR-9 | Load saved values on redeploy and use as defaults | High | AC-5.2, AC-5.3 |
| FR-10 | Extend TOML writer to support `[service_config.<name>]` nested tables OR use flat key encoding | High | Writer does not raise `ValueError` on save |
| FR-11 | Run port collision detection for `type = "port"` options after config screen | Medium | AC-6.1 through AC-6.4 |
| FR-12 | Bool display string mapping (`true_value`/`false_value` on option) | Medium | AC-4.2 |
| FR-13 | Skip config screen for templates with no options and no port | Low | AC-1.6 |
| FR-14 | Config screen also shown on redeploy flow (Path B, action "2") | High | Redeploy uses saved values as defaults |

## Non-Functional Requirements

| ID | Requirement | Metric | Target |
|----|-------------|--------|--------|
| NFR-1 | No third-party dependencies | Import audit | stdlib only (tomllib, dataclasses, pathlib, etc.) |
| NFR-2 | Backward compatibility | Existing templates without `[[config_options]]` | Work unchanged; no regressions |
| NFR-3 | Template author ergonomics | Lines of TOML per option | 3-5 lines (key, label, type, default, choices if applicable) |
| NFR-4 | Config screen responsiveness | User-perceived latency | Instantaneous (<100ms) -- no I/O until user commits |

## Technical Constraints and Decisions

### TOML writer limitation

The current `_write_toml()` in `config.py` raises `ValueError` on nested tables beyond one level. `[service_config.open-webui]` is a two-level nesting (`service_config` -> `open-webui` -> keys).

**Options:**
1. **Extend `_write_toml()`** to support one additional nesting level (`[a.b]` with flat keys under it). This is the natural TOML representation and the smallest change.
2. **Flat key encoding** -- store as `[service_config]` with keys like `open-webui.signup = false`. Avoids writer changes but makes the TOML file harder to read and requires custom parsing.

**Recommendation:** Option 1. The writer already handles `[table]` with flat keys; adding `[table.subtable]` with flat keys is a minor extension to the same pattern.

### Bool value rendering for Docker env vars

Docker Compose environment variables are strings. Python's `str(True)` produces `True` (capital T), which happens to match what most Docker images expect (e.g., Open WebUI expects `True`/`False`). But some images expect `true`/`false` or `1`/`0`.

**Decision:** Config options with `type = "bool"` default to rendering as `True`/`False` in template placeholders. Template authors can override with `true_value = "true"` / `false_value = "false"` (or `"1"`/`"0"`, `"enabled"`/`"disabled"`, etc.) on the option definition.

### Placeholder namespace

Config option placeholders use the `config_` prefix (e.g., `{config_signup}`) to avoid collisions with existing context keys (`port`, `home`, `user`, `compose_dir`, etc.) and template `[vars]`.

### Port synthesization

The synthesized port entry reuses the existing `_resolve_port()` mechanism. It does NOT become a `config_option` internally -- it just appears as item #1 in the display. This preserves backward compatibility with the existing `{port}` placeholder and `ports.<name>` storage in config.toml.

### Selector input: <10 options assumption

The single-character-per-digit input design (e.g., `135` = items 1, 3, 5) only works for up to 9 options. All current templates have at most 6 options (port + 5 config options for Open WebUI). If a future template exceeds 9 options, the parser will need a comma-separated fallback. This is explicitly out of scope for now.

## Glossary

- **Config screen**: The numbered list of configurable options shown before the install confirmation prompt
- **Config option**: A `[[config_options]]` entry in a template TOML file
- **Synthesized port**: The port entry auto-generated from `default_port`, not declared in `[[config_options]]`
- **Selector input**: The user's response at the config screen prompt (`a`, `d`, Enter, or digits)
- **Template context**: The dict of placeholder values passed to `str.format()` for compose bodies, native steps, and notes

## Out of Scope

- **Comma-separated selector input** for >9 options (no current template needs this)
- **Conditional options** (showing option B only if option A has a certain value)
- **Option groups or sections** within the config screen
- **Validation rules on text/choice values** beyond type checking (e.g., regex patterns, hostname validation)
- **Runtime re-configuration** of an already-running service (this only affects install/redeploy)
- **Migration of existing installs** -- services installed before this feature get template defaults; users can redeploy to apply custom config
- **Encrypted or sensitive option types** (secrets, passwords) -- these should continue using `{secret_hex}` auto-generation
- **Config screen for update flow** (Path B, action "1") -- updates pull latest images without re-rendering the compose file

## Dependencies

- `_write_toml()` in `config.py` must be extended before `save_service_config()` can work
- `compose.install_compose_service()` currently calls `body.format()` with a fixed set of keys; must accept and merge config values
- `_template_ctx()` in `services.py` must accept config values and merge them with `config_` prefix
- Existing `prompt_port()`, `prompt_yes_no()`, `prompt_choice()`, `prompt_text()` in `ui.py` are sufficient -- no new prompt types needed

## Unresolved Questions

1. **WEBHOOK_URL derivation for n8n**: Should the tool auto-compute `WEBHOOK_URL` from protocol + host + port, or should it be a separate text option? Auto-derivation is convenient but hides a value the user might want to override independently (e.g., when behind Traefik).

2. **Netdata hostname default**: Should the tool auto-detect the system hostname (`socket.gethostname()`) as the default, or use a static default like `ms-s1-max`? The current template hardcodes `ms-s1-max`.

3. **Traefik's 80/443 ports**: These are currently in `required_ports` (hard fail if in use, no override). Making them `type = "port"` config options would let users remap them, but remapping 80/443 usually defeats the purpose of a reverse proxy. Should they stay as hard requirements or become configurable?

## Success Criteria

- All 7 templates with config candidates (Open WebUI, n8n, Traefik, Netdata, TextGen Full, TextGen GGUF, plus port-only templates) work with the config screen
- Existing templates without `[[config_options]]` behave identically to today (no regression)
- A user can install Open WebUI, change 2 of 5 options, redeploy later, and see their previous choices as defaults
- Config values appear correctly in the generated compose YAML and post-install notes

## Next Steps

1. Resolve unresolved questions (especially n8n WEBHOOK_URL derivation and Traefik port strategy)
2. Design phase: data structures, function signatures, integration points
3. Implement TOML writer extension for nested tables
4. Implement config screen rendering and input parsing
5. Wire config values into template context and compose installer
6. Add `[[config_options]]` to Open WebUI template as first integration
7. Roll out to remaining templates (n8n, Traefik, Netdata, TextGen)
