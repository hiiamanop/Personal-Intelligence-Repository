# Retrieval Design

## Goal

Retrieval should give an agent the smallest useful set of personal context for the current task. It must not inject the whole vault, and it must not hide uncertainty or provenance.

## Implementation status

Phase 6 added a deterministic reranker and an evaluation lab.

The deterministic reranker considers BM25, title overlap, tag overlap, inferred task domains, and confidence. It preserves the top BM25 hit and reranks the remaining candidates. Its default domain weight is 0.4 after context evaluation showed lower weight kept ranking quality while reducing the promotion of long project records. English query tokens add conservative plural variants in reranker tokens and domain hints, while FTS query tokens remain unchanged. Possessives and Indonesian source keys are protected. The reranker is enabled by default; neural semantic retrieval and embeddings remain disabled.

Recorded evaluation metrics are historical and depend on vault state. Project work logs grow returned records, so rerun the evaluation runner on the current vault and record the date, commit, record count, dataset, limit, and rerank setting before comparing. The Phase 6 baseline was measured on sixteen records and must not be treated as current.

Neural semantic retrieval and embeddings remain deferred. The golden set has not shown a semantic gap that justifies a model download, new runtime dependency, latency, and privacy surface. See `docs/ADR/0006-semantic-retrieval-deferred.md`.

The evaluation runner is `evaluations/runner.py`. The reports are in `evaluations/results/`.

The vault is written in English, while Ahmad often asks in Indonesian. Common Indonesian query terms are expanded to their English equivalents before FTS5 matching. The same terms are added to the domain hints used by the reranker. This keeps Indonesian questions usable without an embedding model. The English golden set metrics are unchanged.

## Task classification

The first step is to classify the task intent. The classification does not need a model. A rules-based classifier with explicit signals is enough for the baseline.

Initial intents are technical documentation, presentation, technical decision, code review, research, personal planning, writing revision, and general conversation.

Each intent maps to a set of domains.

| Intent | Domains |
| --- | --- |
| Technical documentation | 02, 03, 04 |
| Presentation | 02, 04, writing standards |
| Technical decision | 01, 03, 05, 10 |
| Code review | 04, 10 |
| Research | 01, 02, 08, 10 |
| Personal planning | 00, 07 |
| Writing revision | 02, 06 |
| General conversation | 00, 02 |

The mapping is a starting point. It will be tuned with evaluation data.

## Pipeline

1. Receive the task and the requesting agent.
2. Classify the intent.
3. Identify relevant domains and projects.
4. Retrieve confirmed records first.
5. Retrieve observed records and hypotheses with labels.
6. Retrieve project-specific context.
7. Filter by sensitivity and permission.
8. Evaluate relevance, confidence, freshness, and scope.
9. Detect conflicts.
10. Rank and select records within a token budget.
11. Build a compact context package.
12. Attach provenance and uncertainty.
13. Return the package to the agent.

## Baseline retrieval

The first version uses SQLite metadata filters and FTS5.

- Filter by domain, project, record type, confidence, and sensitivity.
- Use FTS5 MATCH with the task keywords.
- Rank with BM25 plus explicit boosts for confirmed records, domain match, project match, recency, and exact tag match.
- Fall back to recent confirmed records in the domain when FTS returns too few results.

The baseline is deterministic, fast, and easy to evaluate. It is the reference against which later semantic retrieval must prove improvement.

## Ranking

A practical starting formula is:

```text
score =
  3.0 * domain_match
+ 2.5 * project_match
+ 2.0 * confidence_weight
+ 1.5 * bm25_normalized
+ 1.0 * recency_weight
+ 1.0 * exact_tag_match
- 2.0 * conflict_penalty
- 3.0 * sensitivity_penalty
```

The weights are initial values. They must be tuned with the evaluation set, not by intuition alone.

## Context package

The context package is model-agnostic. It should be compact and structured.

```json
{
  "task": {
    "intent": "technical_decision",
    "domains": ["01-Cognition", "03-Knowledge", "05-Preferences", "10-Intellectual-Standards"]
  },
  "records": [
    {
      "id": "preferences-communication",
      "title": "Communication & Work Preferences",
      "content": "...",
      "confidence": "confirmed",
      "sensitivity": "private",
      "source": "conversation:2026-12-08",
      "updated": "2026-12-08"
    }
  ],
  "conflicts": [],
  "uncertainties": [],
  "budget": {
    "max_records": 12,
    "estimated_tokens": 1800
  }
}
```

## Budget

The context package has a hard record limit and an estimated token limit. The default limit should be small enough to leave room for the task and the model response. A useful starting point is eight to twelve records and roughly 1500 to 2500 tokens of personal context.

The budget is a parameter, not a constant. Different intents can use different limits.

## Conflict and uncertainty

When records conflict, include both and label the conflict. Do not choose silently.

When a record is a hypothesis, include the label. Do not present it as fact.

When the retrieved context is insufficient, say so. Do not fill the gap with model assumptions.

## Sensitivity

Retrieval must filter by sensitivity before the context leaves the service.

- `general` can be included when relevant.
- `private` can be included with minimal necessary detail.
- `restricted` can be included under Ahmad's standing consent, but only when the task requires it. Do not include restricted detail in summaries that do not need it.
- `secret` is never included in a context package.

## Evaluation

Measure recall and precision on a golden set of tasks. Measure whether the context package improves output quality against a model-only baseline. Track context size, latency, and the rate of irrelevant records.

A retrieval change is justified only when it improves a measured outcome or fixes a demonstrated failure.

## When to add embeddings

Add embeddings only after the FTS5 baseline has a measured failure profile. Examples include vocabulary mismatch, paraphrased questions, and cross-language retrieval. The evaluation must show that semantic retrieval improves recall without unacceptable precision loss or latency.

## Failure handling

- If the index is stale, fall back to a direct vault scan for the requested domains.
- If the database is unavailable, return a clear error instead of an empty package.
- If the token budget is exceeded, drop lower-ranked records and report the truncation.
- If a record is unreadable, skip it and log the error.
