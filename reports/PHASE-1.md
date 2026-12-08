# Phase 1 Report

## Phase

Phase 1, knowledge foundation.

## Status

Complete on 2026-12-08. Commit `45991b5`.

## Goal

Create the real knowledge foundation for PIR. The phase had to turn the architecture into a usable vault with real records, a consistent schema, templates, validation, and version history.

## Scope

Included the vault structure, initial records, templates, YAML validation, the restricted area, Obsidian compatibility, and Git history. Excluded the server, database, retrieval runtime, and MCP.

## What was built

- A vault with twelve records across identity, cognition, communication, preferences, feedback, intellectual standards, the PIR project, the dashboard, and evidence.
- Five record templates for knowledge, projects, preferences, feedback, and evidence.
- A YAML validator at `scripts/validate_vault.py`.
- A test suite for valid records, missing fields, duplicate ids, secret rejection, and restricted-record placement.
- A restricted directory with owner-only permissions.
- An Obsidian application marker at `.obsidian/app.json`.
- A dashboard at `vault/09-Dashboards/personal-overview.md`.

## How it works

The vault is the source of truth. Every record is a Markdown file with YAML frontmatter. The validator reads the frontmatter, checks the schema and domain path, rejects secret records, and verifies that restricted records live under `07-Memory/restricted/`. The records are linked through ids in `related` and through Obsidian wikilinks in the dashboard.

## How to use it

Open `vault/` in Obsidian. Start with `vault/09-Dashboards/personal-overview.md`. Validate the vault with

```sh
~/.local/bin/uv run python scripts/validate_vault.py
~/.local/bin/uv run pytest -q
```

## Verification

At the end of Phase 1, the validator reported twelve records with no errors and five tests passed. The restricted directory had mode 0700. The vault contained real content, not placeholder records. The phase was committed with a clean working tree.

## Decisions and trade-offs

- Markdown plus YAML frontmatter is the source of truth. This keeps the knowledge readable, portable, and editable in Obsidian.
- The domain taxonomy is used as a path convention. Folders are created when they have real content, not to fill an empty structure.
- Restricted records use a separate directory with strict permissions. The policy is explicit, but Phase 1 does not yet enforce retrieval boundaries because the runtime does not exist.
- The initial records are based on confirmed information from Ahmad and public GitHub evidence. Inferences are labeled.

## Next phase

Phase 2 built the core backend, SQLite index, FTS5 retrieval, vault watcher, health endpoint, and LaunchAgent.

## Reading guide

- `docs/DATA_MODEL.md` for the record schema.
- `vault/README.md` for the vault layout.
- `vault/09-Dashboards/personal-overview.md` for navigation.
- `scripts/validate_vault.py` for validation behavior.
