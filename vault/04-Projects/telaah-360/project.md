---
id: project-telaah-360
title: Telaah 360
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
repo: /Users/ahmad/Projects/Telaah-AI
related: []
tags:
- project
version: 2
---

# Telaah 360

## Objective

Evidence-based Indonesian stock research assistant for IDX. It combines public Yahoo Finance and IDX data, local quantitative analysis, OpenRouter language models, and a Qdrant semantic cache to produce traceable issuer research.

## Status

Active. The README describes Telaah v.2 with security hardening, input validation, server-side report storage, a grounding verifier, and a single analysis pipeline.

## Architecture

- Next.js App Router UI with API routes for analysis, contextual issuer Copilot, comparison, watchlist metrics, and market, insider, and commodity data.
- `/api/analyze` checks Qdrant semantic cache, gathers public Yahoo Finance and IDX evidence, computes technical and fundamental indicators locally, and synthesizes structured reports through OpenRouter.
- Reports are stored back into Qdrant for same-day semantic reuse.

## Constraints

- Informational and educational tool, not investment advice.
- Default market-data path needs no API key. Qdrant runs through Docker or OrbStack.
- Node.js 20.9+ is required. Never commit `.env` or API keys.

## Decisions

- Use public Yahoo Finance and IDX endpoints for market data.
- Use Qdrant semantic cache to reduce repeated model and data work.
- Keep a single analysis pipeline with grounding verification in v.2.

## Lessons

No PIR lessons recorded yet.

## Next milestone

See the repository TODO.md for pending work.

## Work log

### 2026-12-22 — Initial project record

- Goal. Give the Telaah 360 repository a PIR project record.
- Actions.
  - Created the PIR project record with repository path `/Users/ahmad/Projects/Telaah-AI`.
  - Captured the objective, architecture, constraints, and decisions from README.md.
- Evidence.
  - README.md describes Telaah v.2 and the analysis pipeline.
- Next. Append project work logs from future sessions.
