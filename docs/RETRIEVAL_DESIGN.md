# Retrieval Design

## Goal

Retrieval should give an agent the smallest useful set of personal context for the current task. It must not inject the whole vault, and it must not hide uncertainty or provenance.

## Implementation status

Phase 6 added a deterministic reranker and an evaluation lab. ADR 0008 later tightened the same deterministic path after evaluation showed the main gap was precision, not recall. ADR 0016 discounted Work log matches in relevance scoring after long queries drifted toward project Work logs. Neural semantic retrieval and embeddings remain disabled.

The retrieval path has five stages.

1. Query shaping removes English and Indonesian function words, merges overlapping variants, expands a small Indonesian to English lexicon, recognizes a few phrases such as `tanda baca` to punctuation, and adds conservative singular and plural English forms.
2. SQLite FTS5 matches the query. Candidate ordering uses `bm25(records_fts, 0.0, 6.0, 1.0, 3.0)` so the title counts six times, the body once, and tags three times. The unindexed `record_id` column occupies the first weight slot.
3. Each candidate is profiled against the query term groups. The profile counts matched groups, title or tag matches, heading matches, and best-passage matches, weighted by inverse document frequency from the searchable index. The score combines those signals, normalized BM25, inferred domain hints, and confidence. For non-history queries, Work log matches count at one-third weight so long append-only sections do not outrank durable record content. History queries count Work log matches at full weight.
4. A relevance gate keeps a record only when it covers enough query terms and matches a title or tag, matches an inferred domain, or is a non-project record whose full set of resolved query terms appears. The gate and snippet use durable record content for non-history queries. Prompt injection passes `strict: true`, which rejects the single-term body-only path. Explicit searches keep the permissive default.
5. Candidates drop below 80 percent of the top score and stop at the requested limit. Each kept record receives a `snippet` built from the heading and paragraph with the strongest query match in the scored body, capped at 700 characters.

Possessives and Indonesian source keys are protected from English pluralization. The detailed weights and constants live in `server/relevance.py`.

Recorded evaluation metrics depend on vault state. Project work logs grow the records that can be returned, so rerun the evaluation runner on an isolated copy of the current vault and record the date, record count, dataset, limit, rerank setting, and strict setting before comparing. The Phase 6 baseline was measured on sixteen records and must not be treated as current.

Neural semantic retrieval and embeddings remain deferred. The evaluation sets have not shown a semantic gap that justifies a model download, runtime dependency, latency, and privacy surface. See `docs/ADR/0006-semantic-retrieval-deferred.md` and `docs/ADR/0008-deterministic-relevance-gating.md`.

The evaluation runner is `evaluations/runner.py`. Current reports are `evaluations/results/retrieval_en_precision.json`, `evaluations/results/retrieval_id_precision.json`, and `evaluations/results/retrieval_plugin_prompts.json`.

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

## FTS retrieval

The first version uses SQLite metadata filters and FTS5.

- Filter by domain, sensitivity, and optional restrict opt-in.
- Use FTS5 MATCH with shaped query terms and their variants.
- Rank candidates with column-weighted BM25 and the deterministic relevance profile.
- Fall back to recent confirmed records only when no term matches and fallback is allowed. A gated-out result set returns nothing so noisy matches do not become unrelated recency.

The path is deterministic, local, and easy to evaluate. It is the reference against which later semantic retrieval must prove improvement.

## Ranking

The implemented deterministic score is:

```text
score =
  1.0 * matched_idf
+ 3.0 * title_or_tag_idf
+ 0.3 * heading_idf
+ 0.3 * best_passage_idf
+ 1.0 * normalized_bm25
+ 2.0 * domain_match
+ 0.2 * confidence_weight
```

The inverse document frequency for a query term group is `log((N + 1) / (df + 1))` using the searchable index. A query term group includes the original token, bilingual variants, and conservative plural or singular forms. Heading matches also boost the passage used for the snippet. These weights were selected on the golden and plugin prompt sets, not by intuition alone. Tune them with new evaluation data before changing them.

For records with a `## Work log` section, a non-history query scores the durable body at full weight plus one-third of the positive difference between the full-record profile and the durable profile. A query with history intent scores the full body at full weight. The Work log discount affects relevance ranking, gating features, and snippets, but not FTS candidate eligibility or stored record content. See ADR 0016.

## Context projection

Default context tools apply a deterministic section-aware projection in `server/context_projection.py`. Records without a `## Work log` section pass through unchanged. For records with a Work log, the section is omitted when the task has no history intent and replaced with a short note pointing to `get_knowledge_record` for the full record. When the task asks for work log or history, up to two matching entries are selected by query-term overlap and the Work log projection is bounded to 900 characters.

`get_relevant_context` and `get_project_context` return projected content. `search_personal_knowledge` and `get_knowledge_record` keep full content. Automatic plugin, hook, and proxy injection continues to use the 700-character passage snippet. The projection function itself does not change ranking or retrieval eligibility and requires no schema migration. Retrieval scoring separately discounts Work log matches for non-history queries under ADR 0016. See ADR 0015.

## Prompt injection gating

The always-on plugin sends `strict: true` with its request. Strict mode is intentionally stricter than an explicit MCP or API search because it runs on every prompt.

- A candidate must match at least two resolved query terms, or one when only one exists in the index.
- Unapproved external evidence is excluded before ranking. A record with `record_type: evidence` is quarantined unless `confidence` is `confirmed` and `verification` is not `retrieved-source`. The same rule applies to IDF counts, record counts, and fallback-to-recent results.
- A title or tag match, or an inferred domain match, passes the gate.
- A body-only match passes when the record is not a project record and all resolved query terms appear. Strict mode additionally requires at least two resolved terms so generic single-noun prompts do not inject work logs.
- Surviving records below 80 percent of the top score are dropped, then the requested limit applies.
- The plugin renders the server-provided `snippet` instead of the first 700 characters of the record.

Explicit searches such as `search_personal_knowledge`, `get_knowledge_record`, and restricted-read tests keep the permissive path. They may return a single-term body match when the user deliberately asks for it. They also return quarantined evidence with provenance so explicit research can inspect unverified sources. They never bypass the sensitivity filter.

Records with `status: deprecated` are excluded from search, recent lists, and automatic prompt context in both strict and explicit modes. They remain readable by id through `get_record` with their `superseded_by` field so stale history can still be inspected.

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

The budget is a parameter, not a constant. Different intents can use different limits. The plugin requests at most five records, and the 80 percent score cutoff usually returns one or two. The server still returns full `content` for API and MCP callers and adds a compact `snippet` for prompt injection.

## Conflict and uncertainty

When records conflict, include both and label the conflict. Do not choose silently.

When a record is a hypothesis, include the label. Do not present it as fact.

When the retrieved context is insufficient, say so. Do not fill the gap with model assumptions.

## Sensitivity

Retrieval must filter by sensitivity before the context leaves the service.

- `general` can be included when relevant.
- `private` can be included with minimal necessary detail.
- `restricted` can be included under the owner's standing consent, but only when the task requires it. Do not include restricted detail in summaries that do not need it.
- `secret` is never included in a context package.

## Evaluation

Measure recall and precision on a golden set of tasks. Include negative prompts that should inject nothing so false injections are measured directly. Measure rendered snippet size alongside full record size. Measure whether the context package improves output quality against a model-only baseline. Track latency and the rate of irrelevant records.

A retrieval change is justified only when it improves a measured outcome or fixes a demonstrated failure.

## When to add embeddings

Add embeddings only after the FTS5 baseline has a measured failure profile. Examples include vocabulary mismatch, paraphrased questions, and cross-language retrieval. The evaluation must show that semantic retrieval improves recall without unacceptable precision loss or latency.

## Failure handling

- If the index is stale, fall back to a direct vault scan for the requested domains.
- If the database is unavailable, return a clear error instead of an empty package.
- If the token budget is exceeded, drop lower-ranked records and report the truncation.
- If a record is unreadable, skip it and log the error.
