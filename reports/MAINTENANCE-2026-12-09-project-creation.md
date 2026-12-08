# Maintenance Note. Project Creation Command

## Date

2026-12-09.

## Purpose

Ahmad wants a consistent way to create an initial PIR record for every new project. The record must stay inside the existing vault, not create a new Obsidian vault.

## What changed

- Added `server/projects.py` with the project creation service.
- Added `pir project new` to the CLI.
- Added flat and subfolder layouts.
- Added tests for flat creation, subfolder creation, and duplicate rejection.
- Updated the README and operations guide.

## How it works

The command accepts a project name, an optional description, an optional project id, and a `--subfolder` flag.

The flat form writes `04-Projects/<project-id>.md`. The subfolder form writes `04-Projects/<slug>/project.md`, which leaves room for additional notes in the same project folder.

The service writes YAML frontmatter with domain `04-Projects`, record type `project`, owner verification, private sensitivity, and a project body. It writes atomically, indexes the record immediately, records a `project_created` audit event, and refuses to overwrite an existing project.

The command returns the record id, vault path, subfolder flag, and a suggested Obsidian dashboard link.

## Verification

- The test suite passed with 45 tests.
- A live CLI check created `04-Projects/demo-project/project.md` in a temporary vault.
- The same check retrieved `project-demo-project` through the retrieval command.
- The temporary vault was removed after the check.

## Boundaries

The command creates the PIR project record only. The code repository stays separate.

It does not create a new Obsidian vault. It writes into the one PIR vault so retrieval, the always-on plugin, memory, and evidence stay unified.

It does not automatically edit the active-projects dashboard. The command returns a suggested wikilink that can be added to the dashboard.

## Project creation from a session

The CLI is not the only path. A `create_project` MCP tool and a `POST /projects` API endpoint now call the same project service.

When Ahmad explicitly asks to start a project and confirms the name and scope, the agent can call `create_project` without asking him to open a terminal. The tool writes to the same vault, indexes the record, and audits the action.

The always-on plugin does not create projects. It only retrieves context. Project creation stays an explicit action because a passing idea or an ambiguous mention should not create a permanent project record.

The test suite passed with 47 tests after this addition.

## Next

Use `pir project new` or the `create_project` MCP tool for each new project. No new phase is defined.
