# Personal Intelligence Repository

PIR is a local-first personal intelligence layer for AI agents. It gives multiple agents one shared source of knowledge, projects, preferences, evidence, and working standards.

Markdown and YAML frontmatter are the source of truth. SQLite with FTS5 is a rebuildable index. FastAPI owns the service. MCP and lifecycle hooks connect agents. Everything runs on your machine, bound to localhost, with no hosted PIR service and no PIR dependency on a specific model provider.

The current implementation covers retrieval, memory proposals and review, external evidence, project work logs, Obsidian inbox capture, an always-on OpenCode plugin, prompt hooks for other agents, and an opt-in local model proxy. Neural embeddings remain deferred until an evaluation shows a gap that deterministic retrieval cannot solve.

## What it does

- Stores personal knowledge as readable Markdown records with validated YAML frontmatter.
- Indexes the vault into SQLite FTS5 with deterministic query shaping, field-weighted BM25, relevance gating, and passage snippets.
- Exposes the same tools to every agent over MCP, using either the local HTTP endpoint or the `pir-mcp` stdio bridge.
- Separates knowledge from agent memory proposals. Agents can propose candidates and feedback, while only the owner can approve them through the local CLI. Conflict review shows the candidate next to the approved note it contradicts, and the owner can supersede or retire the old fact.
- Supports external evidence search, safe public-page fetching, source assessment, and saved evidence records.
- Quarantines unverified external evidence out of automatic prompt context until the owner verifies it.
- Records writer identity and UTC write timestamps in Markdown frontmatter, including per-entry attribution in work logs.
- Tracks projects and append-only work logs in project records.
- Captures free-form notes from an Obsidian inbox into valid records without dropping the original body.
- Provides optional automatic context injection through the OpenCode plugin, prompt hooks for Claude Code, Codex, and Gemini CLI, and an opt-in OpenAI-compatible local model proxy.
- Includes a retrieval evaluation lab with golden tasks and negative prompts that should inject nothing.

## How it works

PIR keeps three concerns separate so personal context stays inspectable and portable. Markdown is the knowledge. SQLite is a disposable search index. Agent adapters are replaceable delivery paths. None of them depends on one model vendor.

### 1. Markdown is the source of truth

Every record is a Markdown file under `vault/` with validated YAML frontmatter. Obsidian can edit the same files directly. The frontmatter holds identity, domain, record type, confidence, verification, sensitivity, sources, and related records. The body stays human-readable.

The vault is also the recovery source. SQLite can be deleted and rebuilt with `uv run pir index`. Obsidian is optional and is not a runtime dependency of the service.

### 2. The indexer derives SQLite state

A watcher notices file changes and the indexer syncs them into SQLite. A full reconciliation runs every 300 seconds to catch drift. SQLite stores the searchable records, FTS5 full-text tables, tags, links, memory candidates, evidence metadata, and audit events.

The index is not authoritative. If a record exists in Markdown but not in SQLite, the next sync or rebuild adds it back. Index errors are counted and exposed through `/health`.

### 3. The local service owns retrieval and writes

`server/api.py` runs one FastAPI process on `127.0.0.1:8765`. The API and MCP routes require a local bearer token stored outside the repository in a `0600` file. Secret sensitivity is always excluded. Restricted records require an explicit admin-scoped request and stay local by default.

Retrieval is deterministic. The retriever shapes Indonesian and English queries, removes stopwords, adds conservative variants and a few bilingual mappings, then queries SQLite FTS5. Title and tags carry more BM25 weight than body text. Candidate records are scored by IDF-weighted concept coverage, title and tag matches, passage matches, inferred domain hints, and confidence. Records below 80 percent of the top score are dropped, and each surviving record yields a short passage snippet up to 700 characters. Prompt injection asks for at most five records, so most prompts receive one or two.

Writes are owner-controlled. Agents can propose memory candidates, submit feedback, save evidence references, create projects, append work logs, and capture inbox notes through MCP. Agents cannot approve memory or consolidate knowledge. Memory approval stays in the local `pir` CLI. Quarantined evidence can be reviewed in the local browser page at `http://127.0.0.1:8765/review/evidence` or approved with `pir evidence verify`.

### 4. Context reaches agents through four paths

- **OpenCode plugin.** `plugins/pir-always` intercepts each prompt, sends a normalized query to `/retrieve` with `strict: true`, and injects the returned `<pir_context>` block into the prompt request.
- **Prompt hooks.** `pir-hook` implements the same request flow for clients with pre-prompt hooks, currently Claude Code, Codex, and Gemini CLI. It reads hook JSON from stdin and emits the client's `additionalContext` JSON.
- **Explicit MCP tools.** Any MCP-capable client connects through the streamable HTTP endpoint at `/mcp/` or the `pir-mcp` stdio bridge. The agent chooses when to call retrieval, memory, evidence, project, or capture tools.
- **Opt-in local model proxy.** For clients that only allow a custom OpenAI-compatible base URL, `/proxy/openai/{path}` forwards `POST .../chat/completions`. It prepends the same strict context block to the latest user message, streams the provider response back, and passes provider credentials only in memory. It is disabled by default and works with hosted providers as well as local Ollama or vLLM servers.

All automatic delivery paths fail open. If PIR is down, returns no relevant records, times out, or receives invalid input, the prompt continues without changes. Strict prompt injection also quarantines unverified external evidence records. They remain available through explicit research tools with provenance until the owner approves them with the local review page or `pir evidence verify`.

### 5. Why this shape

- **Local-first.** Personal context stays on the machine, bound to loopback. The only outbound calls are model requests made by the agent, optional evidence search and source fetching triggered explicitly, and the optional proxy forwarding to its configured upstream.
- **Grounded over generative memory.** Retrieval quotes stored records with provenance instead of asking a model to remember.
- **No central provider lock-in.** MCP, hooks, and the proxy are adapters over the same core service. A model change does not change the knowledge store.
- **Explainable ranking.** Deterministic FTS5, weighted terms, and score cutoffs make evaluation repeatable. Embeddings stay deferred until the evaluation lab shows a gap they are needed to fix.

### Architecture map

```mermaid
flowchart LR
    subgraph clients["Agent clients"]
        OC["OpenCode<br/>plugin host"]
        CC["Claude Code · Codex<br/>Gemini CLI"]
        MC["Any MCP client"]
        PC["OpenAI-compatible client"]
    end

    subgraph delivery["Delivery paths"]
        PL["pir-always plugin"]
        HK["pir-hook"]
        MCP["MCP endpoint /mcp<br/>stdio pir-mcp"]
        PX["Local model proxy<br/>opt-in"]
    end

    subgraph core["PIR service · 127.0.0.1:8765"]
        API["FastAPI + bearer auth"]
        RET["Retriever<br/>strict gate · IDF cutoff"]
        MEM["Memory<br/>proposals · review"]
        EVD["Evidence"]
        PRJ["Projects · work logs"]
        CAP["Inbox capture"]
        IDX["Watcher · indexer"]
    end

    VAULT[("Markdown vault<br/>source of truth")]
    DB[("SQLite FTS5<br/>derived index + audit")]
    MODEL["Model provider or<br/>local Ollama/vLLM"]

    OC --> PL
    CC --> HK
    MC --> MCP
    PC --> PX
    PL --> API
    HK --> API
    MCP --> API
    PX --> API
    API --> RET
    API --> MEM
    API --> EVD
    API --> PRJ
    API --> CAP
    API --> IDX
    RET --> DB
    VAULT --> IDX
    IDX --> DB
    MEM --> VAULT
    EVD --> VAULT
    PRJ --> VAULT
    CAP --> VAULT
    PX --> MODEL
    OC -. "prompt + context" .-> MODEL
    CC -. "prompt + context" .-> MODEL
```

This sequence follows one prompt from an always-on adapter to the model.

```mermaid
sequenceDiagram
    autonumber
    participant A as Agent client
    participant D as Plugin, hook, or proxy
    participant P as PIR service
    participant I as SQLite FTS5
    participant M as Model

    A->>D: Latest user prompt
    D->>P: POST /retrieve with strict true
    P->>I: Weighted FTS5 and metadata query
    I-->>P: Candidate records
    P->>P: IDF gate, score cutoff, snippets
    alt Relevant records found
        P-->>D: Compact pir_context block
        D-->>A: Inject or forward with prompt
    else No match or PIR unavailable
        P-->>D: Empty result or error
        D-->>A: Leave prompt unchanged
    end
    A->>M: Prompt plus optional context
    M-->>A: Model response
```

### Interactive architecture map

GitHub renders the Mermaid diagrams above statically and strips JavaScript from README files. For the interactive version, open **[the hosted architecture map](https://hiiamanop.github.io/Personal-Intelligence-Repository/)** or open [`site/index.html`](site/index.html) locally in a browser. It is self-contained and has no external runtime dependencies.

[![Preview of the interactive PIR architecture map](site/preview.png)](https://hiiamanop.github.io/Personal-Intelligence-Repository/)

The interactive map supports pan and zoom, clickable components with source paths, connected-node links, light and dark themes, and guided walkthroughs for plugin injection, prompt hooks, the local model proxy, MCP tools, memory review, and vault indexing. Add `?flow=proxy-flow&step=3&theme=dark` to the URL to link directly to a walkthrough step.

## Requirements

- macOS for the included LaunchAgent installer and service lifecycle.
- Python 3.12 or newer.
- [uv](https://docs.astral.sh/uv/) for dependencies and command entry points.
- Obsidian is optional. The service works without it.

The core server is Python and can be started manually with `uv run pir serve` and explicit `PIR_VAULT_PATH` and `PIR_DB_PATH` on other systems, but the automated login setup and operations scripts target macOS.

## Quick start

```sh
git clone https://github.com/hiiamanop/Personal-Intelligence-Repository.git
cd Personal-Intelligence-Repository
uv sync
uv run pir index
uv run pir doctor
./scripts/install_launch_agent.sh
curl http://127.0.0.1:8765/health
```

The LaunchAgent label is `com.ahmad.pir`, listening on `127.0.0.1:8765`. Logs are in `~/Library/Logs/PIR/`, the database is in `~/Library/Application Support/PIR/pir.sqlite3`, and the local API token is in `~/Library/Application Support/PIR/api_token` with owner-only permissions. Remove the service with `./scripts/uninstall_launch_agent.sh`.

### Use your own vault

This repository includes an example vault that the bundled evaluation datasets reference. For your own data, replace or clear the records in `vault/` before storing personal knowledge. Start from `vault/Templates/`, keep the required frontmatter fields, then validate and index.

```sh
uv run python scripts/validate_vault.py
uv run pir index
```

Do not commit private notes, restricted records, API keys, or provider credentials to a public fork. See `docs/DATA_MODEL.md` for the frontmatter contract and sensitivity levels. The example vault is not a managed multi-tenant deployment.

## Connect an agent

### MCP

The service exposes an MCP endpoint at `http://127.0.0.1:8765/mcp/` and a stdio bridge at `.venv/bin/pir-mcp`. The bridge reads the local token file itself and calls the local API. It never accesses the vault or database directly, and the token is never put in model context.

OpenCode can use the stdio bridge. Replace the absolute paths with your checkout path.

```json
{
  "mcp": {
    "servers": {
      "pir": {
        "type": "local",
        "command": ["/absolute/path/to/personal-intelligence/.venv/bin/pir-mcp"],
        "cwd": "/absolute/path/to/personal-intelligence"
      }
    }
  }
}
```

Claude Code can add the same bridge at user scope.

```sh
claude mcp add --scope user --transport stdio pir -- \
  /absolute/path/to/personal-intelligence/.venv/bin/pir-mcp
```

Clients that support remote MCP with a bearer header can use the HTTP endpoint. Do not put the token in a project file. See `docs/MCP_INTEGRATION.md` for the tool list, scopes, audit behavior, and HTTP configuration.

### Automatic context injection

Automatic injection is optional and fails open. If PIR is unavailable or no record passes the strict relevance gate, the prompt continues unchanged.

| Client | Path | Setup |
| --- | --- | --- |
| OpenCode | `pir-always` plugin | Add the plugin path in `~/.config/opencode/opencode.json` |
| Claude Code | `pir-hook --client claude-code` | `UserPromptSubmit` hook in `~/.claude/settings.json` |
| Codex | `pir-hook --client codex` | `UserPromptSubmit` hook in `~/.codex/hooks.json`, then trust through `/hooks` |
| Gemini CLI | `pir-hook --client gemini-cli` | `BeforeAgent` hook in `~/.gemini/settings.json` |
| Clients with a custom OpenAI-compatible base URL | Opt-in local proxy | `PIR_PROXY_ENABLED=true` and point the agent at `http://127.0.0.1:8765/proxy/openai/v1` |
| Clients without a prompt hook or custom base URL | Explicit MCP tools or rules | Cursor `beforeSubmitPrompt`, for example, cannot inject context |

OpenCode plugin configuration. The plugin package path is local.

```json
{
  "plugins": [
    {
      "package": "/absolute/path/to/personal-intelligence/plugins/pir-always",
      "options": {
        "maxRecords": 5,
        "timeoutMs": 2000,
        "includeRestricted": false
      }
    }
  ]
}
```

Hook commands and exact JSON snippets are in `docs/HOOK_INTEGRATION.md`. Hooks send a length-capped, code-fence-stripped prompt to the local strict retrieval path and return `additionalContext` only. They do not write prompts to the vault or the audit log.

The `pir-always` plugin also lists quarantined evidence in its session bootstrap and points the owner to the local review page. It tells the agent not to approve evidence itself.

The local model proxy is disabled by default and only registers when `PIR_HOST` is a loopback address. It currently rewrites OpenAI-compatible `POST /chat/completions` requests, prepends the same strict `<pir_context>` block to the latest user message, forwards provider credentials in memory only, streams responses back, and fails open on retrieval errors. Other provider protocols are not implemented yet. See `docs/MODEL_PROXY.md`.

## Command line

```sh
uv run pir retrieve --limit 5 "your search query"
uv run pir project new "My Project" --description "What it is" --repo ~/Projects/my-project --subfolder
uv run pir project list
uv run pir project audit --root ~/Projects
uv run pir log add alpha --title "Session title" --goal "What changed" --action "What was done" --evidence "How it was verified" --next "Next step"
uv run pir capture note "Inbox/note.md"
uv run pir capture status
uv run pir memory review
uv run pir memory retire <record-id> --note "no longer true"
uv run pir evidence pending
uv run pir evidence verify <evidence-record-id> --note "source checked"
```

The example `alpha` in `pir log add` stands for the project id or resolved project record. Inbox capture moves a note from `vault/Inbox/` into its domain folder, validates frontmatter, indexes it, and removes the inbox source. Memory candidates and feedback proposed by agents start as pending. Approval stays local through `pir memory approve` and is deliberately not exposed over MCP. Use `pir memory approve <candidate-id> --supersede` to approve a conflicting candidate and retire the old record, or `pir memory retire` to retire a stale fact without a replacement.

To review quarantined evidence without the CLI, open `http://127.0.0.1:8765/review/evidence` in a local browser and paste the token from `~/Library/Application Support/PIR/api_token`. The page lists pending evidence with its sources and lets the owner approve each record. Approval writes the same audit event as `pir evidence verify`.

## Data model and security

- Records live under `vault/` in numbered domains: identity, cognition, communication, knowledge, projects, preferences, feedback, memory, evidence, dashboards, and intellectual standards.
- Frontmatter carries an id, title, domain, record type, confidence, verification, sensitivity, sources, related records, tags, version, and writer fields `created_by`, `created_at`, `updated_by`, and `updated_at`. Agent labels come from self-reported MCP client metadata or the local `PIR_AGENT_NAME` override. They are provenance, not authentication. Invalid records are skipped and reported.
- Deprecated records carry `status: deprecated` and `superseded_by`, while replacement records carry `supersedes`. Deprecated records stay readable by id but are excluded from search and automatic prompt context.
- Sensitivity is one of `general`, `private`, `restricted`, or `secret`. Retrieval excludes `secret` always and excludes `restricted` unless an admin-scoped request opts in with `include_restricted`.
- `restricted` memory stays in `vault/07-Memory/restricted/` with owner-only permissions. Secrets belong in the operating system or tool environment, never in the vault or SQLite.
- The service binds to `127.0.0.1` only. The HTTP API and MCP endpoint require a local bearer token. The token file is generated with `0600` permissions and is not stored in the repository or database.
- The proxy and hooks are local adapters. Hooks fail open silently, and the proxy requires explicit opt-in. Neither logs prompt bodies, response bodies, or provider credentials.
- Saved external evidence starts with `confidence: unverified`, `verification: retrieved-source`, and its source URL. Strict prompt injection excludes unapproved evidence records until the owner verifies them with the local review page or CLI. Explicit evidence and search tools can still inspect them with provenance.
- There is no hosted control plane. Remote access and remote administration are not enabled.

Before publishing a fork or making a copy public, review every tracked file for personal data, local absolute paths, tokens, and private project notes.

## Configuration

Settings use the `PIR_` prefix in the environment or `.env`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `PIR_VAULT_PATH` | repository `vault/` | Markdown vault root |
| `PIR_DB_PATH` | `~/Library/Application Support/PIR/pir.sqlite3` | SQLite index path |
| `PIR_HOST` | `127.0.0.1` | Bind address. Keep loopback for local use |
| `PIR_PORT` | `8765` | Service port |
| `PIR_WATCHER_ENABLED` | `true` | Watch vault changes |
| `PIR_RECONCILE_INTERVAL_SECONDS` | `300` | Periodic full reconciliation interval |
| `PIR_AUTO_CAPTURE_INBOX` | `true` | Capture stable inbox notes automatically |
| `PIR_AUTO_CAPTURE_MIN_AGE_SECONDS` | `60` | Minimum age before auto-capture |
| `PIR_SEARCH_PROVIDER` | `bing` | External evidence provider (`none` disables) |
| `PIR_PROXY_ENABLED` | `false` | Enable the opt-in local model proxy |
| `PIR_PROXY_OPENAI_BASE_URL` | `https://api.openai.com` | Upstream fixed by server config |
| `PIR_PROXY_TIMEOUT_SECONDS` | `300` | Streaming read timeout for the proxy |

The included `scripts/install_launch_agent.sh` writes explicit environment variables into the LaunchAgent plist. Export overrides before running it to change the values.

## Project layout

```text
personal-intelligence/
├── docs/               architecture, data model, security, operations, ADRs
├── evaluations/        golden tasks, negative prompt set, runner and reports
├── plugins/pir-always/ OpenCode context injection plugin
├── reports/            phase reports and maintenance notes
├── scripts/            LaunchAgent installer and vault validator
├── server/             FastAPI service, indexer, retrieval, MCP, hooks, proxy
├── site/               self-contained interactive architecture map
├── tests/              pytest suite
├── vault/              Markdown knowledge vault and templates
├── AGENTS.md           working contract used by coding agents
├── pyproject.toml
└── uv.lock
```

## Test and evaluate

```sh
uv run pytest -q
uv run python scripts/validate_vault.py
```

The retrieval runner reads an isolated copy of the index. Point `PIR_VAULT_PATH` and `PIR_DB_PATH` at an isolated vault and database before recording results.

```sh
uv run python evaluations/runner.py \
  --dataset evaluations/datasets/plugin_prompts.jsonl \
  --rerank --strict --label plugin-prompts
```

The bundled golden tasks and recent snapshots reference the included vault and service version. After replacing the vault with your own records, write your own tasks. The deterministic retrieval change improved precision substantially on the bundled sets while keeping hit rate at or above the prior baseline. Details and snapshot metadata are in `docs/EVALUATION.md` and `docs/ADR/0008-deterministic-relevance-gating.md`.

## Benchmarks and test evidence

These are measured snapshots, not permanent guarantees. They were recorded on 2026-12-24 on an Apple M1 Pro with 32 GB RAM and macOS 26.3.1, using Python 3.15.2, PIR 0.12.0, and an isolated copy of the 37-record vault. Re-run the commands after changing the vault, ranking, or proxy implementation.

### Retrieval quality

Config is `limit=5`, `fallback=false`, and strict mode for prompt injection. Negative clean rate is the share of prompts that should inject nothing and returned zero records.

| Dataset | Tasks | Hit rate | Recall@5 | Precision@5 | MRR | Negative clean |
| --- | --- | --- | --- | --- | --- | --- |
| English golden, before relevance gating | 20 | 0.95 | 0.90 | 0.24 | 0.875 | n/a |
| English golden, current | 20 | 0.95 | 0.85 | 0.80 | 0.90 | n/a |
| Indonesian golden, before relevance gating | 10 | 1.00 | 0.90 | 0.22 | 0.70 | n/a |
| Indonesian golden, current | 10 | 1.00 | 0.85 | 0.925 | 1.00 | n/a |
| Plugin prompts, strict, rerank off | 24 | 1.00 | 0.9231 | 0.2769 | 0.7372 | 0.4545 |
| Plugin prompts, strict, rerank on | 24 | 1.00 | 0.7949 | 0.9487 | 0.9487 | 1.00 |

The plugin prompt set has 13 positive and 11 negative tasks. Recall at 5 falls slightly by design because the 80 percent score cutoff drops supplementary tail records. Hit rate stays at or above the prior level while precision rises sharply. Rendered injected text on the plugin set averaged 202.71 characters with reranking versus 2689.33 without. These values come from a fresh isolated rerun. Dated JSON reports are in `evaluations/results/` and can drift slightly as vault content changes.

### Deterministic retrieval latency

Six representative queries covering Indonesian, English, project status, and a negative follow-up were run against an isolated index. After 10 rounds of warm-up, 1500 `Retriever.search` calls were sampled in one local process with strict mode, limit 5, and fallback disabled.

| Samples | Mean | p50 | p95 | p99 | Max |
| --- | --- | --- | --- | --- | --- |
| 1500 | 4.83 ms | 5.21 ms | 6.07 ms | 6.89 ms | 11.99 ms |

This is in-process retrieval only on a warm local cache. HTTP handling, connection setup, and larger vaults add overhead, and these figures are not an SLA.

### Local model proxy memory

The opt-in proxy runs in the same service process. This isolated check used a one-record vault and a local HTTP upstream. RSS was sampled with `ps` while requests passed through the proxy. The response stream is relayed in chunks and is not fully buffered.

| Workload | RSS before | Peak RSS | RSS after |
| --- | --- | --- | --- |
| Idle service baseline | n/a | 104.1 MB | 104.1 MB |
| 200 sequential small requests (~1 KB) | 104.1 MB | 108.1 MB | 108.1 MB |
| One 1 MB injected request | 108.1 MB | 112.1 MB | 112.1 MB |
| One 5 MB injected request | 112.1 MB | 138.4 MB | 138.4 MB |
| One 20 MB injected request | 138.4 MB | 252.8 MB | 252.8 MB |
| 8 concurrent 2 MB injected requests | 252.8 MB | 286.0 MB | 286.0 MB |

Typical text prompts add little memory. Large inline multimodal payloads are copied several times during JSON parsing and rewriting, and Python can retain allocated memory after a large request. The concurrent row starts from the retained high-water mark of the 20 MB test. The proxy streams responses and does not accumulate response bodies.

### Test and deployment checks

- `uv run pytest -q` reports 147 passed, covering retrieval, API, MCP, hooks, proxy, memory, conflict retirement, capture, security, provenance quarantine, writer attribution, migration, evaluation, and site checks.
- `uv run python scripts/validate_vault.py` passes with 37 records checked and zero errors in the measured workspace.
- `uv run pir doctor` reports OK for vault, database directory, FTS5, indexed records, index timestamp, and restricted-directory permissions.
- Live `/health` returned `status: ok`, watcher running, MCP ready, zero index errors, and the proxy disabled.
- A manual `pir-hook` call returned a valid `UserPromptSubmit` JSON envelope with `<pir_context>`.
- The GitHub Pages workflow deployed the interactive map and the hosted URL returned HTTP 200.
- Chrome headless checks verified light and dark rendering, node selection, flow step changes, zoom, reset, theme toggle, and deep-link URL updates.

## Further reading

- `docs/ARCHITECTURE.md` for components, request paths, and deployment.
- `docs/DATA_MODEL.md` for records, frontmatter, SQLite tables, and sensitivity.
- `docs/RETRIEVAL_DESIGN.md` for query shaping, ranking, gating, and snippets.
- `docs/MCP_INTEGRATION.md` for MCP tools, scopes, transports, and auditing.
- `docs/HOOK_INTEGRATION.md` for Claude Code, Codex, and Gemini CLI hooks.
- `docs/MODEL_PROXY.md` for the opt-in OpenAI-compatible proxy and its limits.
- `docs/SECURITY.md` and `docs/OPERATIONS.md` for threat boundaries, service lifecycle, logs, backup, and restore.
- `docs/EVALUATION.md` for metrics, datasets, and reporting rules.
- `docs/ADR/` for the decisions behind local-first storage, FTS5, MCP, memory, retrieval gating, hooks, proxy, evidence quarantine, evidence review, writer attribution, and memory retirement.

## License

MIT License. Copyright (c) 2026 Ahmad Naufal Muzakki ([hiiamanop](https://github.com/hiiamanop)).

You are free to use, copy, modify, merge, publish, distribute, sublicense, and sell copies of this software, including in forks and commercial projects. The condition is that the copyright notice and permission notice in [`LICENSE`](LICENSE) stay with all copies or substantial portions of the software. Keep the `LICENSE` file in forks and credit Ahmad Naufal Muzakki and this repository where practical.
