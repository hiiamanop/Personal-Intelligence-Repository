# Phase 4 Report

## Phase

Phase 4, memory intelligence and owner validation.

## Status

Complete on 2026-12-08. Implementation commit `bd21ab5`.

## Goal

Turn memory into a controlled lifecycle instead of an automatic write. Agents had to be able to propose context, while the owner kept the authority to confirm, reject, and consolidate knowledge.

## Scope

Included candidate extraction through MCP and the API, duplicate detection, conflict detection, confidence capping for agent proposals, local owner approval and rejection, memory history, restricted record handling, and tests. Excluded automatic consolidation, semantic duplicate detection, and remote administration.

## What was built

- A `MemoryService` at `server/memory.py` that owns proposal, duplicate, conflict, approval, rejection, and history behavior.
- A `memory_candidates` migration with related and tag metadata.
- API endpoints for proposing candidates, listing candidates, reading one candidate, submitting feedback, and reading memory history.
- MCP tools for `propose_memory`, `submit_feedback`, `review_pending_memories`, and `get_memory_history`.
- A `pir memory` CLI with `list`, `show`, `approve`, `reject`, and `history` commands.
- Confidence capping so an agent proposal submitted as confirmed becomes observed.
- Conflict blocking so a candidate cannot overwrite a confirmed record.
- Restricted record approval under `07-Memory/restricted/` with owner-only permissions.
- Tests for the full lifecycle and the MCP write surface.

## How it works

An agent calls `propose_memory` or `submit_feedback`. The service validates the domain, record type, and sensitivity. It checks pending candidates and indexed records for exact matches and high token overlap. It stores the result as a pending candidate or a duplicate record. It writes audit events for the proposal and any duplicate or conflict.

Agents cannot approve. The owner uses the local CLI. Approval writes a Markdown record with YAML frontmatter, indexes it, marks the candidate consolidated, and writes an audit event. Rejection marks the candidate rejected and writes no knowledge.

If a candidate conflicts with a confirmed record, approval is blocked until the owner resolves the conflict manually. The confirmed record is never overwritten.

Restricted candidates are written under the restricted area with permissions 0600. Retrieval excludes them by default.

## How to use it

Agents can propose through MCP.

```text
propose_memory
submit_feedback
review_pending_memories
get_memory_history
```

The owner reviews through the CLI.

```sh
uv run pir memory list --status pending
uv run pir memory show <candidate-id>
uv run pir memory approve <candidate-id> --confidence confirmed --note "..."
uv run pir memory reject <candidate-id> --note "..."
uv run pir memory history --limit 20
```

The HTTP API exposes the same proposal and review surface, except approval and rejection. Those remain local owner operations.

## Verification

- The test suite passed with 27 tests.
- The vault validator reported 12 records with no errors.
- The service health endpoint reported status ok, 12 records, a running watcher, MCP ready, and version 0.4.0.
- A live API proposal created a pending candidate. The owner rejected it through the CLI. The record count stayed at 12.
- The HTTP MCP endpoint listed twelve tools and successfully called `propose_memory`, `review_pending_memories`, and `get_memory_history`.
- OpenCode received the new MCP write tools and successfully proposed a candidate through `tools.pir.propose_memory`. The owner rejected it through the CLI.
- The pending queue returned to zero after cleanup.
- Audit history recorded proposal and rejection events for every live check.

## Decisions and trade-offs

- Approval is local CLI only. This prevents an agent from approving its own proposal, even when the agent has write access.
- The default token grants read and write scopes so agents can propose. Admin and approval scopes are not exposed through MCP.
- Agent proposals cannot self-confirm. A confirmed proposal is capped at observed until the owner validates it.
- Duplicate detection uses exact normalized title and content matches plus token overlap. It is deterministic and easy to debug. Semantic duplicate detection is deferred until an evaluation set exists.
- Conflicts block approval instead of attempting automatic supersession. This protects confirmed records and keeps the resolution explicit.
- Restricted approvals use the restricted directory and owner-only permissions. They are excluded from default retrieval.
- The CLI writes and indexes records directly. The watcher also sees the change, and both paths are idempotent.

## Next phase

Phase 5 adds evidence retrieval and research. It will include source evaluation, evidence records, citations, research retrieval, and shared research tools. It begins after approval.

## Reading guide

- `docs/MEMORY_LIFECYCLE.md` for the lifecycle and CLI.
- `docs/MCP_INTEGRATION.md` for the MCP tools and scopes.
- `docs/OPERATIONS.md` for the owner review commands.
- `docs/SECURITY.md` for the approval boundary.
- `server/memory.py` for the implementation.
- `server/api.py` for the HTTP surface.
- `server/cli.py` for the owner commands.
- `tests/test_memory.py` and `tests/test_mcp_memory.py` for verified behavior.
