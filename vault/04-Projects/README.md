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

## Current projects

- [[personal-intelligence-repository]]
- [[04-Projects/telaah/project|Telaah]]
