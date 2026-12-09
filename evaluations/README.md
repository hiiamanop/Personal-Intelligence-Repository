# Evaluations

This directory holds the PIR evaluation lab. The design is documented in `docs/EVALUATION.md`.

The lab evaluates retrieval, reasoning, writing, memory behavior, research quality, and agent compatibility. It separates model quality from context quality.

## Structure

```text
evaluations/
├── datasets/
│   └── golden_tasks.jsonl
├── results/
│   ├── retrieval_baseline.json
│   └── retrieval_rerank.json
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

Run the baseline and the reranked configuration.

```sh
uv run python evaluations/runner.py --output evaluations/results/retrieval_baseline.json
uv run python evaluations/runner.py --rerank --label retrieval-rerank --output evaluations/results/retrieval_rerank.json
uv run python evaluations/runner.py --dataset evaluations/datasets/golden_tasks_id.jsonl --rerank --label retrieval-id --output evaluations/results/retrieval_id.json
```

The runner reads the local SQLite index and the golden task set. It reports hit rate, recall at k, precision at k, MRR, and average context size.

Current results on twenty tasks

- Baseline hit rate 0.90, recall 0.875, precision 0.24, MRR 0.90.
- Reranked hit rate 0.90, recall 0.90, precision 0.25, MRR 0.90.
- Baseline average context 7798.5 characters.
- Reranked average context 7589.55 characters.

The stable reranker is enabled because it improved recall, precision, and context size without new infrastructure or MRR loss. Semantic retrieval is deferred. See `docs/ADR/0006-semantic-retrieval-deferred.md`.

The Indonesian set has 10 tasks and currently reaches hit rate 1.00, recall 0.90, precision 0.22, and MRR 0.75. The next retrieval work is ranking precision and context size. A local embedding model is not justified yet.

## Qualitative evaluation

Use the reasoning and writing rubrics for human review. Use the model comparison protocol to compare configurations. Use the agent compatibility checklist when connecting a new agent.

## Rules

- Every result records the task, model, date, and context package.
- Do not compare different context budgets without saying so.
- Human review is required for writing and reasoning quality.
- A retrieval change is justified only by a measured improvement or a documented failure.
- Keep the task set small and carefully reviewed before making it larger.
