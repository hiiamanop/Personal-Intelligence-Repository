# Personal Intelligence Repository

PIR is a shared intelligence infrastructure for Ahmad. It gives multiple AI agents a consistent, permissioned understanding of his knowledge, work, preferences, and intellectual standards.

Status: Phase 6 complete. The vault, index, retrieval API, MCP tools, memory candidate workflow, evidence research tools, project work logs, Obsidian inbox capture, generated dashboards, evaluation lab, specialist agents, health endpoint, watcher, and LaunchAgent are running locally. The system is in evaluation-driven maintenance.

## What it is

PIR combines three capabilities.

- A personal knowledge base with facts, projects, decisions, and lessons.
- An intelligence repository that describes how AI should interpret and work with Ahmad.
- A runtime for retrieval, memory updates, evidence, and permissions.

## Architecture direction

- Markdown and YAML frontmatter are the source of truth.
- Obsidian is the human interface.
- SQLite with FTS5 is a derived index.
- FastAPI exposes the core service.
- MCP is a thin adapter for agents.
- The system is local-first and provider-agnostic.

These are decisions, not aspirations. See `docs/ARCHITECTURE.md` and `docs/ADR/`.

## Repository layout

```text
personal-intelligence/
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── DATA_MODEL.md
│   ├── MEMORY_LIFECYCLE.md
│   ├── RETRIEVAL_DESIGN.md
│   ├── EVIDENCE_RESEARCH.md
│   ├── OBSIDIAN_INTEGRATION.md
│   ├── MCP_INTEGRATION.md
│   ├── INTEGRATIONS.md
│   ├── OPERATIONS.md
│   ├── SECURITY.md
│   ├── EVALUATION.md
│   ├── ROADMAP.md
│   ├── PHASE-0.md
│   └── ADR/
├── .opencode/
│   └── agents/
│       ├── intelligence-curator.md
│       ├── knowledge-researcher.md
│       ├── quality-evaluator.md
│       ├── reasoning-analyst.md
│       └── writing-editor.md
├── evaluations/
│   ├── datasets/
│   ├── results/
│   ├── reasoning/
│   ├── writing/
│   ├── model-comparison/
│   ├── agent-compatibility/
│   ├── runner.py
│   └── README.md
├── reports/
│   ├── README.md
│   ├── PHASE-1.md
│   ├── PHASE-2.md
│   └── TEMPLATE.md
├── scripts/
│   ├── install_launch_agent.sh
│   ├── uninstall_launch_agent.sh
│   └── validate_vault.py
├── server/
│   ├── api.py
│   ├── auth.py
│   ├── cli.py
│   ├── config.py
│   ├── context_block.py
│   ├── db.py
│   ├── evidence.py
│   ├── hook.py
│   ├── indexer.py
│   ├── main.py
│   ├── mcp_bridge.py
│   ├── mcp_local.py
│   ├── mcp_tools.py
│   ├── memory.py
│   ├── migrations/
│   ├── models.py
│   ├── proxy.py
│   ├── ranking.py
│   ├── relevance.py
│   ├── retrieval.py
│   ├── vault.py
│   └── watcher.py
├── tests/
├── vault/
│   ├── README.md
│   └── Templates/
├── AGENTS.md
├── README.md
├── pyproject.toml
├── uv.lock
└── .gitignore
```

The `server/` tree contains the Phase 2 core service. MCP is added in Phase 3.

## Start here

Read `docs/PRD.md` for the problem and scope. Read `docs/ARCHITECTURE.md` for the system design. Read `docs/PHASE-0.md` for the deliverables, decisions, risks, and the approval gate. Read `docs/SPEC-OBSIDIAN-INBOX-CAPTURE.md` for the inbox capture design. Open `vault/` in Obsidian for the knowledge source.

## Phase reports

Every completed phase has a review document in `reports/`.

- `reports/PHASE-1.md` covers the knowledge foundation.
- `reports/PHASE-2.md` covers the core backend.
- `reports/PHASE-3.md` covers the MCP adapter.
- `reports/PHASE-4.md` covers memory intelligence.
- `reports/PHASE-5.md` covers evidence and research.
- `reports/PHASE-6.md` covers advanced intelligence and evaluation.

Maintenance notes

- `reports/MAINTENANCE-2026-12-09-pir-always.md` covers the always-on OpenCode plugin.
- `reports/MAINTENANCE-2026-12-09-project-creation.md` covers project record creation.
- `reports/MAINTENANCE-2026-12-09-workflow-hardening.md` covers memory review, Indonesian retrieval, and project coverage.
- `reports/MAINTENANCE-2026-12-09-worklog-capture.md` covers work log capture and the generated project register.
- `reports/MAINTENANCE-2026-12-10-session-bootstrap.md` covers the automatic session bootstrap and capture reminders.
- `reports/MAINTENANCE-2026-12-10-inbox-capture.md` covers Obsidian inbox capture, index health, and periodic reconciliation.

## Run the service

The service runs as a macOS LaunchAgent on login and listens on `127.0.0.1:8765`.

```sh
./scripts/install_launch_agent.sh
curl http://127.0.0.1:8765/health
~/.local/bin/uv run pir doctor
```

The API exposes health, retrieval, record lookup, and reindex endpoints. See `docs/OPERATIONS.md` for start, stop, logs, and troubleshooting.

## MCP

The core service exposes an MCP endpoint at `http://127.0.0.1:8765/mcp/`. The endpoint requires the local bearer token at `~/Library/Application Support/PIR/api_token`.

OpenCode uses the `pir` local MCP server, which runs the stdio bridge `.venv/bin/pir-mcp`. The bridge reads the token and calls the local API. It does not access the vault or database directly.

The MCP tools cover knowledge search, record lookup, context packages, the personal profile, project context, communication preferences, cognitive preferences, and intellectual standards.

Phase 4 adds memory proposal and feedback tools. Agents can create pending candidates, review pending candidates, and read memory history. They cannot approve candidates. Owner approval stays in the local CLI.

Phase 5 adds evidence tools. Agents can search stored and external evidence, fetch a public source, read evidence records, and save research references. Saved evidence is not personal memory.

## Evidence research

The evidence service uses Bing RSS as a best-effort default provider and requires no API key. The provider is replaceable.

`search_external_evidence` combines local evidence records with external results. `fetch_external_source` extracts readable text from a public page. `save_research_reference` writes a Markdown evidence record under `08-Evidence` with the source, finding, interpretation, and uncertainty.

Source assessment is heuristic. The agent must read the source and judge the claim. Private and loopback URLs are rejected.

## Create a project record

Use the project command for every new project that should live inside PIR.

```sh
uv run pir project new "Alpha" --description "A short project description." --repo ~/Projects/alpha --subfolder
uv run pir project list
uv run pir project audit --root ~/Projects
```

The name in the examples is illustrative. `--subfolder` writes `04-Projects/alpha/project.md` and leaves room for more notes in the same project folder. The flat form writes `04-Projects/project-alpha.md`.

`pir project list` lists project records. `pir project audit` scans immediate Git repositories under the root and compares them with the `repo` field in project records. Add `--fix` to create records for missing repositories. The audit also reports projects that still contain placeholder content or have no work log entry.

The command writes valid frontmatter, indexes the record immediately, records an audit event, and refuses to overwrite an existing project. The code repository stays separate. The command creates the PIR project record, not a new Obsidian vault.

You do not have to run the CLI. When you explicitly ask the agent to start a project and confirm the name and scope, the agent calls the PIR `create_project` MCP tool. The CLI remains available for manual use.

## Work log

Every project record has a `## Work log` section. Append a structured entry at the end of a work session.

```sh
uv run pir log add alpha --title "Session title" --goal "What the session set out to do." --action "What changed." --decision "What was decided and why." --evidence "What was verified and how." --next "The next concrete step." --status "Current project status."
```

The entry records the goal, actions, decisions, evidence, and next step. It updates the project status when `--status` is provided, bumps `updated`, `last_verified`, and `version`, and reindexes the record. The project register at `09-Dashboards/project-register.md` is regenerated automatically.

The agent can call the `append_work_log` MCP tool with the same fields. The rule in `AGENTS.md` requires it at the end of a project session. Do not store raw chat.

## Inbox capture

Free-form Obsidian notes live in `vault/Inbox/`. PIR does not index the inbox until a note is captured.

```sh
uv run pir capture note "Inbox/my-note.md"
uv run pir capture all
uv run pir capture status
```

Capture reads the note, writes valid frontmatter, moves it into its domain folder, indexes it, and removes the inbox source. The body is preserved. Failed notes stay in place.

User-authored notes start as `confidence: unverified` and `verification: pending`. They are not agent proposals and do not require memory approval.

`09-Dashboards/inbox.md` lists waiting notes and indexing errors. The native Obsidian Templates plugin points to `Templates/`, and Daily Notes write to `Inbox/Daily/`.

Capture runs automatically when PIR starts and when a new OpenCode session is created. Notes modified within the last 60 seconds are skipped, and today's daily note stays in `Inbox/Daily/`. Older daily notes are captured into `07-Memory`. Configure the plugin with `autoCaptureInbox` and `autoCaptureMinAgeSeconds` when needed.

The service reconciles the vault every 300 seconds by default. Configure it with `PIR_RECONCILE_INTERVAL_SECONDS`. The health endpoint reports `index_errors` and `last_sync_at`.

Agents can call `capture_note`, `capture_inbox`, and `capture_status` through MCP.

## Always-on PIR in OpenCode

The `pir-always` plugin injects a compact PIR context package into every OpenCode model request when relevant records exist, using a prompt-specific retrieval gate. The plugin lives at `plugins/pir-always` and is loaded globally through `~/.config/opencode/opencode.json`.

Behavior

- It extracts the latest user message, strips fenced code blocks, caps the length, and queries the local PIR retrieval API with `fallback: false` and `strict: true`. The server removes stopwords and gates relevance.
- It injects at most five records and about 4200 characters. The server usually returns one or two records after the relevance cutoff and score filtering.
- It renders the server `snippet` of up to 700 characters per record, with the full record content as fallback for an older server.
- It excludes restricted records by default.
- It fails open. If PIR is unavailable or no relevant records exist, the prompt continues normally.
- It logs injection counts to `~/Library/Logs/PIR/plugin.log` without logging prompt text.

Session bootstrap

On a new session, the plugin asks PIR for the project that matches the session directory, the projects that still need attention, and the pending memory candidates. It injects a `<pir_session>` block once per session with the current project status, the latest work log, the attention list, and the capture instruction.

On later turns, it injects a short `<pir_capture>` reminder until the session contains an `append_work_log` tool call. The plugin does not write the work log itself. The agent writes the summary because the summary needs judgment, and the plugin only enforces that the step happens.

The plugin checks the PIR health endpoint when it loads and logs the service version, record count, and watcher state. The bootstrap is automatic. The work log content remains explicit.

The plugin does not store raw prompts in PIR. It sends a length-capped prompt with fenced code removed and `strict: true` to the local retrieval API. The server shapes the query and only injects records that pass the stricter gate. The plugin renders the matching passage snippet instead of the first characters of a record.

## Prompt hooks in other agents

Agents with a pre-prompt hook can use the shared `.venv/bin/pir-hook` adapter for the same strict retrieval and `<pir_context>` block. The adapter reads the client hook JSON from stdin, strips fenced code blocks, calls the local API with `strict: true`, and writes the client-specific `additionalContext` JSON. It fails open with exit 0 and no stdout on errors.

- Claude Code uses `UserPromptSubmit` in `~/.claude/settings.json`.
- Codex uses `UserPromptSubmit` in `~/.codex/hooks.json` and must be trusted through `/hooks`.
- Gemini CLI uses `BeforeAgent` in `~/.gemini/settings.json`.
- Cursor `beforeSubmitPrompt` cannot inject context, and clients without a prompt hook keep using explicit MCP tools or rules.

Configuration snippets, timeouts, and limits are in `docs/HOOK_INTEGRATION.md`. The decision is recorded in `docs/ADR/0009-local-prompt-hooks.md`.

## Local model proxy

An opt-in local proxy can inject PIR context for agents without prompt hooks if the agent allows a custom OpenAI-compatible Chat Completions base URL. It is disabled by default and runs only when `PIR_HOST` is loopback.

Enable it with `PIR_PROXY_ENABLED=true` and point the agent at `http://127.0.0.1:8765/proxy/openai/v1`. The proxy forwards provider credentials without storing them, prepends the same strict `<pir_context>` block to the latest user message, streams responses back unchanged, and fails open by forwarding the original request. Only OpenAI-compatible Chat Completions is rewritten in this slice. See `docs/MODEL_PROXY.md` and `docs/ADR/0010-local-model-proxy.md`.

## Evaluation lab

The evaluation lab measures retrieval, reasoning, writing, memory behavior, research quality, and agent compatibility.

```sh
uv run python evaluations/runner.py --output evaluations/results/retrieval_baseline.json
uv run python evaluations/runner.py --rerank --label retrieval-rerank --output evaluations/results/retrieval_rerank.json
```

Retrieval metrics depend on vault state. Project work logs grow the records that can be returned, so stored numbers are historical snapshots, not a permanent baseline. Re-run the runner against an isolated copy of the current vault and record the date, service version, record count, dataset, limit, rerank setting, and strict setting before comparing results. Current snapshots from 2026-12-24 on a 37-record vault are in `evaluations/results/` and summarized in `docs/EVALUATION.md`.

The deterministic relevance path is enabled. FTS5 column weights favor title and tags, query shaping removes stopwords and expands a small bilingual lexicon, IDF-weighted coverage gates records, an 80 percent score cutoff drops weak tails, and prompt injection receives a passage snippet. Prompt injection sets `strict: true`. Neural semantic retrieval remains deferred under `docs/ADR/0006-semantic-retrieval-deferred.md`, and the ranking decisions are recorded in `docs/ADR/0008-deterministic-relevance-gating.md`.

The plugin prompt set has 24 tasks in `evaluations/datasets/plugin_prompts.jsonl`, 13 positive and 11 negative, and is the primary check for always-on injection. The older Indonesian retrieval set has 10 tasks. Both improved precision substantially in the 2026-12-24 snapshot while hit rate stayed at or above the pre-change level. The runner supports negative tasks with an empty expected list, measures false injections, and reports rendered snippet size separately from full record context.

The writing and reasoning rubrics are in `evaluations/`. The model comparison protocol and agent compatibility checklist are in `evaluations/`.

## Specialist agents

The project includes five read-only specialist subagents in `.opencode/agents/`.

- `reasoning-analyst`
- `writing-editor`
- `knowledge-researcher`
- `quality-evaluator`
- `intelligence-curator`

Use a specialist when its capability is actually needed. Do not run every specialist for every task.

## Memory review

Agents propose candidates. The owner resolves them locally.

```sh
uv run pir memory review
uv run pir memory list --status pending
uv run pir memory show <candidate-id>
uv run pir memory approve <candidate-id> --confidence confirmed --note "..."
uv run pir memory reject <candidate-id> --note "..."
uv run pir memory history --limit 20
```

`pir memory review` is the fast path. It walks pending candidates one by one and lets the owner approve, reject, skip, or quit. The plugin also surfaces a pending summary at the start of a new OpenCode session.

Approval writes a Markdown record, indexes it, and records an audit event. A conflict with a confirmed record blocks approval until the owner resolves it manually.

## Validate the vault

```sh
~/.local/bin/uv run python scripts/validate_vault.py
~/.local/bin/uv run pytest -q
```


## Principles

- Truth over agreement.
- Evidence over speculation.
- Root causes over patches.
- Markdown over lock-in.
- Local-first before remote.
- Explicit validation over silent assumptions.
- Human-readable knowledge over opaque storage.
