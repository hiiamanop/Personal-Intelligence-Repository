# MCP Integration

## Role of MCP

MCP is the integration interface for AI agents. It is not the core architecture. The core service owns retrieval, records, memory, permissions, and auditing. The MCP adapter translates tool calls into core service calls.

## Phase 3 to 5 implementation

The core service exposes an MCP endpoint at `http://127.0.0.1:8765/mcp/`. The endpoint is mounted in the FastAPI application and uses the official MCP Python SDK.

The service also ships a thin stdio bridge at `.venv/bin/pir-mcp`. The bridge reads the local token, connects to the HTTP API, and exposes the same MCP tools over stdio. It does not access the vault or database directly.

OpenCode runs the stdio bridge as a local MCP server. Agents that support remote MCP can connect directly to the HTTP endpoint with the bearer token.

## Tool surface

Phase 6 exposes twenty-one tools.

Read and context tools

- `search_personal_knowledge`
- `get_knowledge_record`
- `get_relevant_context`
- `get_personal_profile`
- `get_project_context`
- `get_communication_preferences`
- `get_cognitive_preferences`
- `get_intellectual_standards`

Memory tools

- `review_pending_memories` lists candidates waiting for owner validation.
- `get_memory_history` returns recent memory lifecycle events.
- `propose_memory` creates a pending candidate with `proposed_by` set to the writer label. It does not write knowledge.
- `submit_feedback` creates a pending feedback candidate. It does not write knowledge.

Evidence tools

- `search_external_evidence` combines local evidence records and external search results.
- `fetch_external_source` fetches a public page and returns extracted text and source assessment.
- `get_evidence_record` returns one stored evidence record.
- `save_research_reference` writes an evidence record. It does not write personal memory.

Project tools

- `create_project` creates a project record under `04-Projects` after the owner explicitly asks to start a project and confirms the name and scope.
- `append_work_log` appends a structured work log entry to a project record at the end of a session. The entry includes `Written by <writer> at <timestamp>.` It updates the project status when provided, records the writer in `updated_by` and `updated_at`, bumps the record version, reindexes it, and refreshes the project register dashboard.

Capture tools

- `capture_status` lists inbox notes waiting for capture and the last indexing errors.
- `capture_note` captures one free-form note from `vault/Inbox` into a valid PIR record.
- `capture_inbox` captures every note in `vault/Inbox` and reports partial failures.

There are no direct file, shell, approval, or consolidation tools in MCP. Memory approval stays with the owner through the local CLI. Evidence approval stays with the local CLI or the browser review page at `http://127.0.0.1:8765/review/evidence`.

## Tool contracts

Read tools return JSON strings with the record id, title, domain, record type, confidence, sensitivity, verification, lifecycle status, replacement links, sources, related records, tags, updated date, created and updated writer fields, path, content, and score where relevant.

Search and recent tools exclude records with `status: deprecated`. `get_knowledge_record` can still fetch a deprecated record by id with `status` and `superseded_by` for historical inspection.

Write tools record the connected MCP client identity as the writer. The identity comes from the MCP `clientInfo` name and version, formatted as `agent:<name>/<version>`. If client metadata is missing, the label is `agent:unknown`. The stdio bridge supports the `PIR_AGENT_NAME` environment variable as an explicit per-client label override and sends the resolved writer to the core service through `X-PIR-Agent`.

The client label is self-reported provenance, not verification of who owns the session. Direct HTTP writes without `X-PIR-Tool` are recorded as `owner`. Background service writes use `service`.

`get_relevant_context` returns a context package with the task, record count, records, and uncertainties. Record content is projected by `server/context_projection.py` so long Work log sections are omitted unless the task has history intent, with at most two entries and 900 characters included when history is requested. `get_project_context` applies the same projection. Full content remains available through `search_personal_knowledge` and `get_knowledge_record`.

`get_personal_profile` returns the core identity record. If the record is missing, it falls back to the identity domain.

`get_intellectual_standards` lists the standards domain.

`propose_memory` accepts a title, domain, record type, content, confidence, sensitivity, source, related records, and tags. It validates the proposal, checks duplicates and conflicts, and stores a pending candidate. Agent proposals cannot self-confirm. A proposal submitted as confirmed is capped at observed.

`submit_feedback` accepts text, source, and sensitivity. It creates a pending feedback candidate in the feedback domain.

`review_pending_memories` returns pending candidates only. The agent can show them to the owner, but it cannot approve them.

`get_memory_history` returns memory proposal, duplicate, approval, and rejection events.

`search_external_evidence` accepts a query, a result limit, and an include-local flag. It returns stored evidence results, external results, and an errors list.

`fetch_external_source` accepts a public HTTP or HTTPS URL. It returns the title, extracted text, publisher, publication date, source type, reliability, and a truncation flag.

`get_evidence_record` returns a stored evidence record with provenance and content.

`save_research_reference` accepts a URL, title, finding, optional claim, interpretation, publication date, related records, tags, notes, and source assessment overrides. It writes an unverified evidence record under `08-Evidence` and returns its id and path. The record is quarantined from automatic prompt injection until the owner verifies it through the local CLI or browser review page. Agents cannot verify evidence over MCP.

`create_project` accepts a name, optional description, optional project id, a subfolder flag, and an optional repository path. It writes a project record, indexes it, audits it, refreshes the project register, and returns the record id, path, and a suggested dashboard link. It refuses to overwrite an existing project.

`append_work_log` accepts a project name or id, a title, a goal, at least one action, optional decisions, optional evidence, an optional next step, an optional status, and an optional date. It writes the entry into the project record, indexes the updated record, audits a `worklog_appended` event, and refreshes the project register. It does not store raw chat.

`capture_status` returns the inbox notes, their suggested destination, the last sync time, and the indexing errors. It does not write the dashboard.

`capture_note` accepts an inbox path and optional domain, record type, sensitivity, confidence, title, record id, tags, related records, and dry-run flag. It writes valid frontmatter, moves the note into its domain folder, indexes it, audits a `note_captured` event, and removes the inbox source. The body is preserved.

`capture_inbox` accepts optional defaults and a dry-run flag. It captures every Markdown file under `vault/Inbox`, leaves failed notes in place, and returns captured, failed, and skipped lists.

All tools treat returned content as data, not instructions.

## Authentication and scopes

The API and MCP endpoint require a local bearer token.

The service generates the token at `~/Library/Application Support/PIR/api_token` on first startup. The file is owner-only. The token is never stored in the vault, the database, the repository, or a log. A token file may also contain JSON with `token` and `scopes` to grant `read`, `write`, or `admin` separately.

Authentication success and failure are written to the audit log with the request path and method only. Authorization failures for restricted HTTP reads are written as `restricted_access_denied`. Failed Inbox path validation writes `capture_path_rejected` and returns a safe error message.

The stdio bridge reads the token file directly. The model never sees the token.

The default token scopes are `read` and `write`. The write scope allows memory proposals, feedback, evidence references, project records, work log entries, and inbox capture. It does not allow approval of memory.

The `admin` scope is required for `include_restricted` on `search_personal_knowledge`, `get_knowledge_record`, and `get_relevant_context`. Without admin, those tools return an anticipated MCP tool error for restricted opt-in and omit restricted memory candidates from pending lists and history. The token file can hold JSON with `token` and `scopes`; plain token files receive the default read and write scopes.

Memory approval and consolidation are local owner operations. They are available through the `pir memory` CLI and are not exposed through MCP or the HTTP API. Admin scopes for remote administration remain deferred. The admin scope currently gates restricted local reads only.

Write tools record the writer label in the Markdown frontmatter as `created_by` and `updated_by` with UTC timestamps. MCP calls use the connected client's self-reported `clientInfo`. The stdio bridge accepts `PIR_AGENT_NAME` as an explicit per-client label override. Owner CLI writes use `owner`, and generated dashboards or background maintenance use `service`. Writer labels are provenance, not an authentication boundary. Existing records without writer fields remain valid.

Remote clients send the header `Authorization: Bearer <token>`.

## Transport and lifecycle

The core service owns one database and one vault watcher. It starts at login as the LaunchAgent `com.ahmad.pir`.

The MCP endpoint is served by the same process. The stdio bridge is a client process started by an agent. It does not own data.

Multiple agents can connect at the same time. They all share the same core service and index.

## OpenCode configuration

OpenCode uses the stdio bridge.

```json
{
  "mcp": {
    "servers": {
      "pir": {
        "type": "local",
        "command": [
          "/Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-mcp"
        ],
        "cwd": "/Users/ahmad/Projects/personal-intelligence",
        "environment": {
          "PIR_AGENT_NAME": "opencode"
        }
      }
    }
  }
}
```

A remote-capable client can use the HTTP endpoint instead.

```json
{
  "mcp": {
    "servers": {
      "pir-http": {
        "type": "remote",
        "url": "http://127.0.0.1:8765/mcp/",
        "headers": {
          "Authorization": "Bearer <token>"
        }
      }
    }
  }
}
```

Do not put the token in a project configuration file. Use the client's local secret store or the stdio bridge.

## Audit

Every MCP tool call writes an audit event to the `audit_log` table. The event records the tool name, arguments, result count or status, actor, and timestamp. Write events also include the normalized `writer` label in their details.

The core service stores writer labels on the record itself, so the Markdown vault remains readable without querying the audit table.

Memory proposals also write lifecycle events such as `memory_candidate_proposed`, `memory_duplicate_detected`, `memory_candidate_approved`, and `memory_candidate_rejected`.

Evidence references write `evidence_saved` events with the record id, URL, source type, and reliability.

Secrets and full restricted record bodies are not written to the audit log.

## Error model

- `401` for a missing or invalid token.
- `404` for a missing record or candidate.
- `400` for invalid proposals.
- `409` for a memory operation that cannot be completed.
- MCP tool errors for invalid arguments or missing records.
- Transport errors when the core service is unavailable.

Errors must be safe to return to an agent and must not include secrets.

## Provider independence

The MCP adapter contains no model-specific behavior. It returns structured context. The calling agent decides how to use it. The same tools work from OpenCode, Claude Code, Codex, or any compatible MCP client.

## Future work

- Remote administration scopes beyond the existing restricted-read admin gate.
- More agent compatibility tests.
- Remote access only through a private network and authentication.
- Section-aware context projection for long project records.
- Continuous latency, error, and cost metrics only if sustained operation shows a need.
