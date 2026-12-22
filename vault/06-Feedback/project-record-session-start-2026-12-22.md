---
id: feedback-2026-12-22-project-record-session-start
title: Ensure PIR project record at every session start
domain: 06-Feedback
record_type: feedback
confidence: confirmed
verification: confirmed-by-owner
created: 2026-12-22
updated: 2026-12-22
last_verified: 2026-12-22
review_after: null
sensitivity: private
sources:
  - conversation:2026-12-22
related:
  - feedback-initial-2026-12-08
  - project-pir
tags:
  - feedback
  - projects
  - session-start
version: 1
---

# Ensure PIR project record at every session start

Ahmad explicitly asked that every new session ensure the working repository has a PIR project record and create it when missing.

- At the start of each session, identify the current repository under `~/Projects` before doing project work.
- Check whether a PIR project record exists for that repository. If it is missing, create the record with the PIR `create_project` tool or `pir project new`, including the repository path and subfolder layout, before implementation.
- Do not assume `pir-always` creates project records automatically. It only retrieves context, auto-captures Inbox notes, and reminds the model to call `append_work_log` when a matching record already exists.
- At the end of the session, append a structured work log entry to the project record with goal, actions, decisions, evidence, verification, and next step.
