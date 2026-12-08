# ADR 0004. FTS5 Before Embeddings

## Context

Semantic retrieval is attractive but adds embedding models, vector storage, synchronization, cost, latency, and evaluation complexity. The first version has a small personal vault and clear metadata.

## Options

1. Start with embeddings and a vector database.
2. Start with SQLite FTS5 and metadata filters, then add embeddings if evaluation shows a gap.
3. Use a hosted search service.

## Decision

Start with SQLite FTS5 and metadata filters. Add embeddings or reranking only after the baseline is measured and a concrete failure profile is documented.

## Reasons

- The baseline is deterministic and easy to debug.
- No extra infrastructure in the first version.
- Personal knowledge has strong metadata such as domain, project, and confidence.
- Evaluation can show whether semantic retrieval actually helps.
- The vault is small enough for full-text search.

## Consequences

- The baseline may miss paraphrases and vocabulary mismatch.
- Semantic retrieval remains a Phase 6 decision.
- The system must invest in good tags, titles, and domain mapping.
- The evaluation harness must exist before the semantic experiment.
