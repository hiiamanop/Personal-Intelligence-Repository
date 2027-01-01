# Evaluation

## Purpose

PIR must be measurably useful. API correctness and retrieval of some text are not enough. Evaluation must show whether PIR improves the quality of reasoning, decisions, writing, and research compared with a model-only baseline.

## Implementation status

Phase 6 built the evaluation lab. ADR 0008 added plugin-shaped prompts and negative tasks so false injection is measured directly. Private task sets and result snapshots are kept local and are not included in the public repository.

- Use a JSONL task file with `id`, `query`, `expected`, and `intent` fields.
- The runner is `evaluations/runner.py`.
- Historical measurements in this document describe the private evaluation vault and are not bundled with the code.
- The writing and reasoning rubrics are in `evaluations/writing/rubric.md` and `evaluations/reasoning/rubric.md`.
- The model comparison protocol is in `evaluations/model-comparison/README.md`.
- The agent compatibility checklist is in `evaluations/agent-compatibility/README.md`.

The deterministic relevance path is enabled. Query shaping removes stopwords, expands a small bilingual lexicon, recognizes phrases, and adds conservative English plural and singular forms. FTS5 candidates are ordered with column weights for title, tags, and body. Candidates are profiled by IDF-weighted query term coverage, title or tag matches, heading matches, passage matches, domain hints, BM25, and confidence. For non-history queries, Work log matches count at one-third weight and gating and snippets use durable record content. Gating and the 80 percent score cutoff narrow the result, and a 700-character passage snippet is returned for prompt injection. Prompt injection uses `strict: true`. Explicit searches stay permissive. See `docs/ADR/0008-deterministic-relevance-gating.md` and `docs/ADR/0016-discount-work-log-matches-in-retrieval.md`. Neural semantic retrieval remains deferred under `docs/ADR/0006-semantic-retrieval-deferred.md`.

Retrieval metrics vary with vault state because project work logs grow returned records. Re-run the runner against an isolated copy of the current vault and record the date, PIR commit, service version, record count, dataset, limit, rerank setting, and strict setting before treating any metric as current.

Current results on a 37-record snapshot from 2026-12-24 with service version 0.12.0.

| Dataset | Config | Hit rate | Recall | Precision | MRR | Rendered chars | Negative clean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| English golden | rerank | 0.95 | 0.85 | 0.80 | 0.90 | 367.25 | n/a |
| Indonesian golden | rerank | 1.00 | 0.85 | 0.925 | 1.00 | 491.60 | n/a |
| Plugin prompts | no rerank, strict | 1.00 | 0.9231 | 0.2769 | 0.7244 | 2689.33 | 0.4545 |
| Plugin prompts | rerank, strict | 1.00 | 0.7949 | 0.9487 | 0.9487 | 202.71 | 1.00 |

A 2026-12-31 context projection snapshot on a 39-record vault kept those retrieval metrics unchanged and measured full versus projected context as English 12,626.20 to 2,986.15 characters, Indonesian 20,654.90 to 3,084.50, and plugin prompts 5,745.54 to 1,206.88. See ADR 0015 for the answer-evaluation comparison and its limits.

A later 39-record snapshot on 2026-12-31 measured section-aware context projection. English reranked full context fell from 12,626.20 to 2,986.15 characters, Indonesian from 20,654.90 to 3,084.50, and plugin prompts from 5,745.54 to 1,206.88, with all retrieval metrics unchanged. In a refreshed eight-task answer evaluation, PIR projected context scored 28.25 of 35, effectively equal to full PIR context at 28.50 and materially below the manual brief at 31.13, while reducing prompt characters by 83.9 percent. See ADR 0015 and the AI Engineering Journey report for 2026-12-31.

Pre-change measurements on the same vault were English hit rate 0.95, recall 0.90, precision 0.24, MRR 0.875 and Indonesian hit rate 1.00, recall 0.90, precision 0.22, MRR 0.70. The lower recall at k is intentional because the score cutoff drops supplementary tail records. Hit rate did not fall.

A later retrieval drift pass on 2026-12-31 discounted Work log matches in relevance scoring under ADR 0016. On the same isolated 39-record snapshot:

| Dataset | Config | Hit rate | Recall@5 | Precision@5 | MRR | Negative clean |
| --- | --- | --- | --- | --- | --- | --- |
| English golden | rerank before | 0.95 | 0.85 | 0.7917 | 0.90 | n/a |
| English golden | rerank after | 0.95 | 0.85 | 0.7917 | 0.90 | n/a |
| Indonesian golden | rerank before | 1.00 | 0.85 | 0.8700 | 1.00 | n/a |
| Indonesian golden | rerank after | 1.00 | 0.85 | 0.9000 | 1.00 | n/a |
| Plugin prompts | strict before | 1.00 | 0.7949 | 0.9487 | 0.9615 | 1.00 |
| Plugin prompts | strict after | 1.00 | 0.7949 | 0.9487 | 0.9615 | 1.00 |
| Long queries | rerank before | 0.75 | 0.5417 | 0.5625 | 0.75 | n/a |
| Long queries | rerank after | 1.00 | 0.7292 | 0.7083 | 1.00 | n/a |

The long-query set returned the expected primary record for all eight tasks after the change, including `ans-01` and `ans-03`, which previously dropped their expected records. Four expected tail records remain absent due to the existing gate and cutoff. A fresh isolated copy of the live 39-record vault repeated the same direction. The weight band is narrow and the task set is small, so treat the exact weight as provisional when Work logs grow.

## Principles

- Evaluate outcomes, not just components.
- Use a fixed task set and a consistent rubric.
- Compare against a baseline.
- Separate model quality from context quality.
- Record the date, model, prompt, and context package for every run.
- Prefer a small, carefully reviewed set over a large, noisy set.

## Golden set

Start with twenty tasks. Each task has a prompt, an expected context set, a rubric, and a reference answer where useful.

Initial task categories

- Explain an unfamiliar technical concept.
- Write a technical proposal.
- Create a presentation outline.
- Evaluate a technology choice.
- Review a flawed architecture.
- Revise a poor AI-generated document.
- Research a current technical question.
- Plan a project.
- Retrieve a personal preference.
- Detect a conflict between two records.
- Propose a memory candidate.
- Reject a bad memory candidate.
- Answer with insufficient context.
- Extract evidence with citations.
- Write an email in the owner's voice.
- Summarize a project decision.
- Compare two models with the same context.
- Test a restricted-data boundary.
- Test a stale record.
- Test a duplicate memory.

## Metrics

### Retrieval

- Recall of the expected records.
- Precision of the returned records.
- Context size in tokens.
- Rate of irrelevant personal information.
- Rate of missing provenance.
- Rate of correctly labeled hypotheses.

### Memory

- Duplicate detection rate.
- Conflict detection rate.
- False promotion rate.
- Correction handling rate.
- Audit completeness.

### Writing

- Naturalness.
- Clarity.
- Accuracy.
- Narrative coherence.
- Formatting restraint.
- Consistency with the owner's corrections.

### Reasoning

- Identification of assumptions.
- Evidence quality.
- Uncertainty handling.
- Trade-off analysis.
- Resistance to sycophancy.
- Quality of the recommendation.

### Research

- Source quality.
- Citation accuracy.
- Separation of finding and interpretation.
- Freshness.
- Handling of missing evidence.

### System

- Latency.
- Index rebuild time.
- Error rate.
- Security boundary violations.

## Baselines

Compare at least three configurations.

1. Model only, no personal context.
2. Model with a manually written context brief.
3. Model with PIR retrieval.

This separates the value of personal context from the value of the retrieval system.

## Harness

The retrieval harness is `evaluations/runner.py`. It reads a golden task set, queries the local index, and reports hit rate, recall, precision, MRR, negative clean rate, false injection rate, average full context size, and average rendered snippet size.

```sh
uv run python evaluations/runner.py --rerank --label retrieval-rerank --output evaluations/results/retrieval_rerank.json
uv run python evaluations/runner.py --dataset evaluations/datasets/golden_tasks_id.jsonl --rerank --label retrieval-id
uv run python evaluations/runner.py --dataset evaluations/datasets/plugin_prompts.jsonl --rerank --strict --label plugin-prompts
uv run python evaluations/runner.py --dataset evaluations/datasets/long_queries.jsonl --rerank --label long-queries
```

Tasks with an empty `expected` list are negative tasks. They count as a hit only when nothing is returned. Positive metrics are averaged over positive tasks only. The runner reads the index at `--db` or `PIR_DB_PATH` directly, so use an isolated copy with `PIR_VAULT_PATH` and `PIR_DB_PATH` for recorded comparisons. It reports full context characters, projected context characters from `server/context_projection.py`, rendered snippet characters, and the projection version in the config block.

The harness is repeatable. A result without the date, service version, record count, dataset, and limit is not a valid snapshot.

Use pytest for automated checks and a rubric for qualitative judgments. Human review is required for writing and reasoning quality.

## Model comparison

Run the same task with the same PIR context across different models. This distinguishes improvements caused by the model from improvements caused by context and retrieval.

Record model name, version, provider, temperature where relevant, and context package.

## Acceptance criteria

Phase 3 retrieval is acceptable when it beats the manual context brief on recall and relevance without a large increase in context size.

Phase 4 memory is acceptable when duplicate and conflict detection work on the golden set and no confirmed record is overwritten without an audit event.

Phase 5 research is acceptable when important claims have primary sources and unsupported claims are labeled.

Phase 6 semantic retrieval is acceptable only when it improves measured recall or answer quality over the FTS5 baseline.

## Reporting

Each evaluation run produces a short report with the configuration, the metrics, the failures, and the decision. Store reports with the task definitions so future changes can be compared.
