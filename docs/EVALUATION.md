# Evaluation

## Purpose

PIR must be measurably useful. API correctness and retrieval of some text are not enough. Evaluation must show whether PIR improves the quality of reasoning, decisions, writing, and research compared with a model-only baseline.

## Implementation status

Phase 6 built the evaluation lab.

- The golden set has 20 retrieval tasks in `evaluations/datasets/golden_tasks.jsonl`.
- The runner is `evaluations/runner.py`.
- The baseline and reranked reports are in `evaluations/results/`.
- The writing and reasoning rubrics are in `evaluations/writing/rubric.md` and `evaluations/reasoning/rubric.md`.
- The model comparison protocol is in `evaluations/model-comparison/README.md`.
- The agent compatibility checklist is in `evaluations/agent-compatibility/README.md`.

The deterministic reranker is enabled. It preserves the top BM25 hit, reranks remaining candidates with BM25, title, tag, domain, and confidence signals, adds conservative English plural variants to reranker tokens and domain inference, and protects possessives. Its default domain weight is 0.4 after context evaluation. Neural semantic retrieval is deferred with the evidence recorded in `docs/ADR/0006-semantic-retrieval-deferred.md`.

Retrieval metrics vary with vault state because project work logs grow returned records. The stored baseline and reranked reports are historical Phase 6 snapshots. Re-run the runner against the current index and record the date, PIR commit, service version, record count, dataset, limit, and rerank setting before treating any metric as current.

The Indonesian retrieval set has 10 tasks. Its Phase 6 result was hit rate 1.00, recall 0.90, precision 0.22, and MRR 0.75. Measure it again on the current vault rather than assuming that historical snapshot still applies.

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
- Write an email in Ahmad's voice.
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
- Consistency with Ahmad's corrections.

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

The retrieval harness is `evaluations/runner.py`. It reads the golden task set, queries the local index, and reports hit rate, recall, precision, MRR, and context size.

```sh
uv run python evaluations/runner.py --output evaluations/results/retrieval_baseline.json
uv run python evaluations/runner.py --rerank --label retrieval-rerank --output evaluations/results/retrieval_rerank.json
```

The harness is repeatable. A result without the model, prompt, date, and context package is not a valid result.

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
