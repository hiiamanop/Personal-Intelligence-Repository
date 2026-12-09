# Maintenance Note. Work Log Capture

## Date

2026-12-09 to 2026-12-10.

## Purpose

Project records existed but did not record what happened during a session. Most records were created as templates and stayed that way. This change adds a work log capture path so the vault reflects real actions, decisions, and outcomes.

## What changed

- Added `append_work_log` to the project service.
- Added `pir log add` to the CLI.
- Added the `append_work_log` MCP tool.
- Added `POST /projects/{project_id}/log` to the HTTP API.
- Added a generated project register at `vault/09-Dashboards/project-register.md`.
- Added incomplete-record reporting to `pir project audit`.
- Added the work log convention to the project template, data model, operations guide, MCP guide, architecture guide, and AGENTS.md.
- Backfilled the PIR, Telaah, II5022, AI Style Audit, and Markisha project records.

## How it works

A work log entry lives inside the project record under `## Work log`. Each entry has a dated heading and records the goal, actions, decisions, evidence, and next step.

```markdown
### 2026-12-09 — Work log capture

- Goal. Make project records capture what happened in a session.
- Actions.
  - Added the work log service, CLI, MCP tool, and API.
- Decisions.
  - Keep the work log inside the project record.
- Evidence.
  - The test suite passed.
- Next. Use the log at the end of every project session.
```

`append_work_log` resolves the project by record id, title, folder slug, or path stem. It optionally replaces the status, inserts the entry at the top of the work log, bumps `updated`, `last_verified`, and `version`, and reindexes the record. It then regenerates the project register from the project records.

The project register is derived data. It lists each project with its status, latest work log date, updated date, and repository. It is not edited by hand.

The audit reports projects that still contain template placeholders, have no work log entry, or have a status that was never updated. It reports the problem but does not invent content.

## Backfill

- Personal Intelligence Repository received an entry for workflow hardening and a second entry for this work log feature.
- Telaah received an entry for reconciling its record with the repository README and commit `e68fc32`.
- II5022 received its actual paper status, architecture, constraints, decisions, lessons, next milestone, and a record reconciliation entry. The earlier record said no work had started, which was wrong.
- AI Style Audit received its actual CLI scope, architecture, boundaries, next milestone, and a record reconciliation entry.
- Markisha was added after the audit found a Git repository without a record. The record covers the contract-first monorepo, the delivered work through PR #5 and commit `d2868d5`, and a reconciliation entry.

## Verification

- The test suite passed with 55 tests.
- `scripts/validate_vault.py` reported 21 records checked with no errors.
- `pir project audit --root ~/Projects` reported four repositories, four recorded, no missing repositories, no incomplete records, and no errors.
- `pir project dashboard` reported five projects.
- `pir index` rebuilt 21 records with no errors.
- `pir doctor` reported the vault, FTS5, index, and restricted permissions as OK.
- The service restarted at version 0.9.0 with 21 records, the watcher running, and MCP ready.

## Decisions

- Keep the work log inside the project record instead of adding a new record type. The project record remains the single source of truth.
- Store structured summaries, not raw chat. The log captures durable outcomes without turning PIR into a transcript archive.
- Generate the project register from the vault. A manual list drifts, and the audit already has the data needed to build it.
- Report incomplete records instead of filling them with generic text. A placeholder that is visible is better than a fake summary.

## Boundaries

- Capture is explicit. The agent must call `append_work_log` or the owner must run `pir log add`. PIR does not summarize sessions by itself.
- The audit detects placeholders and missing work logs. It does not judge whether an entry is accurate.
- The project register shows the latest work log date per project, not the full history. The full history remains in the project record.
- The watcher can miss a filesystem event. `pir index` remains the reconciliation step.

## Next

Use the work log at the end of every project session. Create a project record before implementation starts, and run the audit when project coverage needs a check. No new phase is defined.
