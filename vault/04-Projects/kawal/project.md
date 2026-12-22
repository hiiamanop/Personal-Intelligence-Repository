---
id: project-kawal
title: KAWAL
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-22'
updated: '2026-12-22'
last_verified: '2026-12-22'
review_after: null
sensitivity: private
sources:
- cli:project-new
- repo:README.md
repo: /Users/ahmad/Projects/kawal
related: []
tags:
- project
version: 2
---

# KAWAL

## Objective

Research prototype for processing Indonesian citizen complaints with auditable multi-agent decisions. Agent-Reach is the read-only source discovery layer, recorded fixtures provide reproducible input, and evaluation measures the harness outputs.

## Status

Active research prototype. It is not production software and does not create real government tickets, send replies to citizens, or replace human review.

## Architecture

- Agent-Reach CLI adapters for read-only multi-channel discovery and live X search.
- AgentReachClient and AgentReachXSource normalize posts into saved fixtures and an optional `social_media_posts` persistence layer.
- ReplayXSource feeds recorded fixtures into harness analysis and evaluation.
- A local FastAPI and SQLite monitor console shows scans, trust decisions, and forwarding drafts.
- Thread context uses the SourceThread model and Agent-Reach X thread reader for root posts, replies, quotes, hashtags, and media.

## Constraints

- Read-only discovery. Do not create real tickets, message citizens, or replace human review.
- Project scope and evidence contract are fixed in `docs/DIRECTION.md`.
- The repository is a research prototype, not production-ready.

## Decisions

- Keep Agent-Reach as the source discovery layer and replay fixtures for evaluation.
- Keep the monitor console local with FastAPI and SQLite.

## Lessons

No PIR lessons recorded yet.

## Next milestone

See `docs/DIRECTION.md` and the repository TODO.md.

## Work log

### 2026-12-22 — Initial project record

- Goal. Give the KAWAL repository a PIR project record.
- Actions.
  - Created the PIR project record with repository path `/Users/ahmad/Projects/kawal`.
  - Captured the objective, architecture, constraints, and decisions from README.md.
- Evidence.
  - README.md describes the source flow, harness status, and non-production scope.
- Next. Append project work logs from future sessions.
