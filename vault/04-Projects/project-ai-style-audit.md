---
id: project-ai-style-audit
title: AI Style Audit
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-09'
updated: '2026-12-09'
last_verified: '2026-12-09'
review_after: null
sensitivity: private
sources:
- cli:project-new
repo: /Users/ahmad/Projects/ai-style-audit
related: []
tags:
- project
version: 1
---

# AI Style Audit

## Objective

Personal CLI that audits drafts against the owner's own writing baseline and edits them toward his voice. Local Python 3.9, standard library only. Repository at /Users/ahmad/Projects/ai-style-audit.

## Status

Repository exists at `/Users/ahmad/Projects/ai-style-audit`. The CLI implements `profile`, `audit`, `edit`, `brief`, `rewrite`, and `compare`. The README documents usage and the demo.

## Architecture

The tool is a local Python CLI. The analyzer builds a baseline profile from the owner's documents and reports per-feature z-scores. The editor applies conservative mechanical fixes. The brief generator produces a model-ready rewrite prompt grounded in the baseline. The rewriter calls a configured engine and checks that numbers, quotations, and code spans survive. The analyzer, editor, and brief generator use the standard library and run offline.

## Constraints

- Local-first.
- Standard library only for the offline path.
- The rewriter may use a local model or a network service.
- The tool is not an AI detector and not an evasion tool.

## Decisions

- Measure distance from a corpus the owner controls instead of scoring against detectors.
- Keep structural preservation checks in the rewriter.
- Keep the offline path dependency-free.

## Lessons

- Detector scores are unreliable across writers and detectors.
- A single percentage hides that uncertainty.

## Next milestone

Build the first real baseline profile from Ahmad's own documents and use it on a real draft.

## Work log

### 2026-12-09 — Record reconciliation

- Goal. Replace the project template with the actual tool scope.
- Actions.
  - Read the repository README and recorded the commands, architecture, and boundaries.
- Evidence.
  - `README.md` documents the analyzer, editor, brief generator, rewriter, comparison command, and demo.
- Next. Build the first real baseline profile from Ahmad's own documents.
