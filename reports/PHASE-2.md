# Phase 2 Report

## Phase

Phase 2, core backend.

## Status

Complete on 2026-12-08. Commit `ee6aa50`.

## Goal

Turn the vault into a usable local service. The service had to index the Markdown records into SQLite, expose retrieval and health endpoints, watch the vault for changes, and start automatically at login.

## Scope

Included the FastAPI service, SQLite schema and migrations, FTS5 index, vault parser, incremental watcher, basic retrieval, health and reindex endpoints, CLI, LaunchAgent, and tests. Excluded MCP, memory proposal workflows, evidence retrieval, embeddings, and multi-user authentication.

## What was built

- A `server/` package with configuration, models, database access, migrations, vault parsing, indexing, retrieval, watcher, API, and CLI.
- A SQLite database with records, tags, links, evidence, memory candidates, audit log, index metadata, and an FTS5 table.
- A FastAPI application with health, retrieval, record lookup, and reindex endpoints.
- A `pir` CLI with `serve`, `index`, `doctor`, and `retrieve` commands.
- A macOS LaunchAgent that starts the service at login and keeps it alive.
- Install and uninstall scripts for the LaunchAgent.
- Tests for validation, indexing, retrieval, the API, the watcher, and restricted-record filtering.

## How it works

The vault remains the source of truth. The indexer parses each Markdown file, validates the frontmatter, computes a content hash, and writes records, tags, links, and FTS rows into SQLite. The watcher listens for create, modify, delete, and rename events and updates the index through the same code path.

The API runs on `127.0.0.1:8765`. The LaunchAgent runs `.venv/bin/python -m server.cli serve` from the repository and restarts it if it exits. The service owns exactly one database and one watcher.

Retrieval uses metadata filters and FTS5. It excludes secret records always and excludes restricted records by default. A caller must explicitly request restricted records. The retrieval response includes the record content, provenance fields, sensitivity, confidence, tags, related records, and path.

## How to use it

The service is already running.

```sh
curl http://127.0.0.1:8765/health
~/.local/bin/uv run pir doctor
~/.local/bin/uv run pir retrieve "principal engineer" --limit 3
~/.local/bin/uv run pir index
```

The API endpoints are

- `GET /health`
- `POST /retrieve`
- `GET /records/{record_id}`
- `POST /reindex`

The LaunchAgent can be reinstalled or removed with the scripts in `scripts/`.

## Verification

- The test suite passed with 13 tests.
- The vault validator reported 12 records with no errors.
- The health endpoint reported status ok, 12 records, and a running watcher.
- The LaunchAgent was loaded and showed state running.
- A live watcher test created a temporary record, saw the count rise to 13, retrieved it, deleted it, and saw the count return to 12.
- `pir doctor` passed the vault, database, FTS5, record count, index timestamp, and restricted-permission checks.

## Decisions and trade-offs

- The service is local-first and binds only to localhost. This keeps the attack surface small and avoids public exposure.
- SQLite with FTS5 is the first retrieval engine. It is deterministic, simple to debug, and sufficient for the current vault. Embeddings are deferred until a measured failure profile exists.
- The watcher uses the same indexing path as a full rebuild. This reduces drift between live updates and a manual rebuild.
- The LaunchAgent starts at login, not at boot. This matches the user session and avoids running personal data services outside the logged-in user context.
- Phase 2 does not yet expose MCP or a bearer token. The API is localhost-only. Phase 3 adds the MCP adapter, scoped access, and authentication.
- The current environment uses Python 3.15.2 through uv. The minimum supported version remains 3.12. `uv.lock` is the version source of truth.

## Next phase

Phase 3 adds the MCP adapter, tool permissions, and OpenCode integration. It begins after approval.

## Reading guide

- `docs/ARCHITECTURE.md` for the component model and boundaries.
- `docs/OPERATIONS.md` for the LaunchAgent, health, logs, and restart procedure.
- `docs/RETRIEVAL_DESIGN.md` for the retrieval direction.
- `server/api.py` for the HTTP surface.
- `server/indexer.py` for the indexing behavior.
- `server/watcher.py` for the filesystem events.
- `tests/` for the verified behavior.
