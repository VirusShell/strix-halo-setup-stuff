---
title: "Open WebUI — Service Addition Research"
domain: self-hosted-ai-interfaces
created: 2026-04-26
last-verified: 2026-05-03
verified-against: "Open WebUI v0.9.2 (released 2026-04-24), official docs at docs.openwebui.com, GitHub repo open-webui/open-webui"
sources:
  - type: official-docs
    target: "docs.openwebui.com/getting-started/quick-start/ — deployment methods, Docker commands, pip install"
  - type: official-docs
    target: "docs.openwebui.com/features/ — full feature list"
  - type: official-docs
    target: "docs.openwebui.com/reference/env-configuration/ — environment variables reference"
  - type: official-docs
    target: "docs.openwebui.com/troubleshooting/performance/ — RAM usage, memory optimization"
  - type: official-docs
    target: "docs.openwebui.com/getting-started/advanced-topics/scaling/ — PostgreSQL, Redis, multi-node"
  - type: official-docs
    target: "docs.openwebui.com/getting-started/quick-start/connect-a-provider/ — supported backends"
  - type: official-docs
    target: "docs.openwebui.com/features/authentication-access/rbac/roles/ — RBAC and roles"
  - type: official-docs
    target: "docs.openwebui.com/license/ — license terms"
  - type: source-code
    target: "github.com/open-webui/open-webui/blob/main/docker-compose.yaml — official compose file"
  - type: source-code
    target: "github.com/open-webui/open-webui/blob/main/docker-compose.amdgpu.yaml — AMD GPU compose overlay"
  - type: source-code
    target: "github.com/open-webui/open-webui — repo stats: 134k stars, 19k forks, v0.9.2"
  - type: community-consensus
    target: "wz-it.com/en/blog/open-webui-vs-anythingllm-comparison/ — detailed feature comparison"
  - type: community-consensus
    target: "openalternative.co/compare/anythingllm/vs/open-webui — 2026 comparison"
  - type: community-consensus
    target: "blog.houseoffoss.com — Open WebUI vs AnythingLLM 2025"
  - type: community-consensus
    target: "news.ycombinator.com/item?id=43901575 — license change discussion"
  - type: community-consensus
    target: "github.com/open-webui/open-webui/discussions/2583 — memory usage reports"
  - type: community-consensus
    target: "github.com/open-webui/open-webui/discussions/10044 — architecture overview"
  - type: official-docs
    target: "docs.openwebui.com/features/extensibility/mcp/ — MCP integration"
  - type: official-docs
    target: "docs.vllm.ai/en/latest/deployment/frameworks/open-webui/ — vLLM integration"
confidence: [official-docs, community-consensus]
volatility: volatile
applicability: >
  Evaluating Open WebUI as a potential docker-compose service template for
  ms-s1-max-setup. Directly comparable to the existing AnythingLLM template.
  High volatility because the project releases multiple times per week and
  the license changed as recently as April 2025.
keywords:
  - "ident:open-webui"
  - "topic:llm-frontend"
  - "topic:self-hosted-ai"
  - "topic:docker-compose"
  - "topic:RAG"
  - "topic:openai-compatible-api"
  - "meta:service-evaluation"
  - "domain:self-hosted-ai-interfaces"
lifecycle: active
---

# Open WebUI — Service Addition Research

## 1. What Is Open WebUI?

**Confidence: HIGH** (official docs + source code)

Open WebUI is a self-hosted AI platform that provides a ChatGPT-style web interface for interacting with LLMs. It is a full-stack application: SvelteKit frontend + FastAPI (Python) backend, communicating over WebSocket (Socket.IO).

**Core purpose**: Unified chat UI that connects to any LLM backend — local or cloud — through a single interface.

**Architecture**:

| Layer | Technology | Notes |
|-------|-----------|-------|
| Frontend | SvelteKit | SPA, 32.7% of codebase |
| Backend | FastAPI (async Python) | 35.4% of codebase |
| Database | SQLite (default) or PostgreSQL | PostgreSQL recommended for production |
| Vector DB | ChromaDB (default) | 13 backends: PGVector, Qdrant, Milvus, Pinecone, MariaDB Vector, Elasticsearch, Weaviate, Oracle 23ai, S3Vector, OpenGauss, OpenSearch, ChromaDB HTTP |
| Real-time | Socket.IO (WebSocket) | Redis required for multi-instance |

**Message flow**: User -> WebSocket -> Auth middleware -> Chat router -> RAG retrieval (optional) -> Tool/function calling (optional) -> LLM API call -> Response stream back.

**Not just a chat wrapper** — Open WebUI includes its own RAG pipeline, code execution sandbox, document processing, image generation integration, voice/video calls, team collaboration channels, notes editor, and an extensibility system (Python tools, pipelines, MCP, OpenAPI).

Source: [docs.openwebui.com/features](https://docs.openwebui.com/features/), [GitHub architecture discussion #10044](https://github.com/open-webui/open-webui/discussions/10044)


## 2. Supported Backends / Providers

**Confidence: HIGH** (official docs)

Open WebUI does NOT assume a single backend. It supports four connection methods:

| Protocol | Use Case |
|----------|----------|
| **Ollama** | Native integration for local model management |
| **OpenAI Chat Completions API** | Any provider implementing this standard |
| **Open Responses** | Custom specification-based connections |
| **Functions** | Custom pipe functions for programmatic connections |

### Specific Providers Confirmed in Docs

**Cloud APIs**:

| Provider | Method | Notes |
|----------|--------|-------|
| OpenAI | OpenAI Chat Completions API | GPT-4o, GPT-4.1, o3, o4-mini |
| Anthropic | OpenAI-compatible (built-in translation layer) | Claude Opus, Sonnet, Haiku |
| Google Gemini | OpenAI-compatible | Via API |
| Mistral AI | OpenAI-compatible | |
| DeepSeek | OpenAI-compatible | |
| Groq | OpenAI-compatible | |
| OpenRouter | OpenAI-compatible | Multi-provider gateway |
| Amazon Bedrock | OpenAI-compatible | Via adapter |
| Azure OpenAI | OpenAI-compatible | |

**Local Inference Engines**:

| Engine | Method | Notes |
|--------|--------|-------|
| Ollama | Native | Best-integrated; model pull/management from UI |
| vLLM | OpenAI-compatible | High-throughput production inference |
| llama.cpp | OpenAI-compatible | GGUF model inference |
| LM Studio | OpenAI-compatible | |
| LocalAI | OpenAI-compatible | |
| Lemonade Server | OpenAI-compatible | Relevant to ms-s1-max-setup (existing service) |
| Docker Model Runner | OpenAI-compatible | |

**Key design principle**: Any server that exposes an OpenAI-compatible `/v1/chat/completions` endpoint works out of the box. Configuration is done in Admin Settings -> Connections (URL + API key).

Source: [docs.openwebui.com/getting-started/quick-start/connect-a-provider](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/), [vLLM docs](https://docs.vllm.ai/en/latest/deployment/frameworks/open-webui/)


## 3. Deployment

**Confidence: HIGH** (official docs + source code)

### Docker (Recommended)

**Default command**:
```bash
docker run -d -p 3000:8080 -v open-webui:/app/backend/data --name open-webui ghcr.io/open-webui/open-webui:main
```

**Ports**:
- Container internal: **8080**
- Default host mapping: **3000**
- Configurable via `-e PORT=<n>` or Docker port mapping

**Image variants**:

| Tag | Size | Use Case |
|-----|------|----------|
| `:main` | ~2-4.7 GB | Standard (recommended) |
| `:main-slim` | Smaller | Downloads Whisper/embedding models on first use |
| `:cuda` | Larger | NVIDIA GPU support for local embeddings/STT |
| `:ollama` | Largest | Bundles Ollama for all-in-one |
| `:dev` | Same as main | Pre-release features |

**Volume mount**: `/app/backend/data` — all persistent data (SQLite DB, uploads, cache, vector DB)

**Official docker-compose.yaml** (from repo, simplified — `build:` block and some fields omitted):
```yaml
services:
  ollama:
    image: ollama/ollama:${OLLAMA_DOCKER_TAG-latest}
    container_name: ollama
    pull_policy: always
    tty: true
    volumes:
      - ollama:/root/.ollama
    restart: unless-stopped

  open-webui:
    build:
      context: .
      dockerfile: Dockerfile
    image: ghcr.io/open-webui/open-webui:${WEBUI_DOCKER_TAG-main}
    container_name: open-webui
    ports:
      - "${OPEN_WEBUI_PORT-3000}:8080"
    environment:
      - OLLAMA_BASE_URL=http://ollama:11434
      - WEBUI_SECRET_KEY=
    volumes:
      - open-webui:/app/backend/data
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      - ollama
    restart: unless-stopped

volumes:
  ollama:
  open-webui:
```

**AMD GPU compose overlay** (`docker-compose.amdgpu.yaml`):
```yaml
services:
  ollama:
    devices:
      - /dev/kfd:/dev/kfd
      - /dev/dri:/dev/dri
    image: ollama/ollama:${OLLAMA_DOCKER_TAG-rocm}
    environment:
      - 'HSA_OVERRIDE_GFX_VERSION=${HSA_OVERRIDE_GFX_VERSION-11.0.0}'
```

### Alternative Deployment Methods

- **pip**: `pip install open-webui && open-webui serve`
- **uv**: `DATA_DIR=~/.open-webui uvx --python 3.11 open-webui@latest serve`
- **Kubernetes**: Helm chart, requires Redis for multi-replica
- **Desktop app**: Available but not primary deployment method

### Resource Requirements

**Confidence: MEDIUM** (community reports + official docs, varies by config)

| Scenario | RAM | Notes |
|----------|-----|-------|
| Cold start (default config) | ~500 MB | Grows as models load |
| Idle with default embeddings | ~1-1.4 GB | SentenceTransformers loads ~500MB per worker |
| Optimized (offloaded embeddings) | ~200 MB | Set `RAG_EMBEDDING_ENGINE=ollama` or `openai` |
| Production recommendation | 4-8 GB | Official docs: 8GB limit, 4GB reservation in Docker |

**CPU**: Minimum 2 cores recommended for document processing and concurrent requests.

**Disk**: Docker image is 2-4.7 GB depending on variant. Additional space for data volume.

Source: [docs.openwebui.com/getting-started/quick-start](https://docs.openwebui.com/getting-started/quick-start/), [GitHub docker-compose.yaml](https://github.com/open-webui/open-webui/blob/main/docker-compose.yaml), [performance docs](https://docs.openwebui.com/troubleshooting/performance/)


## 4. Key Features

**Confidence: HIGH** (official docs)

### Chat & Interaction
- Multi-model simultaneous comparisons
- File and image upload
- Real-time web search with source citations
- Python code execution (browser and sandboxed terminal)
- Conversation memory across sessions
- Speech-to-text and text-to-speech
- Voice and video calls
- Image generation (DALL-E, Gemini, ComfyUI backends)
- Automated prompt scheduling

### Knowledge & RAG
- 9 vector database integrations (ChromaDB, PGVector, Qdrant, Milvus, Elasticsearch, Pinecone, MariaDB Vector, etc.)
- Hybrid search: BM25 + vector search with cross-encoder reranking
- 5 content extraction engines (pypdf default, Tika, Docling, Azure, Mistral OCR)
- Agentic autonomous document retrieval
- Full-content injection (no chunking) option

### Extensibility
- **Python tools**: Write tools that run inside chat
- **Pipelines**: Filter, transform, or route every message
- **MCP support**: Native Model Context Protocol (streamable HTTP) since v0.6.31
- **OpenAPI servers**: Connect external services
- **mcpo bridge**: Wraps stdio/SSE MCP servers for OpenAPI compatibility

### Multi-User & Authentication
- RBAC with Admin and User roles
- User groups with per-model access restrictions
- SSO/OIDC/LDAP integration
- SCIM 2.0 provisioning
- API key management with endpoint restrictions
- Per-user default role config (`DEFAULT_USER_ROLE=pending|user|admin`)
- Admin can disable user chat access (`ENABLE_ADMIN_CHAT_ACCESS=False`)

### Collaboration
- **Channels**: Team collaboration with @model tagging and threading
- **Notes**: Rich markdown editor with AI enhancement
- Shared knowledge bases

### Administration
- Usage analytics dashboard
- Model evaluation and A/B testing
- System banners and webhooks
- Audit logging (file + stdout, configurable detail level)
- OpenTelemetry observability

Source: [docs.openwebui.com/features](https://docs.openwebui.com/features/)


## 5. Maintenance & Community Activity

**Confidence: HIGH** (GitHub metrics)

| Metric | Value | Date |
|--------|-------|------|
| GitHub stars | ~134,000 | 2026-04-26 |
| Forks | ~19,000 | 2026-04-26 |
| Latest release | v0.9.2 | 2026-04-24 |
| Release cadence | Multiple per week | Ongoing |
| Languages | Python 35.4%, Svelte 32.7%, JS 24.2%, TS 5.1% | Current |
| Docker pulls | 317M+ | 2026-04-26 |

**Assessment**: Extremely active project. One of the fastest-growing open-source AI tools. Rapid release cadence means features arrive quickly but also means upgrades need testing.

### License — IMPORTANT

**Confidence: HIGH** (official docs + community discussion)

As of v0.6.6 (April 2025), Open WebUI uses a **custom "Open WebUI License"** — NOT OSI-approved open source.

| Before v0.6.6 | After v0.6.6 |
|----------------|--------------|
| BSD 3-Clause | Open WebUI License |
| Standard OSI open source | Permissive with branding requirements |

**Key restriction**: Must retain "Open WebUI" branding in the UI unless:
- Deployment has <= 50 users in any 30-day window, OR
- Contributor with written permission

**CLA required** for contributions. This license change caused significant community backlash and forking discussions.

**Impact on ms-s1-max-setup**: For a personal/small deployment tool, the <= 50 user exemption applies. No practical restriction for the target use case. However, this is worth noting if the tool is ever used in enterprise contexts.

Source: [docs.openwebui.com/license](https://docs.openwebui.com/license/), [HN discussion](https://news.ycombinator.com/item?id=43901575), [GitHub discussion #8467](https://github.com/open-webui/open-webui/discussions/8467)


## 6. Comparison: Open WebUI vs. AnythingLLM

**Confidence: MEDIUM** (community comparisons — subjective assessments vary by source)

### Head-to-Head

| Aspect | Open WebUI | AnythingLLM |
|--------|-----------|-------------|
| **Primary focus** | Extensible LLM chat platform | All-in-one document chat + RAG |
| **Architecture** | Web app (SvelteKit + FastAPI) | Desktop app OR Docker server |
| **Deployment** | Docker or pip (server-only) | Desktop installer OR Docker |
| **RAG maturity** | Added as feature; good but secondary | Core design; superior per consensus |
| **Document management** | Upload, search, knowledge bases | Workspaces, drag-and-drop, per-doc embedding status |
| **Vector DBs** | 13 integrations | Built-in LanceDB + 7 external (8 total) |
| **Plugin/extension system** | Extensive: Python tools, MCP, pipelines, OpenAPI | Agent skills + MCP + custom JS plugins |
| **Multi-user** | RBAC, SSO/OIDC/LDAP, SCIM 2.0 | Workspace-based, role-based |
| **Code execution** | Built-in sandbox | Limited |
| **Image generation** | DALL-E, Gemini, ComfyUI | Limited |
| **MCP support** | Native (v0.6.31+) | Full MCP support (stdio/SSE/streamable HTTP, Desktop v1.8.0+) |
| **Model management** | Pull/manage Ollama models from UI | Provider configuration |
| **Web search** | Built-in with citations | Available |
| **Voice/video** | Built-in calls | STT/TTS |
| **Setup complexity** | Moderate (Docker knowledge helpful) | Simple (desktop app = click to run) |
| **Resource usage** | 500MB-1.4GB idle | Lower (desktop app is lighter) |
| **GitHub stars** | ~134k | ~59k |
| **License** | Custom (branding requirements) | MIT |
| **Default port** | 3000 (host) -> 8080 (container) | 3001 |

### Where They Overlap
- Both connect to Ollama, OpenAI, Anthropic, and OpenAI-compatible APIs
- Both offer RAG with vector database backing
- Both support multi-user with role-based access
- Both deploy via Docker

### Where They Diverge

**Open WebUI strengths**:
- Far more extensible (MCP, tools, pipelines, OpenAPI)
- Richer chat experience (code execution, image gen, voice/video, web search)
- More active development (134k stars, multiple releases/week)
- Better multi-user management (SCIM 2.0, SSO)
- Model management from UI (Ollama integration)

**AnythingLLM strengths**:
- Better RAG and document management (core focus)
- Desktop app option (no Docker needed)
- Simpler setup for non-technical users
- MIT license (no branding restrictions)
- Lower resource footprint
- Workspace model is more intuitive for document-centric work

### Complementary or Competing?

**Primarily competing** — both serve as LLM chat interfaces. However, they could be complementary if:
- Open WebUI is used as the general-purpose chat/coding/collaboration interface
- AnythingLLM is used for focused document analysis / RAG workloads

For the ms-s1-max-setup tool, both can coexist as separate Docker services on different ports. A user might install one or both depending on their workflow preference.

Source: [wz-it.com comparison](https://wz-it.com/en/blog/open-webui-vs-anythingllm-comparison/), [openalternative.co comparison](https://openalternative.co/compare/anythingllm/vs/open-webui), [houseoffoss.com comparison](https://blog.houseoffoss.com/post/open-webui-vs-anything-llm-2025-choosing-the-perfect-ai-interface-for-self-hosted-llms)


## 7. Configuration

**Confidence: HIGH** (official docs)

### Configuration Layers

1. **Environment variables** — primary mechanism for Docker deployments
2. **Admin UI** — Settings panel (persisted to database by default)
3. **Database persistence** — UI changes survive restarts when `ENABLE_PERSISTENT_CONFIG=True` (default)

**Important**: When `ENABLE_PERSISTENT_CONFIG=True`, database values override environment variables after first boot. To force env vars to take precedence, set `ENABLE_PERSISTENT_CONFIG=False`. Note: `RESET_CONFIG_ON_START=True` only resets the `config.json` file, not database-persisted settings.

### Critical Environment Variables for Docker Deployment

| Variable | Default | Purpose |
|----------|---------|---------|
| `PORT` | `8080` | Internal container port |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama connection |
| `OPENAI_API_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `OPENAI_API_KEY` | (none) | API key for cloud providers |
| `WEBUI_SECRET_KEY` | (auto-generated) | JWT signing + encryption; set explicitly for persistence across container recreates |
| `WEBUI_AUTH` | `True` | Enable/disable authentication |
| `WEBUI_ADMIN_EMAIL` | (none) | Auto-create admin on first start |
| `WEBUI_ADMIN_PASSWORD` | (none) | Admin password for headless setup |
| `DEFAULT_USER_ROLE` | `pending` | New user role: pending/user/admin |
| `ENABLE_SIGNUP` | `True` | Allow registration |
| `DATA_DIR` | `./data` | Persistent data directory |
| `DATABASE_URL` | (SQLite) | PostgreSQL connection string for production |
| `REDIS_URL` | (none) | Required for multi-instance or proper token revocation |

### Memory-Optimization Variables

| Variable | Recommended Value | Savings |
|----------|-------------------|---------|
| `RAG_EMBEDDING_ENGINE` | `ollama` or `openai` | ~500MB per worker |
| `CONTENT_EXTRACTION_ENGINE` | `tika` | Fixes memory leaks from default pypdf |
| `ENABLE_AUTOCOMPLETE_GENERATION` | `False` | Eliminates per-keystroke LLM calls |
| `ENABLE_IMAGE_GENERATION` | `False` | If unused |
| `ENABLE_CODE_INTERPRETER` | `False` | If unused |

Source: [docs.openwebui.com/reference/env-configuration](https://docs.openwebui.com/reference/env-configuration/)


## 8. Known Limitations & Gotchas

**Confidence: MEDIUM-HIGH** (official docs + community reports)

### Memory

- Default config loads SentenceTransformers embedding model (~500MB per worker). With multiple Uvicorn workers, this multiplies.
- Default content extractor (pypdf) has **known persistent memory leaks** during document ingestion. Official docs recommend switching to Tika or Docling.
- Idle memory: 200MB (optimized) to 1.4GB (default with embeddings loaded).
- Docker image is large (2-4.7 GB depending on variant).

### Database

- **SQLite on network storage is broken** since v0.9.0 (async backend change). NFS/CephFS/Azure Files cause connection pool exhaustion. Must use PostgreSQL for network-attached storage.
- **No built-in SQLite-to-PostgreSQL migration**. Third-party tool exists (`open-webui-postgres-migration` on PyPI) but migration has known pitfalls (data type mismatches, timestamp errors).
- Start with PostgreSQL if you might scale later.

### Docker / GPU

- **Apple Silicon**: Docker Desktop runs a Linux VM with zero GPU access. No workaround.
- **Intel Arc**: Experimental, not production-ready in Docker as of early 2026.
- **AMD ROCm**: Works via Ollama's `:rocm` image with `/dev/kfd` + `/dev/dri` passthrough. `HSA_OVERRIDE_GFX_VERSION` may be needed for non-natively-supported GPUs. This applies to the Ollama container, not Open WebUI itself (Open WebUI doesn't need GPU access unless running local embeddings/STT).
- **NVIDIA**: Use `:cuda` image tag + `--gpus all` or `deploy.resources.reservations` in compose.
- GPU fallback to CPU can happen after sleep/wake cycles; container restart fixes it.

### Configuration Gotchas

- Without a persistent `WEBUI_SECRET_KEY`, users are logged out on every container recreate. Generate one with `openssl rand -hex 32`.
- `ENABLE_PERSISTENT_CONFIG=True` (default) means env vars are only read on first boot. Subsequent changes in Admin UI override them. This surprises operators who expect env vars to always win.
- `CORS_ALLOW_ORIGIN` defaults to `*` — functional but review for security.
- `ENABLE_REALTIME_CHAT_SAVE`: Official docs say "strongly recommended to NEVER enable in production" — causes connection pool exhaustion.
- Redis is recommended even for single-instance deployments: without it, logout doesn't revoke tokens (they remain valid for default 4 weeks).

### Upgrade Risk

- Multiple releases per week means frequent changes. Breaking changes in the async migration (v0.9.0) affected many SQLite users.
- Pin to specific version tags in production rather than `:main`.

Source: [performance docs](https://docs.openwebui.com/troubleshooting/performance/), [scaling docs](https://docs.openwebui.com/getting-started/advanced-topics/scaling/), [GitHub discussions](https://github.com/open-webui/open-webui/discussions/2583)


## 9. Relevance to ms-s1-max-setup

### Template Design Considerations

For a docker-compose template in ms-s1-max-setup:

1. **Port**: Default 3000 on host (maps to 8080 internal). AnythingLLM uses 3001, so no conflict.

2. **Standalone vs. bundled Ollama**: The official compose bundles Ollama, but ms-s1-max-setup might install Ollama separately (via Lemonade or standalone). Two approaches:
   - **Option A**: Standalone Open WebUI, connecting to host Ollama via `host.docker.internal:11434`
   - **Option B**: Bundle Ollama in the compose (matches official compose)
   - **Recommendation**: Option A (standalone) — avoids duplicate Ollama instances if user already has one via Lemonade. Use `OLLAMA_BASE_URL=http://host.docker.internal:11434`.

3. **Memory optimization**: For a Minisforum MS-S1 MAX (128GB unified RAM shared with GPU), offloading embeddings to Ollama makes sense: `RAG_EMBEDDING_ENGINE=ollama`.

4. **Secret key**: Should generate and persist `WEBUI_SECRET_KEY` to avoid login loss on updates.

5. **Single user**: For personal use, `WEBUI_AUTH=False` is an option but loses multi-user features. Better to auto-create admin with `WEBUI_ADMIN_EMAIL` + `WEBUI_ADMIN_PASSWORD` env vars.

6. **Category**: "Knowledge & Automation" — matches AnythingLLM and n8n, the closest peers in the service catalog.

7. **Detection**: `detect_container = "open-webui"`

### Proposed Template Skeleton

```toml
name = "open-webui"
display_name = "Open WebUI"
category = "Knowledge & Automation"
description = "Self-hosted AI chat platform with RAG, tools, and multi-provider support"
install_method = "docker-compose"
default_port = 3000
detect_container = "open-webui"
```

### AMD GPU Note

Open WebUI itself does NOT need GPU passthrough — it's a web UI. GPU access is needed by the LLM inference backend (Ollama, vLLM, etc.). The `:cuda` image variant adds GPU support for local embedding models and Whisper STT only, which can be offloaded to Ollama instead.


## 10. Open Questions

1. **Should the template bundle Ollama or connect to an existing instance?** If Lemonade Server is already installed (provides OpenAI-compatible API on port 13305), Open WebUI can connect to it directly without Ollama. The template could include post-install notes explaining both paths.

2. **Should we offer both Open WebUI and AnythingLLM, or recommend one?** They overlap significantly. Offering both gives user choice, but the service catalog grows. Current AnythingLLM template is already in place.

3. **Version pinning**: Should the template use `:main` (rolling) or a specific version tag like `:v0.9.2`? Rolling is simpler but riskier given the project's rapid release cadence and history of breaking changes (v0.9.0 SQLite issue).

4. **Memory budget**: On the MS-S1 MAX with 128GB shared RAM, Open WebUI's 500MB-1.4GB idle footprint is manageable but worth noting alongside Ollama/Lemonade/ComfyUI memory usage. Should the template set `RAG_EMBEDDING_ENGINE=ollama` by default to minimize RAM?


## Sources Index

| # | Source | URL | Type |
|---|--------|-----|------|
| 1 | Open WebUI Official Docs — Quick Start | https://docs.openwebui.com/getting-started/quick-start/ | official-docs |
| 2 | Open WebUI Official Docs — Features | https://docs.openwebui.com/features/ | official-docs |
| 3 | Open WebUI Official Docs — Env Config | https://docs.openwebui.com/reference/env-configuration/ | official-docs |
| 4 | Open WebUI Official Docs — Performance | https://docs.openwebui.com/troubleshooting/performance/ | official-docs |
| 5 | Open WebUI Official Docs — Scaling | https://docs.openwebui.com/getting-started/advanced-topics/scaling/ | official-docs |
| 6 | Open WebUI Official Docs — Connect Provider | https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/ | official-docs |
| 7 | Open WebUI Official Docs — RBAC Roles | https://docs.openwebui.com/features/authentication-access/rbac/roles/ | official-docs |
| 8 | Open WebUI Official Docs — License | https://docs.openwebui.com/license/ | official-docs |
| 9 | Open WebUI Official Docs — MCP | https://docs.openwebui.com/features/extensibility/mcp/ | official-docs |
| 10 | GitHub Repository | https://github.com/open-webui/open-webui | source-code |
| 11 | GitHub docker-compose.yaml | https://github.com/open-webui/open-webui/blob/main/docker-compose.yaml | source-code |
| 12 | GitHub docker-compose.amdgpu.yaml | https://github.com/open-webui/open-webui/blob/main/docker-compose.amdgpu.yaml | source-code |
| 13 | vLLM Integration Docs | https://docs.vllm.ai/en/latest/deployment/frameworks/open-webui/ | official-docs |
| 14 | wz-it.com Comparison | https://wz-it.com/en/blog/open-webui-vs-anythingllm-comparison/ | community |
| 15 | openalternative.co Comparison | https://openalternative.co/compare/anythingllm/vs/open-webui | community |
| 16 | House of FOSS Comparison | https://blog.houseoffoss.com/post/open-webui-vs-anything-llm-2025-choosing-the-perfect-ai-interface-for-self-hosted-llms | community |
| 17 | HN License Discussion | https://news.ycombinator.com/item?id=43901575 | community |
| 18 | GitHub Memory Discussion #2583 | https://github.com/open-webui/open-webui/discussions/2583 | community |
| 19 | GitHub Architecture Discussion #10044 | https://github.com/open-webui/open-webui/discussions/10044 | community |
| 20 | SQLite->PostgreSQL Migration Tool | https://pypi.org/project/open-webui-postgres-migration/ | community |
| 21 | WeavAI 2026 Setup Guide | https://weavai.app/blog/en/2026/04/24/open-webui-2026-free-local-ai-interface-setup-guide/ | community |
| 22 | DataCamp Setup Guide | https://www.datacamp.com/blog/open-webui | community |
