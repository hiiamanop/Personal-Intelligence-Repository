# Project Register

Every project that Ahmad works on must have a record in this folder. A project record is the PIR source of truth for the project objective, status, architecture, constraints, decisions, lessons, and next milestone.

## Create a record

Use the CLI or ask the agent to call the PIR project tool.

```sh
uv run pir project new "Alpha" --description "A short project description." --repo ~/Projects/alpha --subfolder
```

The `--subfolder` form creates `04-Projects/alpha/project.md` and leaves room for additional notes in the same project folder. The flat form creates `04-Projects/project-alpha.md`.

## Check coverage

```sh
uv run pir project list
uv run pir project audit --root ~/Projects
```

The audit scans immediate child directories that contain a `.git` directory and compares them with the `repo` field in project records.

To create records for repositories that are missing one, run the audit with `--fix`.

```sh
uv run pir project audit --root ~/Projects --fix --subfolder
```

## Work log

Every project record has a `## Work log` section. Append an entry at the end of a work session.

```sh
uv run pir log add <project> --title "Session title" --goal "What the session set out to do." --action "What changed." --next "The next concrete step."
```

The project can be the record id, title, folder slug, or path stem. The entry updates the project status when `--status` is provided, bumps the record version, and refreshes the generated register.

## Project register

The generated dashboard is [[09-Dashboards/project-register]]. Do not edit the table by hand. Run `pir project dashboard` to refresh it.

The audit reports projects that still contain placeholders or have no work log entry.
