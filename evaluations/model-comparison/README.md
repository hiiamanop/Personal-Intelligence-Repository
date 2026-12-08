# Model Comparison

The purpose is to distinguish improvements caused by the model from improvements caused by PIR context, retrieval, and prompting.

## Conditions

Compare at least three configurations.

1. Model only, with no personal context.
2. Model with a manually written context brief.
3. Model with a PIR context package.

## Protocol

- Use the same task and rubric for every configuration.
- Record the model, provider, version, and date.
- Record whether reasoning or temperature settings changed.
- Record the context package size and the record ids used.
- Run each configuration more than once when the model is stochastic.
- Do not compare results produced with different context budgets without saying so.

## Tasks

Use the golden set in `evaluations/datasets/golden_tasks.jsonl` and the reasoning and writing rubrics.

## Result template

```text
Task:
Date:
Rubric:
Model:
Provider:
Version:
Configuration:
Context records:
Context characters:
Score:
Failures:
Decision:
```

## Rule

Do not claim that PIR improves output unless the same task and rubric show an improvement over the baseline. A better model is not evidence that PIR works.
