# ADR 0016. Discount Work Log Matches in Retrieval Scoring

## Context

ADR 0015 removed Work log sections from default context output, but the retrieval index and relevance scoring still analyzed full record bodies. Long natural questions therefore matched many incidental terms across large append-only Work logs. On a 39-record snapshot, two of the eight answer-eval tasks returned only long project records ahead of the records that held the answer.

- `ans-01` asks whether to analyze first or build a throwaway prototype. It expects `cognition-record`. Retrieval returned `project-visual`, `project-example`, and `project-paper` before the cutoff dropped the expected record.
- `ans-03` asks how code comments and project documentation should be written. It expects `communication-record` and `feedback-record`. Retrieval returned `project-example` and `project-paper` before the cutoff dropped both.

The Work log sections supplied most of the matched query terms for the project records. Whole-record matched IDF is unbounded by record length, so a 53,119-character project record could cover ten of twelve query groups while a concise preference record covered seven. The BM25 normalization contribution is capped below one point and did not offset that gap. The same records were retrieved by both full and projected context configurations, so this was a ranking problem rather than a projection failure.

## Options

1. Keep full Work log scoring and accept the drift.
2. Score only durable record content and ignore Work logs unless the query explicitly asks for history.
3. Score durable content fully and count Work log matches at a discounted weight unless the query asks for history.

Option 2 fixed both long-query failures cleanly, but `id-010` on the Indonesian golden set swapped `project-example` and `internal-notes`. PIR's memory storage was documented in its Work log as well as durable content, and dropping it entirely lowered that task's reciprocal rank from 1.0 to 0.5, reducing average MRR from 1.00 to 0.95.

## Decision

Adopt option 3. Work log matches count at one-third weight for relevance ranking unless the query expresses history intent. History queries keep full weight, matching `has_history_intent` from the context projection in ADR 0015.

For records with a Work log, `server/relevance.py` analyzes the durable body and the full body, then adds one-third of the incremental Work log score to the durable score. Gating and snippets use the durable profile for non-history queries, so Work log text cannot pass the relevance gate or become the rendered snippet incidentally. History queries use the full profile and snippet as before. The FTS5 index and schema are unchanged, and no dependency is added.

Weights were measured at 0, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60, and 1.00 on the 39-record snapshot. Lower weights improved long-query precision further but left `id-010` below `internal-notes`. Higher weights let `project-example` and `project-visual` re-enter the `ans-01` cutoff and at 0.40 re-enter `ans-03`. One-third is the simplest fraction inside the measured band that preserves all golden metrics and improves the long-query set. The band is narrow, so revisit the weight when the vault or Work logs change substantially.

## Consequences

The change applies to every retrieval caller because it sits inside the deterministic relevance pass. Explicit searches keep full record content and permissive gating. Non-history snippets now come from durable sections, so rendered text can shrink even when the returned record list is unchanged.

On the same isolated 39-record snapshot:

| Dataset | Config | Hit rate | Recall@5 | Precision@5 | MRR | Negative clean |
| --- | --- | --- | --- | --- | --- | --- |
| English golden | before | 0.95 | 0.85 | 0.7917 | 0.90 | n/a |
| English golden | after | 0.95 | 0.85 | 0.7917 | 0.90 | n/a |
| Indonesian golden | before | 1.00 | 0.85 | 0.8700 | 1.00 | n/a |
| Indonesian golden | after | 1.00 | 0.85 | 0.9000 | 1.00 | n/a |
| Plugin prompts | before | 1.00 | 0.7949 | 0.9487 | 0.9615 | 1.00 |
| Plugin prompts | after | 1.00 | 0.7949 | 0.9487 | 0.9615 | 1.00 |
| Long queries | before | 0.75 | 0.5417 | 0.5625 | 0.75 | n/a |
| Long queries | after | 1.00 | 0.7292 | 0.7083 | 1.00 | n/a |

The new `evaluations/datasets/long_queries.jsonl` set holds the eight answer-eval questions and expected records. Average full context on that set fell from 48,774.12 to 36,870.25 characters, projected context rose slightly from 4,967.75 to 5,057.25 because extra records remained above the cutoff, and average rendered snippet length fell from 998.25 to 579.88 characters. On the Indonesian and plugin sets, rendered snippets fell from 636.80 to 367.70 and 202.71 to 179.83 characters because snippets no longer came from Work logs.

Per-task changes on the long-query set:

- `ans-01` now ranks `cognition-record` first, followed by `project-example` and `project-visual`. The two project records remain above the 80 percent cutoff but below the expected record.
- `ans-03` now ranks `communication-record` first, followed by `project-journal`.
- `ans-08` restores `project-example` to first place; the previous unweighted projection analysis had placed `project-journal` above it.
- `ans-05` adds `evidence-fastapi-lifespan-events-4ffd9c` as a third result, increasing answer-set precision only partially.

Four expected records remain absent because of the existing gate and score cutoff: `feedback-record` in `ans-02` and `ans-03`, `standard-quality-record` and `preferences-record` in `ans-06`, and `dashboard-overview` in `ans-08`. This change addresses Work log drift, not those remaining calibration gaps.

A second isolated snapshot copied from the live 39-record vault after Work log updates produced the same direction of results. Golden English, Indonesian, and plugin metrics held or improved, and long-query hit rate rose from 0.75 to 1.00 with MRR from 0.75 to 1.00.

## Limits

- Two 39-record snapshots from one vault and one day, with eight handcrafted long queries reused from the answer evaluation. The long-query set was also the set used to diagnose the problem.
- The one-third weight sits in a narrow measured band. It is a deterministic heuristic, not a semantic model.
- BM25 still indexes full bodies including Work logs; only the rerank profile discounts them. A Work log can still admit a candidate through FTS5 before scoring.
- History intent relies on the same keyword patterns as context projection. A history-style question without those patterns receives the discounted profile.
- No new answer-quality evaluation was run for this change. Retrieval metrics and record ordering are the measured outcomes.

## Verification

- `uv run pytest -q` passes with 157 tests.
- `uv run python scripts/validate_vault.py --vault <isolated snapshot>` passes with 39 records and no errors.
- Before and after reports for English, Indonesian, plugin, and long-query sets are stored with the 2026-12-31 learning evidence and summarized above.

## Performance

Analyzing both the durable and full bodies adds work for records with a Work log. On a six-query in-process benchmark against the 39-record snapshot, 1,500 warm strict searches moved from a mean of 5.68 ms and p95 of 8.84 ms to a mean of 6.83 ms and p95 of 10.86 ms. The measurement was taken in one local process and is not a service latency guarantee. If latency or vault growth becomes a problem, indexing durable and Work log sections separately would remove the duplicate analysis.
