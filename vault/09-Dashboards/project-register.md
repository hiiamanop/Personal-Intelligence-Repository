---
id: dashboard-project-register
title: Project Register
domain: 09-Dashboards
record_type: dashboard
confidence: confirmed
verification: verified-by-owner
created: '2026-12-09'
updated: '2026-12-10'
last_verified: '2026-12-10'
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
version: 11
---

# Project Register

Generated from the project records in `04-Projects`. Do not edit the table by hand. Run `pir project dashboard` to refresh it.

| Project | Status | Last work log | Updated | Repository |
| --- | --- | --- | --- | --- |
| [[04-Projects/personal-intelligence-repository\|Personal Intelligence Repository]] | Phase 0 is approved. Phases 1 through 6 are complete. The system is in evaluation-driven maintenance. Work log captur... | 2026-12-10 | 2026-12-10 | `/Users/ahmad/Projects/personal-intelligence` |
| [[04-Projects/project-ai-style-audit\|AI Style Audit]] | Repository exists at `/Users/ahmad/Projects/ai-style-audit`. The CLI implements `profile`, `audit`, `edit`, `brief`,... | 2026-12-09 | 2026-12-09 | `/Users/ahmad/Projects/ai-style-audit` |
| [[04-Projects/ii5022-uas-survey-paper/project\|II5022 UAS Survey Paper]] | Paper and slide are complete. The current deliverables are a 4-page IEEE two-column paper, a one-slide presentation,... | 2026-12-09 | 2026-12-09 | - |
| [[04-Projects/markisha/project\|Markisha]] | Active. The contract-first monorepo is in place. PR #5 merged to `main` as `d2868d5` on 2026-12-09. The repository de... | 2026-12-09 | 2026-12-09 | `/Users/ahmad/Projects/markisha` |
| [[04-Projects/telaah/project\|Telaah]] | The repository exists at /Users/ahmad/Projects/Telaah. The last recorded commit is e68fc32, which merged PR #10 for a... | 2026-12-09 | 2026-12-09 | `/Users/ahmad/Projects/Telaah` |

## Add a work log entry

Append a structured entry at the end of a work session.

```sh
uv run pir log add <project> --title "..." --goal "..." --action "..." --next "..."
```

The `append_work_log` MCP tool writes the same entry from an agent session. The entry goes into the project record, not into a separate chat transcript.
