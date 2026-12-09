---
id: dashboard-evaluation-lab
title: Evaluation Lab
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
  - project-pir
  - standard-decision-quality
  - dashboard-personal-overview
tags:
  - dashboard
  - evaluation
version: 1
---

# Evaluation Lab

## Purpose

The lab measures whether PIR improves retrieval, reasoning, writing, memory behavior, research quality, and agent compatibility. It separates model quality from context quality.

## Retrieval results

The English golden set has 20 tasks.

- FTS5 baseline hit rate 0.90, recall 0.875, precision 0.24, MRR 0.90.
- Reranked hit rate 0.90, recall 0.90, precision 0.25, MRR 0.90.
- Baseline average context 7798.5 characters.
- Reranked average context 7589.55 characters.

The Indonesian set has 10 tasks.

- Hit rate 1.00, recall 0.90, precision 0.22, MRR 0.75.
- Average context 8094.1 characters.

The next retrieval target is precision and context size, not a local embedding model.

The stable reranker was adopted because it improved recall, precision, and context size without losing MRR. It preserves the top BM25 hit and reranks the remainder. Neural semantic retrieval was deferred because the golden set does not show a semantic gap that justifies the extra dependency and privacy surface.

## Artifacts

- `evaluations/README.md`
- `evaluations/datasets/golden_tasks.jsonl`
- `evaluations/results/retrieval_baseline.json`
- `evaluations/results/retrieval_rerank.json`
- `evaluations/reasoning/rubric.md`
- `evaluations/writing/rubric.md`
- `evaluations/model-comparison/README.md`
- `evaluations/agent-compatibility/README.md`
- `docs/ADR/0006-semantic-retrieval-deferred.md`

## Related

- [[personal-intelligence-repository]]
- [[decision-quality]]
- [[active-projects]]
