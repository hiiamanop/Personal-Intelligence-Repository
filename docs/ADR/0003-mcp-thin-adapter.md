# ADR 0003. MCP as a Thin Adapter

## Context

PIR must be usable from OpenCode and other agents. MCP is the current standard interface. The core service also needs to serve other clients and tests.

## Options

1. Put retrieval and memory logic directly in MCP handlers.
2. Put logic in the core service and expose a thin MCP adapter.
3. Expose only a CLI and let agents call it through shell commands.

## Decision

The core service owns retrieval, memory, evidence, and permission logic. The MCP server is a thin adapter with narrow tools. The same capabilities are available through the internal API.

## Reasons

- Business logic is testable without MCP.
- Other clients can reuse the service.
- The adapter stays small and easy to audit.
- Provider and transport changes do not affect the core.
- The permission model is centralized.

## Consequences

- There is one more layer to maintain.
- Tool schemas must map cleanly to service inputs.
- Errors must be translated between the service and MCP.
- The service API becomes a stable contract.
