# MCP Integration

## Role of MCP

MCP is an integration interface for AI agents. It is not the core architecture. The core service owns retrieval, memory, evidence, and permission logic. The MCP adapter translates tool calls into core service calls.

## Tool surface

The initial tool surface is deliberately narrow.

### Knowledge retrieval

- `search_personal_knowledge`
- `get_knowledge_record`
- `get_relevant_context`
- `get_personal_profile`

### Context retrieval

- `get_project_context`
- `get_communication_preferences`
- `get_cognitive_preferences`
- `get_intellectual_standards`

### Memory management

- `propose_memory`
- `submit_feedback`
- `review_pending_memories`
- `get_memory_history`

### Evidence and research

- `search_external_evidence`
- `get_evidence_record`
- `save_research_reference`

The names may change during implementation, but the semantics should remain narrow and explicit.

## Tool contracts

Every tool needs a typed input schema, a typed output schema, a permission scope, and a clear error model.

- Read tools return records with id, title, content, confidence, sensitivity, source, and updated date.
- `get_relevant_context` returns a context package, not raw database rows.
- `propose_memory` creates a pending candidate. It does not write to the vault.
- `review_pending_memories` is owner-only.
- Evidence tools return citations and uncertainty. They do not return unsourced summaries.

## Permissions

Use scopes rather than unrestricted access.

- `read` allows retrieval and profile access.
- `write` allows memory proposals and feedback.
- `admin` allows review, consolidation, and configuration.

The owner scope is required for approving memory, changing permissions, and reading restricted records.

## Authentication

The local MCP server uses a local token or the operating system's user context. Remote access requires authentication and a private network. Do not expose an unauthenticated MCP server to the public internet.

## Transport and lifecycle

The core service owns the MCP endpoint. It starts at login as a macOS LaunchAgent and stays alive. Agents connect to the same endpoint. They do not start their own PIR core.

OpenCode and other remote-MCP-capable agents connect over localhost HTTP with a local bearer token. Agents that only support stdio run the `pir-mcp` bridge. The bridge forwards to the core service and does not own data.

One service, many clients. This avoids duplicate database writers, duplicate vault watchers, and inconsistent indexes. See ADR 0005 and `docs/OPERATIONS.md`.

## OpenCode integration

The PIR MCP server is added to OpenCode under `mcp.servers` in `opencode.json`.

The initial OpenCode setup should include a small skill that explains when to call PIR tools and how to use the context package. The skill must not duplicate the core logic.

OpenCode's global instructions and the PIR project instructions work together. The global contract governs the working relationship. The PIR instructions govern the project.

## Audit

Every MCP call is logged with the tool name, requesting agent, session id, timestamp, and outcome. Memory writes and permission changes are logged with more detail.

## Error model

- `invalid_input` for schema failures.
- `not_found` for missing records.
- `forbidden` for scope violations.
- `conflict` for version or sensitivity conflicts.
- `unavailable` for a dependency failure.
- `internal_error` for unexpected failures.

Errors must be safe to return to an agent. They must not include secrets or raw file system paths outside the vault.

## Provider independence

The MCP adapter must not contain model-specific behavior. It returns structured context. The calling agent decides how to use it. This keeps the service usable from different models and applications.

## Future work

- Remote MCP over a private network.
- Resource exposure for large records.
- Prompt templates for common workflows.
- Multi-agent scopes.
- Rate limiting and quotas.

These are not part of the first version unless a measured need appears.
