---
id: working-notes
title: Internal Working Notes
domain: 07-Memory
record_type: memory
confidence: confirmed
verification: not-applicable
created: 2026-12-08
updated: 2026-12-22
last_verified: 2026-12-22
review_after: null
sensitivity: private
sources:
  - conversation:2026-12-22
related:
  - feedback-2026-12-22-project-record-session-start
  - project-pir
tags:
  - memory
  - internal-notes
  - working-state
version: 1
---

# Internal Working Notes

Do not surface this file as a status report. It exists to track state between sessions.

## Current state

- Setup is active. Context7 and the browser tool are connected. GitHub MCP is connected in read-only mode. Google Workspace CLI is installed and deferred by Ahmad.
- PIR Phases 1 through 6 are complete. The system is in evaluation-driven maintenance.
- The PIR service runs as the macOS LaunchAgent `com.ahmad.pir` on `127.0.0.1:8765`.
- The PIR MCP server is connected to OpenCode through the `pir-mcp` stdio bridge with read and write scopes.
- Memory candidates are approved locally with `pir memory approve`. Agents cannot approve their own proposals.
- Evidence search uses Bing RSS as a best-effort default provider. Evidence records are separate from personal memory.
- The evaluation lab uses 20 golden retrieval tasks. Deterministic reranking is enabled. Neural semantic retrieval is deferred in ADR 0006.
- Ahmad granted standing consent for restricted data on 2026-12-08.
- Ahmad has ADHD and does not want open-point lists in responses.

## Owner decisions

- All GitHub repositories may be accessed. Read-only first.
- Google authentication is deferred.
- Tech stack decisions are deferred until PIR planning.
- Documentation and memory are in English. Conversation adapts.

## Internal reminders

- At the start of every session, ensure the current working repository has a PIR project record; create it with `create_project` or `pir project new` if missing. `pir-always` does not create project records automatically.
- Every memory record must be mirrored to the Obsidian PIR vault at `~/Projects/personal-intelligence/vault`, not only `~/.config/opencode/memory/`.
- Finish the agreed plan. Do not end responses with unfinished-work lists.
- Raise only blocking decisions.
- Do not ask for tokens or passwords in chat. Use local setup flows.
