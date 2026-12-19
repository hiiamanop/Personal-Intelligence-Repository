---
id: dashboard-inbox
title: Inbox
domain: 09-Dashboards
record_type: dashboard
confidence: confirmed
verification: verified-by-owner
created: '2026-12-10'
updated: '2026-12-19'
last_verified: '2026-12-19'
review_after: null
sensitivity: private
sources:
- generated:inbox
related:
- dashboard-personal-overview
- dashboard-project-register
tags:
- dashboard
- inbox
- capture
version: 164
---

# Inbox

Generated from `vault/Inbox` and the last index sync. Do not edit by hand.

## Notes waiting for capture

The inbox is empty.

## Indexing problems

No indexing errors.

## Capture

```sh
uv run pir capture note "Inbox/my-note.md"
uv run pir capture all
uv run pir capture status
```

Capture writes the frontmatter, moves the note into its domain folder, indexes it, and removes the inbox source. The body is preserved.

Last sync: 2026-12-19T04:13:22.572412+00:00
