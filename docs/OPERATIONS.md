# Operations

## Service model

PIR runs as one local core service. The service owns the vault watcher, the SQLite index, retrieval, memory, evidence, and the MCP endpoint.

The service starts when Ahmad logs in and stays alive. Agents connect to the same service. Agents do not start their own PIR core.

## Why login instead of boot

A macOS LaunchDaemon starts at boot, before the user logs in. It runs outside the user session and often runs as root. That makes Keychain access, encrypted home directories, and file permissions harder to secure.

A LaunchAgent starts at login and runs as the user. That matches a personal system and keeps the security boundary simple.

PIR is not available while the user is logged out. This is intentional.

## LaunchAgent

The installation will create a plist under `~/Library/LaunchAgents/`.

The plist will set

- `RunAtLoad` to true.
- `KeepAlive` to true.
- `WorkingDirectory` to the PIR directory.
- `ProgramArguments` to the service command.
- `StandardOutPath` and `StandardErrorPath` to the log directory.
- `ThrottleInterval` to avoid rapid restart loops.

Load it with `launchctl bootstrap gui/$UID <plist>` and unload it with `launchctl bootout gui/$UID <plist>`.

The exact command and paths are finalized in Phase 2.

## Health

The service exposes a health endpoint on localhost. The health check verifies

- The process is alive.
- The database is reachable.
- The vault path is readable.
- The watcher is running.
- The MCP endpoint is responding.

A `pir doctor` command will run the same checks from the terminal.

## Logs

Logs live in a dedicated directory under `~/Library/Logs/` or the PIR data directory. The service logs startup, shutdown, index errors, watcher errors, MCP calls, and security failures.

Logs must not contain secrets or full restricted record bodies.

## Port and token

The service binds to `127.0.0.1` on a configurable port. The default port is chosen in Phase 2 after checking for conflicts.

The MCP endpoint requires a local bearer token. The token is stored in the OpenCode service environment or Keychain. It is never placed in the vault, the database, or the repository.

## Agent connections

OpenCode connects to the PIR MCP endpoint through `mcp.servers` using remote HTTP and the local token.

Claude Code and Codex connect through their remote MCP support when available. If an agent only supports stdio, it runs the `pir-mcp` bridge. The bridge connects to the core service and does not own data.

A new agent must not start a second PIR core.

## Start and stop

- `launchctl kickstart -k gui/$UID/<label>` restarts the service.
- `launchctl bootout gui/$UID/<plist>` stops it.
- `pir status` reports the service state.
- `pir doctor` reports configuration and index health.

## Backup

- The vault is tracked in Git.
- The SQLite database is backed up or rebuilt from the vault.
- Before a migration, create a backup and verify the restore path.
- Logs are rotated and kept for a defined period.

## Troubleshooting

If an agent cannot connect, check the service health, the port, the token, and the agent configuration. Do not start a second PIR process as a workaround. Fix the service or the connection.

If the index is stale, run the reconciliation command. If the database is corrupted, rebuild it from the vault.

If the service restarts repeatedly, read the logs and fix the root cause before increasing the restart limit.
