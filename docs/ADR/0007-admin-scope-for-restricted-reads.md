# ADR 0007. Admin Scope for Restricted Reads

## Context

PIR uses one local bearer token. Phase 3 to 6 defined read, write, and admin scopes, with approval and restricted record access intended as owner-only operations. The default token grants read and write and is shared with local agents through the MCP bridge.

The Sprint 4 security audit found that a read/write token could pass `include_restricted` to retrieval and record lookup. The same token could list restricted pending candidates and restricted memory history. A prompt-injected or over-broad agent therefore could read restricted data without a separate owner grant. The default token file is a plain string and cannot express a narrower role.

## Options

1. Keep the current behavior and rely on the agent to pass `include_restricted` only when relevant.
2. Require admin scope for every restricted read and restricted memory candidate or history path, while leaving local CLI owner access unchanged.
3. Remove restricted access from the HTTP API and MCP entirely and allow only the CLI.
4. Add a second service or separate user account for restricted access.

## Decision

Adopt option 2 and record the decision in code, tests, and docs.

- A token with only read and write cannot request restricted records.
- Restricted pending candidates and restricted memory history are omitted without admin scope.
- The token file accepts JSON with `token` and `scopes`, allowing an owner-controlled token that explicitly includes `admin`. Plain token files keep the default read and write scopes.
- The local owner CLI still reads the vault and database directly.
- Agent approval and consolidation remain unavailable through API and MCP, even for admin-scoped reads.

## Reasons

- It matches the existing security boundary that restricted record access is owner-only.
- It keeps one local service and one token mechanism rather than adding an account system.
- It limits damage from prompt injection and accidental broad context sharing.
- Read and write agents keep their normal work without knowing restricted data exists.
- The owner can still choose to issue an explicit admin-scoped local token when needed.

## Consequences

- An agent or client that needs restricted reads must use a token whose scopes explicitly include `admin`.
- Existing read/write token files grant no restricted access until the owner chooses to change them.
- API returns 403 and MCP returns a tool error when restricted opt-in lacks admin scope.
- HTTP restricted denials write `restricted_access_denied` events. Direct MCP pre-dispatch denials return an error but are not persisted, which remains a documented gap.
- Admin tokens are high-value local credentials. The token file stays mode 0600 and must not be placed in prompts, logs, or repository files.
- Token rotation and scope inspection have no dedicated CLI yet. The owner manages the token file locally.
- There is no separate admin role for remote administration. Admin currently gates restricted local reads only.

## Related

- `docs/SECURITY.md`
- `docs/MCP_INTEGRATION.md`
- `docs/MEMORY_LIFECYCLE.md`
- `server/auth.py`
- `server/api.py`
- `server/mcp_tools.py`
- `tests/test_security.py`
