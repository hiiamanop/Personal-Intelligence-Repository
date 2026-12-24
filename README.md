# Personal Intelligence Repository

PIR is a local-first personal intelligence layer for AI agents. It gives multiple agents one shared source of knowledge, projects, preferences, evidence, and working standards.

Markdown and YAML frontmatter are the source of truth. SQLite with FTS5 is a rebuildable index. FastAPI owns the service. MCP and lifecycle hooks connect agents. Everything runs on your machine, bound to localhost, with no hosted PIR service and no PIR dependency on a specific model provider.

The current implementation covers retrieval, memory proposals and review, external evidence, project work logs, Obsidian inbox capture, an always-on OpenCode plugin, prompt hooks for other agents, and an opt-in local model proxy. Neural embeddings remain deferred until an evaluation shows a gap that deterministic retrieval cannot solve.

## What it does

- Stores personal knowledge as readable Markdown records with validated YAML frontmatter.
- Indexes the vault into SQLite FTS5 with deterministic query shaping, field-weighted BM25, relevance gating, and passage snippets.
- Exposes the same tools to every agent over MCP, using either the local HTTP endpoint or the `pir-mcp` stdio bridge.
- Separates knowledge from agent memory proposals. Agents can propose candidates and feedback, while only the owner can approve them through the local CLI.
- Supports external evidence search, safe public-page fetching, source assessment, and saved evidence records.
- Tracks projects and append-only work logs in project records.
- Captures free-form notes from an Obsidian inbox into valid records without dropping the original body.
- Provides optional automatic context injection through the OpenCode plugin, prompt hooks for Claude Code, Codex, and Gemini CLI, and an opt-in OpenAI-compatible local model proxy.
- Includes a retrieval evaluation lab with golden tasks and negative prompts that should inject nothing.

## Requirements

- macOS for the included LaunchAgent installer and service lifecycle.
- Python 3.12 or newer.
- [uv](https://docs.astral.sh/uv/) for dependencies and command entry points.
- Obsidian is optional. The service works without it.

The core server is Python and can be started manually with `uv run pir serve` and explicit `PIR_VAULT_PATH` and `PIR_DB_PATH` on other systems, but the automated login setup and operations scripts target macOS.

## Quick start

```sh
git clone https://github.com/hiiamanop/Personal-Intelligence-Repository.git
cd personal-intelligence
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
```

The example `alpha` in `pir log add` stands for the project id or resolved project record. Inbox capture moves a note from `vault/Inbox/` into its domain folder, validates frontmatter, indexes it, and removes the inbox source. Memory candidates and feedback proposed by agents start as pending. Approval stays local through `pir memory approve` and is deliberately not exposed over MCP.

## Data model and security

- Records live under `vault/` in numbered domains: identity, cognition, communication, knowledge, projects, preferences, feedback, memory, evidence, dashboards, and intellectual standards.
- Frontmatter carries an id, title, domain, record type, confidence, verification, sensitivity, sources, related records, tags, and version. Invalid records are skipped and reported.
- Sensitivity is one of `general`, `private`, `restricted`, or `secret`. Retrieval excludes `secret` always and excludes `restricted` unless an admin-scoped request opts in with `include_restricted`.
- `restricted` memory stays in `vault/07-Memory/restricted/` with owner-only permissions. Secrets belong in the operating system or tool environment, never in the vault or SQLite.
- The service binds to `127.0.0.1` only. The HTTP API and MCP endpoint require a local bearer token. The token file is generated with `0600` permissions and is not stored in the repository or database.
- The proxy and hooks are local adapters. Hooks fail open silently, and the proxy requires explicit opt-in. Neither logs prompt bodies, response bodies, or provider credentials.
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

## Further reading

- `docs/ARCHITECTURE.md` for components, request paths, and deployment.
- `docs/DATA_MODEL.md` for records, frontmatter, SQLite tables, and sensitivity.
- `docs/RETRIEVAL_DESIGN.md` for query shaping, ranking, gating, and snippets.
- `docs/MCP_INTEGRATION.md` for MCP tools, scopes, transports, and auditing.
- `docs/HOOK_INTEGRATION.md` for Claude Code, Codex, and Gemini CLI hooks.
- `docs/MODEL_PROXY.md` for the opt-in OpenAI-compatible proxy and its limits.
- `docs/SECURITY.md` and `docs/OPERATIONS.md` for threat boundaries, service lifecycle, logs, backup, and restore.
- `docs/EVALUATION.md` for metrics, datasets, and reporting rules.
- `docs/ADR/` for the decisions behind local-first storage, FTS5, MCP, memory, retrieval gating, hooks, and the proxy.

## License

MIT License. Copyright (c) 2026 Ahmad Naufal Muzakki ([hiiamanop](https://github.com/hiiamanop)).

You are free to use, copy, modify, merge, publish, distribute, sublicense, and sell copies of this software, including in forks and commercial projects. The condition is that the copyright notice and permission notice in [`LICENSE`](LICENSE) stay with all copies or substantial portions of the software. Keep the `LICENSE` file in forks and credit Ahmad Naufal Muzakki and this repository where practical.
