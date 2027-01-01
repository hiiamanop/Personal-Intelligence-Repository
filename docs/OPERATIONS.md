# Operations

## Service model

PIR runs as one local core service. The service owns the vault watcher, the SQLite index, retrieval, and the API. Phase 3 adds the MCP endpoint.

The service starts when the owner logs in and stays alive. Agents connect to the same service. Agents do not start their own PIR core.

## Why login instead of boot

A macOS LaunchDaemon starts at boot, before the user logs in. It runs outside the user session and often runs as root. That makes Keychain access, encrypted home directories, and file permissions harder to secure.

A LaunchAgent starts at login and runs as the user. That matches a personal system and keeps the security boundary simple.

PIR is not available while the user is logged out. This is intentional.

## Current installation

- Label is `com.ahmad.pir`.
- Plist is `~/Library/LaunchAgents/com.ahmad.pir.plist`.
- Program is `.venv/bin/python -m server.cli serve`.
- Working directory is `/Users/ahmad/Projects/personal-intelligence`.
- Health endpoint is `http://127.0.0.1:8765/health`.
- MCP endpoint is `http://127.0.0.1:8765/mcp/`.
- API token is `~/Library/Application Support/PIR/api_token`.
- Database is `~/Library/Application Support/PIR/pir.sqlite3`.
- Logs are in `~/Library/Logs/PIR`.
- Install with `./scripts/install_launch_agent.sh`.
- Uninstall with `./scripts/uninstall_launch_agent.sh`.

The plist sets `RunAtLoad` and `KeepAlive` to true, a `ThrottleInterval` of ten seconds, and explicit environment variables for the vault, database, host, port, watcher, log level, and opt-in model proxy settings.

## Health

The service exposes a health endpoint on localhost. The health check reports

- The process status.
- The vault path.
- The database path.
- The indexed record count.
- Whether the watcher is running.
- The last index timestamp.
- The service version.

Run `uv run pir doctor` for the same checks from the terminal, including FTS5 and restricted-directory permissions.

## Logs

Logs live in `~/Library/Logs/PIR`. The service logs startup, shutdown, index errors, watcher errors, and HTTP requests.

Logs must not contain secrets or full restricted record bodies.

## Port, token, and MCP

The service binds to `127.0.0.1:8765`. It is not reachable from another machine.

The API and MCP endpoint require a local bearer token. The service generates the token at `~/Library/Application Support/PIR/api_token` on first startup. The file is owner-only.

The MCP endpoint is `http://127.0.0.1:8765/mcp/`. It exposes retrieval tools and memory proposal tools. It does not expose approval or consolidation.

The stdio bridge at `.venv/bin/pir-mcp` reads the token file and calls the local API. It does not access the vault or database directly.

## Agent connections

OpenCode uses the `pir` local MCP server. The configuration runs the `pir-mcp` bridge from the repository. The bridge connects to the running core service.

Claude Code and Codex can use the same bridge if they support stdio MCP servers, or the HTTP endpoint if they support remote MCP with a bearer header.

Multiple agents share one core service and one index. A new agent must not start a second PIR core.

## Project records

Create a project record for every new project that should stay inside PIR.

```sh
uv run pir project new "Alpha" --description "A short project description." --repo ~/Projects/alpha --subfolder
uv run pir project list
uv run pir project audit --root ~/Projects
```

The name in the examples is illustrative. The flat form writes `04-Projects/project-alpha.md`. The subfolder form writes `04-Projects/alpha/project.md` and leaves room for additional notes in the same folder.

`pir project audit` scans immediate Git repositories under the root and compares them with the `repo` field in project records. Add `--fix` to create records for missing repositories. The audit also reports projects that still contain placeholder content or have no work log entry.

The command writes the frontmatter, indexes the record, records a `project_created` audit event, and refuses to overwrite an existing project. The code repository remains separate. The command does not create a new Obsidian vault.

Agents can create a project record through the `create_project` MCP tool when the owner explicitly asks to start a project and confirms the name and scope. The tool writes to the same vault and audits the action.

## Work log

Project records have a `## Work log` section. Append an entry at the end of a work session.

```sh
uv run pir log add alpha --title "Session title" --goal "What the session set out to do." --action "What changed." --decision "What was decided and why." --evidence "What was verified and how." --next "The next concrete step." --status "Current project status."
```

The project name can be the record id, the title, the folder slug, or the path stem. The entry updates `updated`, `updated_by`, `updated_at`, `last_verified`, and `version`, optionally replaces the status, and reindexes the record. Each appended entry includes a `Written by <writer> at <UTC timestamp>.` line. The project register at `09-Dashboards/project-register.md` is regenerated automatically.

```sh
uv run pir project dashboard
```

The command is also available when the dashboard needs a manual refresh.

Agents call the `append_work_log` MCP tool with the same fields. The entry is a structured summary, not a raw chat transcript. The work log line records the writer label and UTC timestamp, and the project record records the same writer in `updated_by` and `updated_at`. The audit log records a `worklog_appended` event.

MCP writes use the connected client's self-reported `clientInfo` name and version. Set `PIR_AGENT_NAME` in a stdio client's environment when the client metadata is generic. A bridge call without client metadata is recorded as `agent:unknown`. CLI writes use `owner`. Generated dashboards and background maintenance use `service`. Attribution is provenance, not authentication.

## Inbox capture

Free-form Obsidian notes live in `vault/Inbox/`. PIR does not index the inbox until a note is captured.

```sh
uv run pir capture note "Inbox/my-note.md"
uv run pir capture note "Inbox/my-note.md" --domain 05-Preferences --type preference
uv run pir capture note "Inbox/my-note.md" --dry-run
uv run pir capture all
uv run pir capture status
```

Capture writes valid frontmatter, moves the note to `vault/<domain>/<record-id>.md`, indexes it, and removes the inbox source. The body is preserved. Failed notes stay in place. The status command refreshes `09-Dashboards/inbox.md`.

Capture also runs automatically when the PIR service starts and when the OpenCode plugin loads or a new session is created. The automatic path skips notes modified within `PIR_AUTO_CAPTURE_MIN_AGE_SECONDS`, default 60 seconds, and skips today's daily note under `Inbox/Daily/`. Older daily notes default to `07-Memory` and `memory`.

The service setting `PIR_AUTO_CAPTURE_INBOX`, default true, controls the startup path. The plugin options `autoCaptureInbox` and `autoCaptureMinAgeSeconds` control the OpenCode path.

User-authored notes start as `confidence: unverified` and `verification: pending`. They do not go through memory approval because they are not agent proposals. Capture keeps the user as `created_by` and records the capturing agent or service in `updated_by` and `updated_at`.

## Index maintenance

The service stores the latest sync result in `index_meta`. The health endpoint exposes `index_errors` and `last_sync_at`.

The service also runs a full reconciliation on `PIR_RECONCILE_INTERVAL_SECONDS`, default 300 seconds. Set the value to zero or less to disable it. The scan runs in a worker thread. If it finds changes or errors, the inbox dashboard is regenerated when its content changes.

```sh
uv run pir doctor
uv run pir index
uv run pir capture status
```

## Memory review

Agents can propose memory and feedback candidates. They cannot approve them. The owner reviews candidates with the local CLI.

```sh
uv run pir memory review
uv run pir memory list --status pending
uv run pir memory show <candidate-id>
uv run pir memory approve <candidate-id> --confidence confirmed --note "..."
uv run pir memory approve <candidate-id> --supersede --note "..."
uv run pir memory retire <record-id> --note "..."
uv run pir memory reject <candidate-id> --note "..."
uv run pir memory history --limit 20
```

`pir memory review` is the fast path. It walks pending candidates one by one and lets the owner approve, reject, skip, or quit. When a candidate conflicts with an active record, the review shows that record and its content next to the candidate. Approving a conflict asks whether to retire the old record.

Approval writes a Markdown record, indexes it, and marks the candidate consolidated. Rejection writes no knowledge. A conflict with a confirmed record blocks approval unless the owner approves with `--supersede` or confirms retirement in the review. Supersede sets `supersedes` on the new record and `status: deprecated` plus `superseded_by` on the old record. `pir memory retire` marks a stale record deprecated without a replacement. Deprecated records stay readable by id but are excluded from search and automatic prompt context.

The always-on plugin includes pending candidates in the session bootstrap and suggests `pir memory review`.

## Evidence research

Agents can search stored evidence and an external provider through `search_external_evidence`. The default provider uses Bing RSS and requires no API key.

`fetch_external_source` fetches a public page and extracts readable text. The text is capped at 8000 characters. Private, loopback, link-local, and reserved addresses are rejected.

`save_research_reference` writes a Markdown evidence record under `08-Evidence`. The record starts as unverified and is not personal memory. It is quarantined from automatic prompt context until verified.

The owner reviews and approves evidence locally through the browser page at `http://127.0.0.1:8765/review/evidence` or the CLI.

```sh
uv run pir evidence pending
uv run pir evidence verify <record-id> --note "source checked"
```

The review page asks for the local API token once and lists pending evidence with its sources, writer, timestamps, and excerpts. Approval from either path sets `confidence: confirmed` and `verification: verified-by-owner`, keeps the original author in `created_by`, records `owner` in `updated_by` and a new `updated_at`, reindexes the record, updates the evidence table, and writes an `evidence_verified` audit event. Approval is not an MCP tool.

The source assessment is heuristic. The agent must read the source and judge the claim.

## Always-on plugin

The `pir-always` OpenCode plugin calls the local retrieval API before model requests and injects a compact context block when relevant records exist. It sends a length-capped prompt with fenced code blocks removed and sets `strict: true`. The server shapes the query, gates weak matches, drops records below 80 percent of the top score, and returns a passage snippet of at most 700 characters per record.

- Plugin path is `plugins/pir-always`.
- Global configuration is in `~/.config/opencode/opencode.json`.
- Logs are in `~/Library/Logs/PIR/plugin.log`.
- The plugin fails open and excludes restricted records by default.
- The plugin logs injection counts, not prompt text.
- Injected records are displayed from the server `snippet` field, with `content` as a fallback for an older server.

On a new session, the plugin builds a bootstrap from `GET /projects/attention?directory=<session-directory>` and `GET /evidence/pending`. It injects the matching project status, latest work log, projects that need attention, pending memory candidates, and pending quarantined evidence into a `<pir_session>` block. It injects the block once per session. For pending evidence it points the owner to `http://127.0.0.1:8765/review/evidence` and tells the agent not to approve evidence itself.

On later turns, the plugin adds a short `<pir_capture>` reminder until the session contains an `append_work_log` tool call. The plugin does not write the work log itself. The agent writes the structured summary, and the reminder makes the step part of the session contract.

The plugin also checks `/health` when it loads and logs the service version, record count, and watcher state.

If the plugin is not injecting, check the PIR service health, the token file, and the plugin log. The project attention endpoint can be tested directly.

```sh
uv run pir project attention --directory ~/Projects/personal-intelligence
```

## Prompt hooks for other agents

The `.venv/bin/pir-hook` adapter provides automatic per-prompt context injection for Claude Code, Codex, and Gemini CLI. It reads the hook event JSON from stdin, sends the prompt to the local `/retrieve` endpoint with `strict: true`, and writes the client-specific JSON output. It fails open with exit 0 and no stdout on errors.

- Claude Code event is `UserPromptSubmit` in `~/.claude/settings.json`.
- Codex event is `UserPromptSubmit` in `~/.codex/hooks.json` and must be trusted through `/hooks`.
- Gemini CLI event is `BeforeAgent` in `~/.gemini/settings.json`.
- The adapter reads the token file itself. Do not put the token in client settings.
- Cursor and clients without a pre-prompt hook do not support automatic injection.

Configuration snippets are in `docs/HOOK_INTEGRATION.md`. A manual check is below.

```sh
printf '%s' '{"hook_event_name":"UserPromptSubmit","prompt":"preferensi tooling aku apa aja?"}' \
  | .venv/bin/pir-hook --client claude-code
```

If there is no output, check service health, the token file, and run the manual check. Empty output is expected for unrelated prompts and when PIR is unavailable.

## Local model proxy

The local model proxy is opt-in and for OpenAI-compatible Chat Completions clients that can change their provider base URL. It is disabled by default.

```sh
PIR_PROXY_ENABLED=true PIR_PROXY_OPENAI_BASE_URL=https://api.openai.com \
  ./scripts/install_launch_agent.sh
```

The agent base URL is `http://127.0.0.1:8765/proxy/openai/v1` for the default upstream. `/health` reports `proxy_enabled`. The proxy starts only when `PIR_HOST` is loopback. It injects the strict context block into the latest user message for `POST .../chat/completions`, forwards provider credentials, streams responses, and fails open on retrieval errors. It does not log prompt bodies, response bodies, or provider credentials.

If a client gets a proxy error, check `/health`, the upstream URL, and the provider response. A 502 means the configured upstream provider could not be reached. A 404 means the proxy is disabled or the service host is not loopback. Configuration, limits, and a client example are in `docs/MODEL_PROXY.md`.

## Audit

MCP tool calls are recorded in the `audit_log` table. The record includes the tool name, arguments, result count or found flag, actor, and timestamp.

Memory proposals, duplicates, approvals, rejections, evidence saves, and evidence verifications write lifecycle events to the same table.

Secrets and full restricted record bodies are not written to the audit log.

## Start and stop

- `launchctl kickstart -k gui/$UID/com.ahmad.pir` restarts the service.
- `launchctl print gui/$UID/com.ahmad.pir` shows its state.
- `./scripts/uninstall_launch_agent.sh` stops and removes it.
- `uv run pir doctor` checks configuration and index health.
- `uv run pir index` rebuilds the index.
- `curl http://127.0.0.1:8765/health` checks the HTTP endpoint.

## Development workflow

Use a linked Git worktree on a separate branch for changes to code, tests, evaluation harness, or repository documentation. Keep the primary `main` worktree clean for the running service and routine vault records.

```sh
git worktree add ../.worktrees/<name> -b work/<topic>
```

Set `PIR_VAULT_PATH` and `PIR_DB_PATH` to isolated paths inside the worktree before indexing, running evaluations, or touching data. Do not point a second PIR service at the live database.

Run the tests before committing and before restarting the service.

```sh
uv run pytest -q
uv run python scripts/validate_vault.py
```

Commit on the worktree branch, push it, and open a pull request to `main`. Do not merge directly. Leave the pull request for owner review unless the owner explicitly asks for it to be merged.

```sh
git push -u origin work/<topic>
gh pr create --fill
```

After a pull request is merged, update local `main` and restart the LaunchAgent when service code changed.

```sh
launchctl kickstart -k gui/$UID/com.ahmad.pir
```

Do not start a second PIR process while the LaunchAgent is running.

## Reliability baseline

The Sprint 5 baseline was measured on 2026-12-19 on an Apple M1 Pro with 32 GB RAM and 10 logical CPUs, macOS 26.3.1, Python 3.15.2, and 23 indexed records. The dataset was the 30 golden retrieval tasks, 20 English and 10 Indonesian, using `rerank=true`, `fallback=false`, and `limit=5`. Samples were sequential after two warmup passes. Latency is in milliseconds.

| Path | Samples | p50 | p95 | p99 | Mean |
| --- | --- | --- | --- | --- | --- |
| In-process `Retriever.search` | 3,000 | 0.811 | 0.964 | 1.158 | 0.832 |
| HTTP `POST /retrieve` on isolated service | 300 | 1.820 | 2.215 | 5.475 | 1.901 |

English reranked context averaged 16,138.2 characters, with a median of 7,729 and a maximum of 63,852. The distribution is heavy-tailed because long project records can enter the top five. Re-measure after major vault growth, ranking changes, or hardware changes. These measurements are a local baseline, not a production guarantee.

The initial local reliability target is HTTP retrieval p95 at or below 10 ms on this baseline setup, a healthy `/health` response, watcher running, and zero index errors. The target is not yet enforced by continuous metrics or alerting.

## Restore drill

Use a temporary directory and isolated database paths. Never rebuild over the live database during a drill.

```sh
tmp=$(mktemp -d)
cp -R vault "$tmp/vault"
PIR_VAULT_PATH="$tmp/vault" PIR_DB_PATH="$tmp/pir.sqlite3" uv run pir index
PIR_VAULT_PATH="$tmp/vault" PIR_DB_PATH="$tmp/pir.sqlite3" uv run pir doctor
PIR_VAULT_PATH="$tmp/vault" PIR_DB_PATH="$tmp/pir.sqlite3" uv run python evaluations/runner.py --rerank --label restore-check
rm -rf "$tmp"
```

Compare the restored record count and retrieval metrics against a fresh baseline from the same vault. The 2026-12-19 drill rebuilt 23 records in about 199 ms into a 438 KB database, exited `pir doctor` cleanly, and matched all three retrieval configurations exactly, including every returned record id and context size.

Git archives do not preserve directory permission 0700. A fresh Git restore produced `vault/07-Memory/restricted` at 0755 and its README at 0644. After restoring from Git, run the following before starting the service.

```sh
chmod 700 vault/07-Memory/restricted
find vault/07-Memory/restricted -type f -exec chmod 600 {} +
```

## Failure modes and operator actions

| Failure | Detection | Operator action |
| --- | --- | --- |
| Service is not listening | `curl /health` fails or `launchctl print gui/$UID/com.ahmad.pir` is inactive | Read `~/Library/Logs/PIR/pir.err.log`, fix the cause, then `launchctl kickstart -k gui/$UID/com.ahmad.pir`. Do not start a second core process. |
| Index is stale or sync errors appeared | `/health` shows index_errors above zero or old last_sync_at | Read the error, fix the vault file, run `uv run pir doctor`, then `uv run pir index`. |
| SQLite database is locked or corrupt | Write or index failures and lock/corruption messages in the error log | Stop the service, preserve the database file, restore from backup or rebuild from the vault with an isolated database first, then swap it in and restart. |
| Disk or permissions problem | `pir doctor` reports a missing path or wrong restricted permission, or the disk is full | Free space and restore owner-only permissions for the token, database, and restricted vault files. Re-run `pir doctor`. |
| Authentication or restricted access is rejected | API returns 401 or 403, or audit_log has auth_failed or restricted_access_denied | Verify the token file, token scopes, and request header. Do not paste tokens into chat or logs. Revoke and regenerate the token if exposure is suspected. |
| External evidence provider fails | Evidence search returns errors while local results still work | Continue with local retrieval and stored evidence. Check the provider or network, and record the failed search when it affects a claim. |
| Logs, audit rows, or context grow without bound | Log files, database size, or per-task context chars rise across drills | Review retention and context size. Rotate logs manually while the service is stopped or restarted, and re-run the context evaluation before changing ranking or context policy. |

## Backup

- The vault is tracked in Git.
- The SQLite database is backed up or rebuilt from the vault.
- Before a migration, create a backup and verify the restore path using the restore drill above.
- Logs are monitored and rotated manually using the retention procedure below. Automatic rotation is not configured.

## Log and audit retention

The LaunchAgent writes standard output and standard error to `~/Library/Logs/PIR/pir.out.log` and `pir.err.log`. `plugin.log` is written by the always-on plugin. launchd does not rotate these files automatically. Review their sizes monthly or when combined logs exceed 10 MiB.

To rotate logs manually, archive the current files, start a new log generation, and restart the service so launchd reopens its output files. Keep the recent history long enough to investigate an incident, compress old files after reviewing them, and delete archives beyond the chosen retention window. Do not delete audit rows to make space without taking a database backup and recording the retention decision.

The SQLite `audit_log` grows with successful tool calls and with authentication and restricted-access events. Track database size during drills. The 2026-12-19 review found 1,563 audit rows and a live database of about 888 KB, with about 540 KB of standard output logs and 23 KB of error logs. Those sizes were small, but no automatic rotation or pruning exists.

## Troubleshooting

If the service is not reachable, check `launchctl print`, the health endpoint, and the error log in `~/Library/Logs/PIR`. Do not start a second PIR process as a workaround.

If an MCP client cannot connect, verify that the token file exists and that the client is sending `Authorization: Bearer <token>`. For the stdio bridge, check the OpenCode MCP status and the bridge stderr.

If external evidence search fails, check the service error log and the provider response. Local evidence results still work when the provider is unavailable. The default Bing RSS provider is best effort and can be replaced by a different provider.

If the index is stale, run `uv run pir index`. If the database is corrupted, move it aside and rebuild from the vault.

If the service restarts repeatedly, read the error log and fix the root cause before increasing the restart limit.
