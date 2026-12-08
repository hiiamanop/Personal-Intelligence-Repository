# Phase 3 Report

## Phase

Phase 3, MCP adapter and OpenCode integration.

## Status

Complete on 2026-12-08. Implementation commit `2aad437`.

## Goal

Expose PIR to AI agents through MCP without weakening the core service boundary. The phase had to provide authenticated access, a read-only tool surface, audit logging, and a working OpenCode connection.

## Scope

Included the HTTP MCP endpoint, the stdio bridge, eight read-only tools, local bearer-token authentication, audit logging, OpenCode integration, and tests. Excluded memory writes, feedback submission, evidence tools, write scopes, and admin scopes.

## What was built

- An authenticated MCP endpoint at `http://127.0.0.1:8765/mcp/`.
- A stdio bridge at `.venv/bin/pir-mcp`.
- Eight read-only tools for knowledge search, record lookup, context packages, the profile, project context, communication preferences, cognitive preferences, and intellectual standards.
- A local bearer token generated at `~/Library/Application Support/PIR/api_token` with owner-only permissions.
- Bearer authentication for retrieval, records, reindex, and MCP routes.
- Audit events for every MCP tool call.
- OpenCode configuration for the `pir` local MCP server.
- Tests for authenticated API access, the read-only tool surface, MCP calls, restricted filtering, and audit logging.

## How it works

The core service owns the database, retriever, and MCP tools. The MCP endpoint is mounted in the FastAPI application and uses the official MCP Python SDK.

The stdio bridge is a thin client. It reads the local token, calls the HTTP API, and exposes the same tools over stdio. It does not access the vault or database directly.

OpenCode starts the bridge as a local MCP server. The bridge connects to the running core service. Agents that support remote MCP can connect directly to the HTTP endpoint with the bearer token.

The API records the tool name from the `X-PIR-Tool` header. The in-process MCP tool functions write directly to the audit table. The model never sees the token.

## How to use it

The service is already running.

```sh
curl http://127.0.0.1:8765/health
~/.local/bin/uv run pir doctor
/Applications/OpenCode.app/Contents/Resources/opencode-cli mcp list
```

OpenCode uses this local MCP server.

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

The HTTP endpoint accepts remote MCP clients with the header `Authorization: Bearer <token>`. The token is in `~/Library/Application Support/PIR/api_token`.

The available tools are

- `search_personal_knowledge`
- `get_knowledge_record`
- `get_relevant_context`
- `get_personal_profile`
- `get_project_context`
- `get_communication_preferences`
- `get_cognitive_preferences`
- `get_intellectual_standards`

## Verification

- The test suite passed with 14 tests.
- The vault validator reported 12 records with no errors.
- The service health endpoint reported status ok, 12 records, a running watcher, and MCP ready.
- `mcp list` showed `pir connected`.
- The HTTP MCP endpoint rejected an unauthenticated request with 401.
- An MCP client authenticated with the token listed all eight tools and returned the personal profile.
- OpenCode called `get_personal_profile` and `get_relevant_context` successfully through the bridge.
- The audit log recorded each MCP call with the tool name, arguments, result count, actor, and timestamp.

## Decisions and trade-offs

- OpenCode uses the stdio bridge rather than remote HTTP. This avoids putting the token in the OpenCode configuration and avoids restarting the OpenCode service environment. The HTTP endpoint remains available for other clients.
- The token is generated automatically on first service startup and stored in a 0600 file. This keeps setup simple and keeps the secret out of the repository, the vault, and the model context.
- Phase 3 is read-only. The token authenticates read access and the server does not register write tools. This keeps the first agent integration safe.
- The bridge is a separate process, but it is a thin client. It does not own data. The core service remains the single writer and the single retrieval authority.
- Audit logging is written for every MCP call. It records arguments and result counts but not secrets or full restricted record bodies.

## Next phase

Phase 4 adds memory intelligence. It will include candidate extraction, duplicate and conflict detection, owner validation, memory history, and write-scoped tools. It begins after approval.

## Reading guide

- `docs/MCP_INTEGRATION.md` for the tool surface, authentication, and transport.
- `docs/OPERATIONS.md` for the token path, service lifecycle, and troubleshooting.
- `docs/SECURITY.md` for the current security boundaries.
- `server/mcp_tools.py` for the shared tool definitions.
- `server/mcp_local.py` for the in-process backend.
- `server/mcp_bridge.py` for the stdio bridge.
- `server/auth.py` for the bearer-token middleware.
- `tests/test_api.py` and `tests/test_mcp_tools.py` for verified behavior.
