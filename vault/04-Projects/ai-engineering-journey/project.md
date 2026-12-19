---
id: project-ai-engineering-journey
title: AI Engineering Journey
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-19'
updated: '2026-12-19'
last_verified: '2026-12-19'
review_after: null
sensitivity: private
sources:
- cli:project-new
repo: /Users/ahmad/Projects/ai-engineering-journey
related: []
tags:
- project
version: 3
---

# AI Engineering Journey

## Objective

Structured 24-week learning path toward AI engineer roles with an optional 12-week forward deployed engineer extension. PIR is the evaluation-driven laboratory and this repository holds the roadmap, notes, and portfolio evidence.

## Status

active

## Architecture

The workspace is a documentation-first Git repository. `README.md` explains the purpose, working rules, and baseline. `TIMELINE.md` holds the 24-week sprint schedule, checklists, and optional 12-week forward deployed engineer extension.

PIR at `~/Projects/personal-intelligence` remains the evaluation-driven laboratory. Experiments, measurements, and reports in this project reference PIR commits, service versions, and evaluation outputs.

## Constraints

- Keep one active sprint at a time.
- Target 6 to 8 focused hours per week.
- Make PIR changes only for a measured need with explicit acceptance criteria.
- Do not add embeddings, frameworks, or infrastructure before evaluation justifies them.
- Do not mix learning experiments with unrelated local changes in PIR.
- Write documentation, reports, code, and commit messages in English.

## Decisions

- Use PIR as the single project spine for learning AI engineering.
- Run a 24-week core path with an optional 12-week forward deployed engineer extension.
- Start with a read-only baseline refresh because the recorded Phase 6 retrieval results predate the current 22-record vault.

## Lessons

- Stored evaluation metrics age with the vault. Refresh the baseline before interpreting drift.
- The active reranker improves English MRR by 0.0083 through one rank change while increasing average context by 28.84 percent through promotion of long project records.
- Literal plural token handling is the first testable cause for the `ret-003` miss. The `ret-012` miss and the reranker context-bloat redesign are separate experiments.

## Next milestone

Run Sprint 2 by testing conservative English plural normalization for `ret-003` across query tokenization, reranker overlap, and domain inference. Keep the change only if `ret-003` recovers without regression in hit rate, recall, MRR, or average context.

## Work log

### 2026-12-19 — Establish Sprint 1 baseline and failure analysis

- Goal. Complete Sprint 1 by refreshing the PIR retrieval baseline on the current vault, documenting coverage and ranking failures, checking statistical uncertainty, and selecting one testable Sprint 2 hypothesis.
- Actions.
  - Verified PIR health, ran pir doctor, validated the vault, and ran the test suite.
  - Ran English baseline, English reranked, and Indonesian reranked evaluations against the current 23-record index and saved timestamped JSON results in the learning repository.
  - Analyzed all coverage failures and ranking-only misses, including the two complete misses ret-003 and ret-012.
  - Investigated tokenization, inferred domains, expected record contents, and long-record context contributions for the failing cases.
  - Wrote reports/sprint-01-baseline.md with metrics, confidence intervals, failure tables, observations, and the Sprint 2 hypothesis.
  - Updated README.md and TIMELINE.md with the refreshed baseline, Sprint 1 completion, context acceptance guardrail, and revised Sprint 2 instructions.
  - Committed the Sprint 1 evidence and documentation as d789af8.
- Decisions.
  - Accept the 2026-12-19 baseline on 23 indexed records as the current Sprint 1 baseline.
  - Add average context characters to the Sprint 2 acceptance guardrail because the reranker increased average context by 28.84 percent for an MRR gain of 0.0083.
  - Test the ret-003 plural-token normalization hypothesis in Sprint 2 and keep ret-012 out of that experiment.
  - Defer the ret-012 domain-inference issue and the reranker context-bloat redesign to separate later experiments, with context work in Sprint 3.
- Evidence.
  - PIR service 0.12.0 indexed 23 records with zero index errors. Vault validation checked 23 records with no errors. All 71 tests passed in 1.96s.
  - English no-rerank baseline metrics were hit rate 0.90, recall 0.85, precision 0.23, MRR 0.8167, and average context 9,094.75 characters.
  - English reranked metrics were hit rate 0.90, recall 0.85, precision 0.23, MRR 0.825, and average context 11,717.55 characters.
  - Indonesian reranked metrics were hit rate 1.00, recall 0.90, precision 0.22, MRR 0.70, and average context 11,615.20 characters.
  - Sprint 1 report is at /Users/ahmad/Projects/ai-engineering-journey/reports/sprint-01-baseline.md and raw JSON results are under reports/evaluations/2026-12-19/.
  - Learning repository commit d789af8 recorded the report, raw results, refreshed baseline, and updated timeline. Working tree was clean after the commit.
- Next. Start Sprint 2 by confirming the ret-003 root cause with a failing test, then test conservative plural normalization across query tokenization, reranker overlap, and domain inference.

### 2026-12-19 — Create learning workspace and timeline

- Goal. Create a dedicated learning workspace, document the 24-week PIR-based learning timeline, register the project in PIR, and prepare the session to move into the new project directory.
- Actions.
  - Created /Users/ahmad/Projects/ai-engineering-journey and initialized a Git repository on main.
  - Wrote README.md with the project purpose, learning loop, PIR baseline summary, working rules, and start point.
  - Wrote TIMELINE.md with the dated PIR baseline, six four-week sprints, actionable checklists, and optional FDE extension.
  - Created the PIR project record project-ai-engineering-journey and filled its architecture, constraints, decisions, and next milestone.
  - Committed the initial workspace as 28f53d0 Create AI engineering learning roadmap.
- Decisions.
  - Use PIR as the single project spine for the learning path.
  - Run a 24-week core AI engineering path with an optional 12-week forward deployed engineer extension.
  - Refresh the PIR baseline before changing code because the stored Phase 6 metrics predate the current 22-record vault.
- Evidence.
  - Documentation files README.md and TIMELINE.md exist in /Users/ahmad/Projects/ai-engineering-journey.
  - Git commit 28f53d0 created three tracked files and the working tree is clean.
  - PIR health reported 23 indexed records with zero index errors after record creation.
  - Baseline snapshot from read-only runs on 2026-12-19 recorded PIR service 0.12.0 with 22 records, 71 passing tests, English reranked MRR 0.825 and context 11910.35 characters, Indonesian reranked MRR 0.70 and context 11198.1 characters.
- Next. Start Sprint 1 by refreshing the PIR retrieval baseline on the current vault and writing the one-page baseline and failure taxonomy report.
