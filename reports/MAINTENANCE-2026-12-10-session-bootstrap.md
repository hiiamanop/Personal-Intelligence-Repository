# Maintenance Note. Session Bootstrap

## Date

2026-12-10.

## Purpose

Make the PIR workflow start automatically when OpenCode loads and when a new session is created. The previous version depended on the user remembering to run commands or on the agent choosing to read project context.

## What changed

- Added `GET /projects/attention?directory=<session-directory>` to the core service.
- Added `pir project attention --directory <path>` for manual inspection.
- Added `project_summaries`, which matches a session directory to the project whose `repo` contains it.
- Updated the `pir-always` plugin to check `/health` when it loads.
- Updated the plugin to subscribe to `session.created`.
- The plugin now injects a `<pir_session>` block once per session with the current project, status, latest work log, attention list, and pending memory candidates.
- The plugin now injects a short `<pir_capture>` reminder on later turns until the session contains an `append_work_log` tool call.
- Updated `AGENTS.md` to recognize `<pir_session>` and `<pir_capture>`.
- Updated the architecture, operations, and README documentation.

## How it works

OpenCode loads the plugin in each location. On load, the plugin checks the PIR health endpoint and logs the service version, record count, and watcher state.

When a session is created, the `session.created` event carries the session directory. The plugin asks PIR for the project whose `repo` field contains that directory. It also reads the project attention list and pending memory candidates.

The plugin injects a block like this once per session.

```text
<pir_session>
Current project: Markisha (project-markisha)
Status: Active. The contract-first monorepo is in place.
Latest work log: 2026-12-09 — Record reconciliation
Record: 04-Projects/markisha/project.md
Repository: /Users/ahmad/Projects/markisha

Before the final answer, if this session changed Markisha, call append_work_log with goal, actions, decisions, evidence, and next step.
</pir_session>
```

On later turns, the plugin adds a short reminder until an assistant message contains an `append_work_log` tool call. The reminder is not added when the tool has already been called.

The plugin only processes the `session.created` event in the plugin instance whose location matches the session directory. Other instances ignore it. The context hook remains the fallback when the event is missed.

## Why capture stays explicit

The plugin does not write the work log itself. A work log needs a judgment about the goal, the decisions, and the evidence. Generating that from the full session would either send the transcript to a model or produce a low-quality mechanical summary. The chosen design makes the capture step mandatory and visible without guessing the content.

The agent writes the summary. The plugin enforces the step.

## Verification

- The test suite passed with 58 tests.
- `pir project attention --directory ~/Projects/markisha` returned the Markisha record with the latest work log.
- The service restarted at version 0.10.0 with 21 records, the watcher running, and MCP ready.
- The plugin log showed `PIR startup ok version 0.10.0 records 21 watcher true`.
- A new session at the project location produced `PIR session bootstrap ... project Personal Intelligence Repository`.
- The first context request produced `PIR session block injected ... project Personal Intelligence Repository` and `PIR injected 5 records, 4218 chars`.
- A test session at the project location produced one bootstrap log after the location filter.

## Decisions

- Automatic bootstrap, explicit capture. The plugin removes the discovery friction and keeps the judgment with the agent and owner.
- Match projects by repository path, not by session title. Titles are unreliable.
- Inject the bootstrap once per session. Repeat only the short capture reminder.
- Stop the reminder when an `append_work_log` tool call appears. Prose mentions do not count.

## Boundaries

- The bootstrap depends on a project record with a `repo` field. Sessions outside a recorded repository get no project match.
- The plugin does not summarize or approve memory.
- The attention list is a prompt hint, not a permission to edit records.
- The plugin fails open. If PIR is unavailable, the session continues without the bootstrap.

## Next

Use OpenCode normally. New sessions in a recorded project get the project context automatically. The agent still writes the work log when the session changes the project. No new phase is defined.
