# ADR 0008. Deterministic Relevance Gating and Passage Snippets

## Context

The always-on OpenCode plugin injects retrieved vault records into every model request. After Phase 6 the English golden set measured a precision of 0.22 to 0.25, and every prompt that returned any record injected up to five. A second evaluation set shaped like real plugin prompts, `evaluations/datasets/plugin_prompts.jsonl`, showed the failure clearly. Short follow-ups and generic coding requests pulled in unrelated records, and long project work logs often outranked the canonical preference or integration record. The plugin also showed the first 700 characters of each record rather than the part that matched the query.

Three causes were visible in the code.

- The plugin removed a small stopword list and the server then built an OR query over every remaining token, so one generic word could match many records.
- FTS5 treats title, body, and tags with equal BM25 weight, and the reranker kept the top BM25 hit in place. Long work logs that mention a term incidentally could win.
- Ranking used whole-record overlap. A match in a title or tag was not separated from a term scattered somewhere in a 30 KB work log, and the rendered text did not show the matching passage.

Before changing code, the English golden set on the 37-record vault measured hit rate 0.95, recall 0.90, precision 0.24, and MRR 0.875. The Indonesian set measured hit rate 1.00, recall 0.90, precision 0.22, and MRR 0.70.

## Options

1. Keep flat BM25 and the preserve-top reranker and accept the noise.
2. Add a local neural reranker or embedding index now.
3. Keep FTS5 and add query shaping, column-weighted BM25, IDF-weighted concept coverage, a strict injection gate, adaptive record limits, and passage snippets.

## Decision

Adopt option 3. Neural semantic retrieval remains deferred under ADR 0006.

The server now owns query shaping. It removes English and Indonesian function words, merges overlapping variants, expands a small Indonesian to English lexicon, recognizes a few common phrases, and generates conservative singular and plural English forms. The plugin sends a trimmed, length-capped prompt with fenced code removed and sets `strict: true`.

FTS5 weights are passed through `bm25(records_fts, 0.0, 6.0, 1.0, 3.0)` so title matches weigh six times and tag matches three times a body match. SQLite documents these per-column weights as positional and the unindexed `record_id` column still occupies the first slot.

Each candidate is profiled against the query term groups. The profile counts matched groups, title or tag matches, heading matches, and best-passage matches, weighted by inverse document frequency computed from the searchable index. The score combines those signals, normalized BM25, the existing domain hints, and confidence. A hit is kept only when it covers enough query terms and one of these is true. It matches a title or tag, it matches an inferred domain, or it is a non-project record whose full set of resolved query terms appears. Strict mode rejects the single-term body-only path so generic prompts such as a bare technology noun do not inject a project summary. Results then drop below 80 percent of the top score and stop at the requested limit.

The response now carries a `snippet` field. It is built from the heading and paragraph with the strongest query match, capped at 700 characters. The plugin prefers `snippet` and falls back to `content` when an older server does not send it. Explicit MCP and API searches keep the permissive path so a deliberate single-topic lookup, such as a restricted access check, still works.

## Reasons

- Field weighting is supported directly by SQLite FTS5 without a new dependency or index migration.
- A deterministic query shaping and gating layer fixes observed noise before adding model-based reranking. Microsoft's RAG guidance describes reranking as a way to improve precision when broad recall brings marginally relevant chunks into the model, and recommends setting thresholds empirically against test data. That is the approach here.
- Passage-local matching and snippets address the long work-log failure. Anthropic's contextual retrieval guidance makes the same point about chunk selection and reranking before context reaches the model.
- The changes stay inside the existing `Retriever` boundary and preserve sensitivity filtering and the audit model.

## Consequences

- On the current 37-record vault the English set improved to hit rate 0.95, recall 0.85, precision 0.80, and MRR 0.90. The Indonesian set measured hit rate 1.00, recall 0.85, precision 0.925, and MRR 1.00.
- On the 24-task plugin prompt set with strict mode, hit rate is 1.00, recall 0.7949, precision 0.9487, MRR 0.9487, and zero false injections on 11 negative prompts. Rendered injected text fell from 2689.33 to 202.71 characters on average compared with the same path without reranking.
- Recall at k falls slightly because supplementary tail records are intentionally dropped. The measured hit rate stays at or above the previous baseline.
- Single-term explicit searches still work through the non-strict path. Prompt injection uses the stricter gate and may return nothing for bare follow-ups.
- No schema migration is needed. Passage splitting and snippets are computed from the indexed body at query time.
- If future evaluations show paraphrased or cross-language misses that metadata and ranking cannot fix, revisit semantic retrieval under ADR 0006.

## Results

Reports generated on 2026-12-24 on a 37-record snapshot with service version 0.12.0.

| Dataset | Hit rate | Recall | Precision | MRR | Rendered chars |
| --- | --- | --- | --- | --- | --- |
| English golden, pre-change | 0.95 | 0.90 | 0.24 | 0.875 | not measured |
| English golden, reranked | 0.95 | 0.85 | 0.80 | 0.90 | 367.25 |
| Indonesian golden, pre-change | 1.00 | 0.90 | 0.22 | 0.70 | not measured |
| Indonesian golden, reranked | 1.00 | 0.85 | 0.925 | 1.00 | 491.60 |
| Plugin prompts, rerank off, strict | 1.00 | 0.9231 | 0.2769 | 0.7244 | 2689.33 |
| Plugin prompts, rerank on, strict | 1.00 | 0.7949 | 0.9487 | 0.9487 | 202.71 |

The plugin prompt set has 13 positive tasks and 11 negative tasks. The negative clean rate rose from 0.4545 to 1.00 and the false injection rate fell from 0.5455 to 0.00.

Reports are `evaluations/results/retrieval_en_precision.json`, `evaluations/results/retrieval_id_precision.json`, `evaluations/results/retrieval_plugin_prompts.json`, and `evaluations/results/retrieval_plugin_prompts_fts.json`.

## References

- SQLite FTS5 documentation on bm25 column weights, https://www.sqlite.org/fts5.html#the_bm25_function
- Microsoft Learn, Develop a RAG solution, information retrieval phase, https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-information-retrieval
- Anthropic, Contextual Retrieval, https://www.anthropic.com/engineering/contextual-retrieval
