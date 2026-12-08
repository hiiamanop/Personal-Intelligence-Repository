# ADR 0005. Service Lifecycle and MCP Availability

## Context

PIR will be used by multiple agents, including OpenCode, Claude Code, and Codex. The agents may start and stop independently. PIR owns a SQLite index and a vault watcher. Multiple PIR processes would compete for the same database, the same files, and the same watcher. That would create data corruption and inconsistent state.

The owner uses a single Mac. The PIR data lives in the user's home directory. The service needs access to the user's Keychain and file permissions.

## Options

1. Harness-managed stdio. Each agent starts its own PIR MCP process.
2. A single local service started at login as a macOS LaunchAgent.
3. A system daemon started at boot as a LaunchDaemon.

## Decision

Use one local PIR core service started at login by a macOS LaunchAgent. The service owns the SQLite index, the vault watcher, the retrieval engine, and the MCP endpoint. Agents connect to the same service.

Provide a thin stdio MCP bridge for agents that do not support remote MCP. The bridge forwards to the core service. It does not own data.

Do not start PIR at boot before login. Start it when the user logs in.

## Reasons

- One writer avoids database and file conflicts.
- One vault watcher avoids duplicate events and index drift.
- The service survives agent restarts.
- The service runs with the user's permissions and can access Keychain.
- Login is the correct security boundary for a single-user laptop.
- A boot daemon would run outside the user session and complicate Keychain, encrypted home directories, and file permissions.
- A stdio bridge keeps compatibility with agents that only support local MCP servers.

## Consequences

- The service must be installed and monitored.
- The service must have a stable local port and a health endpoint.
- The service must authenticate local clients.
- If the service is down, agents receive a clear error. The stdio bridge may attempt one safe start.
- PIR is unavailable when the user is logged out. That is acceptable for a personal system.
- Remote access remains a separate decision with authentication and a private network.

## Implementation notes

The LaunchAgent will use `RunAtLoad` and `KeepAlive`. It will run as the logged-in user, not root. It will write logs to a known directory. It will expose a health endpoint. It will bind to `127.0.0.1` only.

The service will expose an MCP endpoint over localhost HTTP. OpenCode and other remote-MCP-capable agents can connect directly. Agents that only support stdio can run the `pir-mcp` bridge.

The first version does not use socket activation or a message queue. Those add complexity without a measured need.

## Security

- Bind to localhost only.
- Require a local bearer token or an equivalent local authentication mechanism.
- Never expose the service to a public interface.
- Do not store the token in the vault or the database.
- Treat every connected agent as a separate client with its own scope.
