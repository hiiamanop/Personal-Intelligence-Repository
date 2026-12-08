---
id: dashboard-research-log
title: Research Log
domain: 09-Dashboards
record_type: dashboard
confidence: confirmed
verification: verified-by-owner
created: 2026-12-08
updated: 2026-12-08
last_verified: 2026-12-08
review_after: null
sensitivity: private
sources:
  - conversation:2026-12-08
related:
  - evidence-fastapi-lifespan-events-4ffd9c
  - evidence-github-profile-2026-12-08
  - dashboard-personal-overview
tags:
  - dashboard
  - research
  - evidence
version: 1
---

# Research Log

## Stored evidence

- [[evidence-fastapi-lifespan-events-4ffd9c]] covers FastAPI lifespan context managers. The source is official FastAPI documentation, assessed as primary and high reliability. The record is stored as unverified evidence.
- [[evidence-github-profile-2026-12-08]] covers the authenticated GitHub profile and public repository data. The source is the GitHub API through the official MCP server.

## Source assessment

The evidence service classifies sources as primary, secondary, community, or unknown. The label is a starting point. The finding and the interpretation are separated in every evidence record.

## Research flow

Agents search stored and external evidence through `search_external_evidence`, fetch a public source through `fetch_external_source`, and save a reference through `save_research_reference`. Saved evidence is not personal memory.

## Related

- [[personal-intelligence-repository]]
- [[evaluation-lab]]
