# Evaluations

This directory holds the PIR evaluation lab. The design is documented in `docs/EVALUATION.md`.

The lab evaluates retrieval, reasoning, writing, memory behavior, research quality, and agent compatibility. It separates model quality from context quality.

## Structure

```text
evaluations/
├── datasets/
│   ├── golden_tasks.jsonl
│   ├── golden_tasks_id.jsonl
│   └── plugin_prompts.jsonl
├── results/
│   ├── retrieval_baseline.json
│   ├── retrieval_rerank.json
│   ├── retrieval_id.json
│   ├── retrieval_en_precision.json
│   ├── retrieval_id_precision.json
│   ├── retrieval_plugin_prompts.json
│   └── retrieval_plugin_prompts_fts.json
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

Run the baseline, the reranked configuration, and the plugin prompt set. Use an isolated `PIR_VAULT_PATH` and `PIR_DB_PATH` when recording results.

```sh
uv run python evaluations/runner.py --output evaluations/results/retrieval_baseline.json
uv run python evaluations/runner.py --rerank --label retrieval-rerank --output evaluations/results/retrieval_rerank.json
uv run python evaluations/runner.py --dataset evaluations/datasets/golden_tasks_id.jsonl --rerank --label retrieval-id --output evaluations/results/retrieval_id.json
uv run python evaluations/runner.py --dataset evaluations/datasets/plugin_prompts.jsonl --rerank --strict --label retrieval-plugin-prompts --output evaluations/results/retrieval_plugin_prompts.json
```

The runner reads the local SQLite index and the golden task set. It reports hit rate, recall at k, precision at k, MRR, negative clean rate, false injection rate, average full context characters, and average rendered snippet characters. Tasks with an empty expected list are negative tasks and count as a hit only when nothing is returned.

Current results on a 37-record snapshot from 2026-12-24 with service version 0.12.0.

- English golden reranked, hit rate 0.95, recall 0.85, precision 0.80, MRR 0.90.
- Indonesian golden reranked, hit rate 1.00, recall 0.85, precision 0.925, MRR 1.00.
- Plugin prompts reranked with strict mode, hit rate 1.00, recall 0.7949, precision 0.9487, MRR 0.9487, negative clean rate 1.00.
- Plugin prompts without reranking and with strict mode, precision 0.2769, MRR 0.7244, negative clean rate 0.4545.
- Pre-change snapshots on the same 37-record vault measured English precision 0.24 and Indonesian precision 0.22.

The deterministic relevance pass is enabled. Field-weighted BM25, query shaping, IDF-weighted coverage gating, adaptive score cutoff, and passage snippets replaced the preserve-top reranker. Prompt injection uses `strict: true`. Semantic retrieval is deferred. See `docs/ADR/0008-deterministic-relevance-gating.md` and `docs/ADR/0006-semantic-retrieval-deferred.md`.

The historical Phase 6 files remain in `evaluations/results/` as snapshots from a smaller vault.

## Qualitative evaluation

Use the reasoning and writing rubrics for human review. Use the model comparison protocol to compare configurations. Use the agent compatibility checklist when connecting a new agent.

## Rules

- Every result records the task, model, date, and context package.
- Do not compare different context budgets without saying so.
- Human review is required for writing and reasoning quality.
- A retrieval change is justified only by a measured improvement or a documented failure.
- Keep the task set small and carefully reviewed before making it larger.
