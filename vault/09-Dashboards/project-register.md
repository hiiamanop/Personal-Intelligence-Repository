---
id: dashboard-project-register
title: Project Register
domain: 09-Dashboards
record_type: dashboard
confidence: confirmed
verification: verified-by-owner
created: '2026-12-09'
updated: '2026-12-24'
last_verified: '2026-12-24'
review_after: null
sensitivity: private
sources:
- generated:project-register
related:
- dashboard-active-projects
- dashboard-personal-overview
tags:
- dashboard
- projects
version: 55
---

# Project Register

Generated from the project records in `04-Projects`. Do not edit the table by hand. Run `pir project dashboard` to refresh it.

| Project | Status | Last work log | Updated | Repository |
| --- | --- | --- | --- | --- |
| [[04-Projects/3d-model/project\|3D Model]] | Active. Claude Code handles the project sessions, and the workspace is now connected to PIR through the `pir` MCP ser... | 2026-12-24 | 2026-12-24 | `/Users/ahmad/Projects/3d-model` |
| [[04-Projects/personal-intelligence-repository\|Personal Intelligence Repository]] | Phase 0 is approved. Phases 1 through 6 are complete. The system is in evaluation-driven maintenance. | 2026-12-24 | 2026-12-24 | `/Users/ahmad/Projects/personal-intelligence` |
| [[04-Projects/interview-assistant/project\|Interview Assistant]] | active | 2026-12-22 | 2026-12-22 | `/Users/ahmad/Projects/interview-assistant` |
| [[04-Projects/kawal/project\|KAWAL]] | Active research prototype. It is not production software and does not create real government tickets, send replies to... | 2026-12-22 | 2026-12-22 | `/Users/ahmad/Projects/kawal` |
| [[04-Projects/kawal-dashboard/project\|Kawal Dashboard]] | Active. Runs as a Rust and Axum application with SQLite and an Inertia React interface built with TypeScript, Tailwin... | 2026-12-22 | 2026-12-22 | `/Users/ahmad/Projects/kawal-dashboard` |
| [[04-Projects/opendesign/project\|OpenDesign]] | Repository present in the workspace. No PIR work log has been recorded for it yet. | 2026-12-22 | 2026-12-22 | `/Users/ahmad/Projects/open-design` |
| [[04-Projects/telaah-360/project\|Telaah 360]] | Active. The README describes Telaah v.2 with security hardening, input validation, server-side report storage, a grou... | 2026-12-22 | 2026-12-22 | `/Users/ahmad/Projects/Telaah-AI` |
| [[04-Projects/ai-engineering-journey/project\|AI Engineering Journey]] | active | 2026-12-19 | 2026-12-19 | `/Users/ahmad/Projects/ai-engineering-journey` |
| [[04-Projects/markisha/project\|Markisha]] | running | 2026-12-14 | 2026-12-14 | `/Users/ahmad/Projects/markisha` |
| [[04-Projects/project-ai-style-audit\|AI Style Audit]] | Repository exists at `/Users/ahmad/Projects/ai-style-audit`. The CLI implements `profile`, `audit`, `edit`, `brief`,... | 2026-12-09 | 2026-12-09 | `/Users/ahmad/Projects/ai-style-audit` |
| [[04-Projects/ii5022-uas-survey-paper/project\|II5022 UAS Survey Paper]] | Paper and slide are complete. The current deliverables are a 4-page IEEE two-column paper, a one-slide presentation,... | 2026-12-09 | 2026-12-09 | - |
| [[04-Projects/telaah/project\|Telaah]] | The repository exists at /Users/ahmad/Projects/Telaah. The last recorded commit is e68fc32, which merged PR #10 for a... | 2026-12-09 | 2026-12-09 | `/Users/ahmad/Projects/Telaah` |

## Add a work log entry

Append a structured entry at the end of a work session.

```sh
uv run pir log add <project> --title "..." --goal "..." --action "..." --next "..."
```

The `append_work_log` MCP tool writes the same entry from an agent session. The entry goes into the project record, not into a separate chat transcript.
