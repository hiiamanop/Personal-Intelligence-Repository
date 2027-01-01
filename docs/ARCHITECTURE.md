# Architecture

## System context

PIR is a local-first service that owns personal knowledge and exposes it to agents through a small API and an MCP adapter. Obsidian is the human editing interface. Markdown files are the source of truth. SQLite is a rebuildable index.

The system has four external actors.

- the owner, who reads and edits knowledge in Obsidian and validates memory proposals.
- AI agents, which request context and propose memory through MCP or the API.
- External evidence sources, which provide research material.
- Model providers, which receive the minimum context required for a task.

## Design principles

- Knowledge is portable and human-readable.
- The index is disposable. The vault is not.
- The core service owns business logic.
- MCP is an adapter, not the architecture.
- Retrieval is task-aware and budgeted.
- Provenance and confidence travel with the data.
- Security boundaries are explicit.
- Local-first before remote.
- No infrastructure without a measured requirement.

## Components

### Vault

A directory of Markdown files with YAML frontmatter. It contains the knowledge records, templates, and dashboards. Obsidian can open it directly. Git records its history.

### Vault watcher

Watches the vault for file creation, modification, deletion, and rename. It computes content hashes, ignores Obsidian internal files, and sends change events to the indexer.

### Indexer

Parses frontmatter and body content, validates records, extracts tags and wikilinks, and writes to SQLite in a transaction. It records file hashes and timestamps so it can detect drift.

### SQLite store

Stores record metadata, links, evidence, memory candidates, audit events, and the FTS5 index. It is derived from the vault and can be rebuilt.

### Core service

A FastAPI application that owns retrieval, memory, evidence, validation, and permission logic. It exposes an internal API and is the only component that writes to the database.

### Retrieval engine

Classifies the task, selects relevant domains, queries SQLite and FTS5, ranks results, detects conflicts, and builds a compact context package.

### Memory service

Extracts candidates, checks duplicates and conflicts, assigns confidence and sensitivity, requests validation when needed, consolidates approved records, and writes audit events.

### Project service

Creates project records, appends work log entries, maintains the project status and version, audits changes, and generates the project register dashboard from the vault.

### Evidence service

Searches approved external sources, evaluates source quality, stores evidence records, and returns citations and uncertainty.

### MCP adapter

Exposes a narrow set of tools to agents. It validates input, maps calls to the core service, and returns structured results. It does not contain retrieval or memory logic.

### Obsidian

The primary human interface. It edits Markdown files directly. The backend does not require Obsidian to be running.

## Data flows

### Write path

1. the owner creates or edits a Markdown file in Obsidian.
2. The watcher detects the change.
3. The indexer validates frontmatter and parses the body.
4. The indexer writes record metadata, links, and FTS rows in one transaction.
5. The audit log records the change.

### Read path

1. An agent requests context for a task.
2. The retrieval engine classifies the task and selects domains.
3. It queries metadata and FTS5, then ranks candidates.
4. It checks confidence, sensitivity, freshness, and conflicts.
5. It builds a context package with provenance.
6. The adapter returns the package to the agent.

### Inbox capture path

1. A free-form note sits under `vault/Inbox/` and is not indexed.
2. The owner runs `pir capture` or an agent calls `capture_note`.
3. The capture service validates the path, composes valid frontmatter, writes the destination under the domain folder, and indexes it.
4. The service removes the inbox source only after indexing succeeds.
5. The service audits a `note_captured` event and refreshes the inbox dashboard.

### Session bootstrap path

1. OpenCode loads the `pir-always` plugin and checks the PIR health endpoint.
2. A new session event carries the session location.
3. The plugin asks PIR for the matching project, the attention list, and pending memory.
4. The plugin injects a `<pir_session>` block once and a short `<pir_capture>` reminder until the session contains an `append_work_log` tool call.
5. The agent writes the work log summary. The plugin does not write it.

### Memory proposal path

1. An agent proposes a memory candidate.
2. The memory service checks duplicates and conflicts.
3. It assigns confidence and sensitivity.
4. It creates a pending candidate.
5. the owner reviews and approves, edits, or rejects it.
6. Approved candidates are written to the vault and indexed.
7. The audit log records the decision.

### Work log path

1. A project session ends with a structured summary from the agent.
2. The project service resolves the project record, updates the status when provided, and inserts a dated entry under `## Work log`.
3. The service bumps `updated`, `last_verified`, and `version`, then reindexes the record.
4. The service regenerates `09-Dashboards/project-register.md` from the project records.
5. The audit log records a `worklog_appended` event.

### Evidence path

1. A task needs external information.
2. The evidence service selects source types and searches.
3. It opens primary sources where possible.
4. It records claims, citations, dates, and reliability.
5. It returns evidence with interpretation separated from findings.
6. Useful evidence can be saved as a record after review.

## Deployment

The first version runs on the owner's Mac.

- One PIR core service starts at login as a macOS LaunchAgent and stays alive.
- FastAPI listens on localhost only.
- SQLite lives in a local data directory.
- The service owns the vault watcher, the index, retrieval, memory, evidence, capture, and the MCP endpoint.
- The service runs a full vault reconciliation every 300 seconds by default. The interval is configurable and can be disabled.
- Agents connect to the same MCP endpoint. They do not start their own PIR core.
- A thin stdio bridge is available for agents that do not support remote MCP.
- A thin `pir-hook` executable provides automatic prompt context injection for agents with pre-prompt hooks. Current adapters are Claude Code, Codex, and Gemini CLI. Cursor and clients without that hook use explicit MCP tools.
- An opt-in local model proxy provides prompt injection for agents that only allow a custom OpenAI-compatible base URL. It is disabled by default, binds only when the service host is loopback, and forwards provider credentials without storing them.
- Obsidian opens the vault directory directly.
- Git tracks vault changes.
- Remote access is not enabled by default. If needed later, use a private network such as Tailscale with authentication.
- PIR does not start at boot before login. This is deliberate because the service needs the user session, Keychain, and user file permissions.

## Technology choices

- Python 3.12 or newer for the backend.
- FastAPI for the HTTP API.
- Pydantic v2 for validation and settings.
- SQLite with FTS5 for metadata and full-text search.
- MCP Python SDK for the agent adapter.
- pytest for tests.
- Git for versioning.
- Obsidian for human editing.

The current implementation runs on Python 3.15.2 through uv, with FastAPI 0.165.2, Pydantic 2.14.4, uvicorn 0.56.0, and watchdog 7.1.1. `uv.lock` is the source of truth for resolved versions. The minimum remains Python 3.12.

## Boundaries

- The vault is the source of truth. SQLite is not.
- Obsidian is a client. The backend does not import Obsidian APIs.
- The MCP adapter calls the core service. It does not query SQLite directly.
- Provider-specific model code sits behind an adapter interface.
- Embedding retrieval sits behind an interface and is disabled by default. The deterministic relevance path is enabled. FTS5 column weights favor title and tags over body text. Deterministic query shaping, IDF-weighted concept coverage, strict prompt injection gating, an 80 percent score cutoff, and passage snippets replaced the preserve-top reranker. Work log matches count at one-third weight unless a query asks for history.
- File writes are atomic and validated before they reach the vault.

## Failure modes

- If the watcher misses an event, a periodic reconciliation scan compares file hashes with the index.
- If the index is corrupted, it can be rebuilt from the vault.
- If a file changes during indexing, the indexer retries with the new hash.
- If two writers modify the same file, the system detects the conflict and refuses to overwrite silently.
- If the database is locked, writes fail with a clear error and retry policy.
- If an external provider is unavailable, retrieval still works from local knowledge.
- If Obsidian is closed, the backend continues to operate.

## Security boundaries

- Localhost-only by default.
- Authentication required for any remote access.
- Sensitivity checks before context leaves the process.
- Secrets never enter the vault, database, logs, or prompts.
- MCP tools are scoped and audited.
- Unrestricted file operations are not exposed to agents.

## Decisions recorded as ADRs

- ADR 0001 records the local-first deployment decision.
- ADR 0002 records Markdown as the source of truth.
- ADR 0003 records the thin MCP adapter.
- ADR 0004 records FTS5 before embeddings.
- ADR 0005 records the single-service LaunchAgent lifecycle.
- ADR 0006 records why semantic retrieval was deferred after evaluation.
- ADR 0007 records admin scope requirements for restricted reads and restricted memory candidates.
- ADR 0008 records deterministic relevance gating and passage snippets.
- ADR 0009 records local prompt hooks for multiple agent clients.
- ADR 0010 records the opt-in local model proxy for OpenAI Chat Completions.
- ADR 0011 records quarantine of unapproved external evidence from automatic prompt context.
- ADR 0012 records the local browser page for owner review of quarantined evidence.
- ADR 0013 records writer attribution and UTC timestamps on record writes.
- ADR 0014 records memory conflict review, supersede links, and record retirement.
- ADR 0015 records section-aware Work log context projection for default context tools.
- ADR 0016 records discounted Work log matches in retrieval scoring for non-history queries.

## Risks and mitigations

- Sync complexity. Mitigate with content hashes, atomic writes, and reconciliation scans.
- Retrieval noise. Mitigate with task classification, domain filters, and evaluation.
- Memory drift. Mitigate with confidence levels, provenance, and user validation.
- Prompt injection. Mitigate by treating external content as data and scoping tools.
- Provider lock-in. Mitigate with adapters and model-independent evaluation.
- Overengineering. Mitigate with phase gates and a measured need for new infrastructure.
