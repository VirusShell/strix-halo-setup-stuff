# Open WebUI Post-Install Notes Improvements

## Context

Open WebUI's post-install notes have UX problems: preachy password advice, hardcoded backend URLs that ignore what's actually installed, instructions to manually edit compose files, and a missing auto-generated secret key. This plan fixes the notes and adds two reusable template capabilities — dynamic backend listings (`[[backends]]`) and compose-time secret generation (`{secret_hex}`) — so AnythingLLM (and future frontends) benefit too.

## Data flow

```
Template TOML                  services.py                     User sees
──────────────                 ───────────                     ─────────
[[backends]]  ──parse──►  svc.backends
                               │
state.toml ──────────────►  _render_backends()
cfg["ports"] ────────────►     │
                               ▼
                          ctx["backend_connections"]
                               │
post_install_notes ──────►  .format(**ctx)  ──────────►  rendered notes
  "{backend_connections}"

compose body ─────────►  body.format(..., secret_hex=...)  ──►  compose file
  "{secret_hex}"              │
                         secrets.token_hex(32)
```

## Changes

### 1. `{secret_hex}` in compose body — `lib/compose.py`

Add `import secrets` at the top. Add `secret_hex=secrets.token_hex(32)` to the `body.format()` call at line 111:

```python
resolved = body.format(
    port=port if port is not None else "",
    compose_dir=str(compose_dir),
    infra_root=str(compose_dir.parent),
    home=home,
    secret_hex=secrets.token_hex(32),
)
```

`str.format()` ignores extra kwargs (verified), so all existing templates are unaffected. On redeploy, a new secret is generated — the old compose file is backed up first (line 131), so the old secret is recoverable.

### 2. `[[backends]]` parsing and rendering — `lib/services.py`

**2a. Dataclass field** (after `vars` at line 93):
```python
backends: list[dict] = field(default_factory=list)
```

**2b. Parse in `_parse_template()`** (after `vars=data.get("vars", {})` at line 150):
```python
backends=data.get("backends", []),
```

**2c. New helper `_render_backends()`** — place near `_template_ctx()` (around line 725):

```python
def _render_backends(backends: list[dict], state: dict, cfg: dict) -> str:
    if not backends:
        return ""
    installed = state.get("installed", {})
    port_overrides = cfg.get("ports", {})
    lines = ["Connecting to LLM backends (Admin Settings -> Connections):"]
    for b in backends:
        svc = b.get("service", "")
        label = b.get("label", svc)
        url = b.get("url", "")
        if "{port}" in url:
            port = port_overrides.get(svc, b.get("default_port"))
            if port is not None:
                url = url.format(port=port)
        if svc == "_external":
            marker = f"({b.get('note', 'external')})"
        else:
            alt = b.get("alt_service")
            is_installed = svc in installed or (alt and alt in installed)
            marker = "[installed]" if is_installed else "[not installed]"
        lines.append(f"  {label + ':':<20s} {url}  {marker}")
    return "\n".join(lines)
```

Port resolution: `cfg["ports"][service_name]` override first, then `default_port` from the `[[backends]]` entry.

**2d. Extend `_template_ctx()` signature** (line 726-727):

```python
def _template_ctx(
    cfg: dict, port: int | None, template_vars: dict | None = None,
    *, state: dict | None = None, backends: list[dict] | None = None,
) -> dict:
```

Before `return ctx` (before the `if template_vars:` block at line 756), add:

```python
ctx["backend_connections"] = (
    _render_backends(backends, state, cfg)
    if backends and state is not None
    else ""
)
```

New params are keyword-only with defaults — the 4 other call sites (lines 548, 596, 806, 948) work unchanged.

**2e. Update call site in `install_service()`** (line 447-448):

```python
rendered = svc.post_install_notes.format(
    **_template_ctx(cfg, port, svc.vars, state=state, backends=svc.backends)
)
```

### 3. Rewrite Open WebUI template — `templates/docker-compose/open-webui.toml`

**Compose body**: change `WEBUI_SECRET_KEY=` to `WEBUI_SECRET_KEY={secret_hex}`.

**Post-install notes** — replace entirely with:

```
Open: http://localhost:{port}/

First visit creates an admin account.

{backend_connections}

Embeddings: uses Ollama (RAG_EMBEDDING_ENGINE=ollama). If Ollama is
unavailable, falls back to local SentenceTransformers (~500 MB RAM).

Data: open-webui Docker volume at /app/backend/data (SQLite, uploads,
vector DB, config).

Secret key: auto-generated in the compose file (WEBUI_SECRET_KEY).
```

**Add `[[backends]]` table** at end of file:

```toml
[[backends]]
service = "lemonade"
label = "Lemonade Server"
url = "http://host.docker.internal:{port}/api/v1"
default_port = 13305

[[backends]]
service = "textgen-gguf"
alt_service = "textgen-full"
label = "TextGen API"
url = "http://host.docker.internal:{port}/v1"
default_port = 5000

[[backends]]
service = "_external"
label = "Ollama"
url = "http://host.docker.internal:11434"
note = "not managed by this tool"
```

### 4. Update AnythingLLM template — `templates/docker-compose/anythingllm.toml`

**Post-install notes** — replace entirely with:

```
Open: http://localhost:{port}/

On first load you'll configure the LLM provider, embedding model, and
vector store.

{backend_connections}

Documents: upload via the web UI (drag-and-drop in the workspace).
Outputs:   ~/ai-stack/anythingllm/outputs/
```

**Add same `[[backends]]` table** as Open WebUI (at end of file).

### 5. Update `CODEBASE_MAP.md`

Add to Template Schema section:
- `[[backends]]` array-of-tables: `service`, `alt_service`, `label`, `url`, `default_port`, `note`
- `{secret_hex}` placeholder available in compose body
- `{backend_connections}` placeholder available in post_install_notes

## Verification

1. Run the tool, verify all templates parse and the menu loads without errors
2. Install Open WebUI with Lemonade installed, textgen not installed:
   - Notes show `Lemonade Server: ... [installed]`, `TextGen API: ... [not installed]`, `Ollama: ... (not managed by this tool)`
   - Port in Lemonade URL is 13305 (or config override)
   - Compose file has `WEBUI_SECRET_KEY=` followed by 64 hex chars
   - No "choose a strong password", no "edit the compose file", no version pinning
3. Install AnythingLLM — verify `{backend_connections}` renders with status markers
4. Install a service without `[[backends]]` (e.g., Portainer) — verify no breakage, `backend_connections` resolves to empty string