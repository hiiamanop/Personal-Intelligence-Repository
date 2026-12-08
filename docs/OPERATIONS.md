# Operations

## Service model

PIR runs as one local core service. The service owns the vault watcher, the SQLite index, retrieval, and the API. Phase 3 adds the MCP endpoint.

The service starts when Ahmad logs in and stays alive. Agents connect to the same service. Agents do not start their own PIR core.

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
- Database is `~/Library/Application Support/PIR/pir.sqlite3`.
- Logs are in `~/Library/Logs/PIR`.
- Install with `./scripts/install_launch_agent.sh`.
- Uninstall with `./scripts/uninstall_launch_agent.sh`.

The plist sets `RunAtLoad` and `KeepAlive` to true, a `ThrottleInterval` of ten seconds, and explicit environment variables for the vault, database, host, port, watcher, and log level.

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

## Port and authentication

The service binds to `127.0.0.1:8765`. It is not reachable from another machine.

Phase 2 does not expose an MCP endpoint and does not use a bearer token. The API is localhost-only. Phase 3 adds the MCP endpoint and a local bearer token stored in the OpenCode service environment or Keychain.

## Agent connections

Phase 3 will connect OpenCode to the PIR MCP endpoint through `mcp.servers` using remote HTTP and the local token.

Claude Code and Codex will connect through their remote MCP support when available. If an agent only supports stdio, it will run the `pir-mcp` bridge. The bridge connects to the core service and does not own data.

A new agent must not start a second PIR core.

## Start and stop

- `launchctl kickstart -k gui/$UID/com.ahmad.pir` restarts the service.
- `launchctl print gui/$UID/com.ahmad.pir` shows its state.
- `./scripts/uninstall_launch_agent.sh` stops and removes it.
- `uv run pir doctor` checks configuration and index health.
- `uv run pir index` rebuilds the index.
- `curl http://127.0.0.1:8765/health` checks the HTTP endpoint.

## Development workflow

Run the tests before restarting the service.

```sh
uv run pytest -q
uv run python scripts/validate_vault.py
```

After changing service code, restart the LaunchAgent so the new code is loaded.

```sh
launchctl kickstart -k gui/$UID/com.ahmad.pir
```

Do not start a second PIR process while the LaunchAgent is running.

## Backup

- The vault is tracked in Git.
- The SQLite database is backed up or rebuilt from the vault.
- Before a migration, create a backup and verify the restore path.
- Logs are rotated and kept for a defined period.

## Troubleshooting

If the service is not reachable, check `launchctl print`, the health endpoint, and the error log in `~/Library/Logs/PIR`. Do not start a second PIR process as a workaround.

If the index is stale, run `uv run pir index`. If the database is corrupted, move it aside and rebuild from the vault.

If the service restarts repeatedly, read the error log and fix the root cause before increasing the restart limit.
