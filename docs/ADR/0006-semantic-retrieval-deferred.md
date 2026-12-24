# ADR 0006. Semantic Retrieval Deferred After Evaluation

The ranking and gating decision was later refined by ADR 0008. The decision to defer neural semantic retrieval still stands.

## Context

Phase 6 evaluated retrieval quality on a twenty-task golden set.

The active vault has sixteen records after the Phase 6 dashboards were added.

The FTS5 baseline produced a hit rate of 0.90, recall of 0.875, precision of 0.24, MRR of 0.90, and average context of 7798.5 characters.

A deterministic reranker using title overlap, tag overlap, domain hints, and confidence was evaluated. The reranker preserves the top BM25 hit and reranks the remaining candidates. It produced the same hit rate and MRR, with recall improving to 0.90, precision to 0.25, and average context falling to 7589.55 characters.

The remaining retrieval misses are two tasks where the expected record is not in the top five. They are ranking and domain cases, not clear vocabulary or paraphrase failures.

## Options

1. Add a neural embedding model and a vector index now.
2. Add a lightweight lexical vector model.
3. Defer semantic retrieval and keep the deterministic baseline plus stable reranker.
4. Replace SQLite retrieval with a hosted semantic search service.

## Decision

Adopt the stable reranker. Defer neural semantic retrieval.

Revisit semantic retrieval when the evaluation set shows a clear vocabulary or paraphrase failure that cannot be fixed with metadata, tags, or reranking, and when a compatible local embedding provider is available.

## Reasons

- The reranker improved recall, precision, and context size with no MRR loss.
- The current golden set does not demonstrate a semantic gap that justifies a neural model.
- A neural model adds a model download, runtime dependency, latency, and a new privacy surface.
- A hosted service adds an external dependency and sends personal context to another provider.
- The retrieval layer remains behind the `Retriever` interface, so a semantic provider can be added later without changing callers.

## Consequences

- Some paraphrased or cross-language queries may miss until semantic retrieval is added.
- The evaluation lab must continue to track retrieval failures.
- The system stays simple, local, and easy to debug.
- Adding embeddings later requires a new ADR, a provider interface, and a measured improvement over the current baseline.

## Current metrics

- Baseline hit rate 0.90, recall 0.875, precision 0.24, MRR 0.90, context 7798.5.
- Reranked hit rate 0.90, recall 0.90, precision 0.25, MRR 0.90, context 7589.55.

Reports are in `evaluations/results/`.
