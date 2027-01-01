# Evaluations

This directory holds the PIR evaluation lab. The design is documented in `docs/EVALUATION.md`.

The lab evaluates retrieval, reasoning, writing, memory behavior, research quality, and agent compatibility. It separates model quality from context quality.

## Structure

```text
evaluations/
├── retrieval/
├── reasoning/
│   └── rubric.md
├── writing/
│   └── rubric.md
├── model-comparison/
│   └── README.md
├── agent-compatibility/
│   └── README.md
└── runner.py
```

## Retrieval evaluation

Provide your own JSONL task set and use an isolated `PIR_VAULT_PATH` and `PIR_DB_PATH` when recording results.

```sh
uv run python evaluations/runner.py --dataset your_tasks.jsonl --rerank --label retrieval-rerank
```

The runner reads the local SQLite index and the task file. Each task has `id`, `query`, `expected`, and `intent`. It reports hit rate, recall at k, precision at k, MRR, negative clean rate, false injection rate, average full context characters, average projected context characters, and average rendered snippet characters. Tasks with an empty expected list are negative tasks and count as a hit only when nothing is returned.

The deterministic relevance pass is enabled. Field-weighted BM25, query shaping, IDF-weighted coverage gating, adaptive score cutoff, and passage snippets replaced the preserve-top reranker. Non-history queries discount Work log matches to one-third weight under ADR 0016. Prompt injection uses `strict: true`. Default context tools also apply section-aware Work log projection from ADR 0015. Semantic retrieval is deferred. See `docs/ADR/0008-deterministic-relevance-gating.md`, `docs/ADR/0006-semantic-retrieval-deferred.md`, `docs/ADR/0015-section-aware-work-log-context-projection.md`, and `docs/ADR/0016-discount-work-log-matches-in-retrieval.md`.

Evaluation task sets and result snapshots from the private vault are intentionally not included in this repository.

## Qualitative evaluation

Use the reasoning and writing rubrics for human review. Use the model comparison protocol to compare configurations. Use the agent compatibility checklist when connecting a new agent.

## Rules

- Every result records the task, model, date, and context package.
- Do not compare different context budgets without saying so.
- Human review is required for writing and reasoning quality.
- A retrieval change is justified only by a measured improvement or a documented failure.
- Keep the task set small and carefully reviewed before making it larger.
