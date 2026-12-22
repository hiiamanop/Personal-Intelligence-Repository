---
id: feedback-2026-12-22-memory-in-obsidian
title: Write all memory records to the Obsidian vault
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
  - memory
  - obsidian
version: 1
---

# Write all memory records to the Obsidian vault

Ahmad explicitly asked that all memory records also be recorded in Obsidian.

- The PIR vault at `/Users/ahmad/Projects/personal-intelligence/vault` is the Obsidian source of truth for memory.
- Whenever a memory record is created or updated in `~/.config/opencode/memory/`, mirror the same record into the appropriate vault domain folder with valid frontmatter and update the relevant memory index.
- Do not leave new memory only in the interim OpenCode memory directory.
- After changing vault files, run `pir index` so retrieval stays current.
