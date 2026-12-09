# Maintenance Note. Workflow Hardening

## Date

2026-12-09.

## Purpose

Three requests were addressed together. Make pending memory visible at session start, decide whether a local model is needed for retrieval, and make sure every project has a PIR record.

## Memory review

- Added `pir memory review` as an interactive CLI. It walks pending candidates one by one and supports approve, reject, skip, and quit.
- The `pir-always` plugin now checks for pending candidates once per new session and injects a `<pir_pending>` summary. The model mentions the candidates briefly and suggests `pir memory review`.
- The plugin never approves or rejects candidates.
- The pending summary is only injected once per session and only when candidates exist.

## Indonesian retrieval and local model decision

- Added `evaluations/datasets/golden_tasks_id.jsonl` with 10 Indonesian retrieval tasks.
- Added `evaluations/results/retrieval_id.json`.
- Current Indonesian results are hit rate 1.00, recall 0.90, precision 0.22, MRR 0.75, and average context 8094.1 characters.
- A local embedding model is not justified yet. The main gap is ranking precision and context size, not semantic understanding.
- The next retrieval work should tune ranking, relevance thresholds, and context budgets before adding a model.

## Project coverage

- Project records now support a `repo` field.
- Added `pir project list`.
- Added `pir project audit --root ~/Projects`. It scans immediate child directories with a `.git` directory and compares them with the `repo` field in project records.
- Added `--fix` to create records for missing repositories.
- Added `create_project` to the MCP write tools. The agent can create a project record from a session when Ahmad explicitly asks and confirms the name and scope.
- Added `04-Projects/README.md` as the project register.
- Added project links to the active-projects dashboard.

The audit found one missing repository, `Telaah`. A project record was created at `04-Projects/telaah/project.md` with a description from its README, the repository path, and the current commit. The audit now reports no missing repositories for `Telaah` and `personal-intelligence`.

## Verification

- The test suite passed with 48 tests.
- The service runs version 0.8.0 with 17 records.
- `pir project list` shows `project-pir` and `project-telaah`.
- `pir project audit --root ~/Projects` reports two repositories, two recorded, and no missing.
- The Indonesian evaluation report was generated from the local index.

## Boundaries

- The audit only scans immediate child directories under the configured root. It does not scan every directory on the Mac.
- `--fix` creates a minimal project record from the repository folder name. The owner should enrich the objective and architecture.
- A local model is not installed. The decision is deferred until the evaluation shows a semantic gap that ranking cannot fix.
- The pending summary appears at the start of a new session. It is a summary, not the full candidate review.

## Next

Use the workflow. Create a project record at the start of every project, run the project audit when checking coverage, and use `pir memory review` when the session summary shows pending candidates. No new phase is defined.
