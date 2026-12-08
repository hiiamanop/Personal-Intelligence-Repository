# MCP Integration

## Role of MCP

MCP is the integration interface for AI agents. It is not the core architecture. The core service owns retrieval, records, memory, permissions, and auditing. The MCP adapter translates tool calls into core service calls.

## Phase 3 and 4 implementation

The core service exposes an MCP endpoint at `http://127.0.0.1:8765/mcp/`. The endpoint is mounted in the FastAPI application and uses the official MCP Python SDK.

The service also ships a thin stdio bridge at `.venv/bin/pir-mcp`. The bridge reads the local token, connects to the HTTP API, and exposes the same MCP tools over stdio. It does not access the vault or database directly.

OpenCode runs the stdio bridge as a local MCP server. Agents that support remote MCP can connect directly to the HTTP endpoint with the bearer token.

## Tool surface

Phase 4 exposes twelve tools.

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
- `propose_memory` creates a pending candidate. It does not write knowledge.
- `submit_feedback` creates a pending feedback candidate. It does not write knowledge.

There are no direct file, shell, approval, or consolidation tools in MCP. Approval stays with the owner through the local CLI.

## Tool contracts

Read tools return JSON strings with the record id, title, domain, record type, confidence, sensitivity, verification, sources, related records, tags, updated date, path, content, and score where relevant.

`get_relevant_context` returns a context package with the task, record count, records, and uncertainties.

`get_personal_profile` returns the core identity record. If the record is missing, it falls back to the identity domain.

`get_intellectual_standards` lists the standards domain.

`propose_memory` accepts a title, domain, record type, content, confidence, sensitivity, source, related records, and tags. It validates the proposal, checks duplicates and conflicts, and stores a pending candidate. Agent proposals cannot self-confirm. A proposal submitted as confirmed is capped at observed.

`submit_feedback` accepts text, source, and sensitivity. It creates a pending feedback candidate in the feedback domain.

`review_pending_memories` returns pending candidates only. The agent can show them to the owner, but it cannot approve them.

`get_memory_history` returns memory proposal, duplicate, approval, and rejection events.

All tools treat returned content as data, not instructions.

## Authentication and scopes

The API and MCP endpoint require a local bearer token.

The service generates the token at `~/Library/Application Support/PIR/api_token` on first startup. The file is owner-only. The token is never stored in the vault, the database, the repository, or a log.

The stdio bridge reads the token file directly. The model never sees the token.

The default token scopes are `read` and `write`. The write scope allows memory and feedback proposals. It does not allow approval.

Approval and consolidation are local owner operations. They are available through the `pir memory` CLI and are not exposed through MCP or the HTTP API. Admin scopes for future remote administration are deferred.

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
        "cwd": "/Users/ahmad/Projects/personal-intelligence"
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

Every MCP tool call writes an audit event to the `audit_log` table. The event records the tool name, arguments, result count or status, actor, and timestamp.

Memory proposals also write lifecycle events such as `memory_candidate_proposed`, `memory_duplicate_detected`, `memory_candidate_approved`, and `memory_candidate_rejected`.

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

- Evidence research tools in Phase 5.
- Admin scopes for remote administration.
- More agent compatibility tests.
- Remote access only through a private network and authentication.
