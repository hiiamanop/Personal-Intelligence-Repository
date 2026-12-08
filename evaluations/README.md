# Evaluations

This directory holds the PIR evaluation lab.

The design is documented in `docs/EVALUATION.md`. The first datasets are created after the retrieval baseline exists, because a task set without a working baseline cannot measure improvement.

## Structure

```text
evaluations/
├── datasets/
│   └── golden.jsonl
├── retrieval/
├── reasoning/
├── writing/
└── agent-compatibility/
```

## Rules

- Every result records the model, prompt, date, and context package.
- Do not compare results produced with different context budgets without saying so.
- Human review is required for writing and reasoning quality.
- A retrieval change is justified only by a measured improvement or a documented failure.
- Keep the task set small and carefully reviewed before making it larger.
