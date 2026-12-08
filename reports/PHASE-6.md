# Phase 6 Report

## Phase

Phase 6, advanced intelligence and evaluation.

## Status

Complete on 2026-12-08. Implementation commit `c50016c`.

## Goal

Add advanced intelligence only where it improves a measured outcome. The phase had to evaluate retrieval, build a repeatable evaluation lab, add specialist agents, and decide which advanced features were justified.

## Scope

Included a retrieval evaluation lab, a stable deterministic reranker, semantic retrieval evaluation, five specialist subagents, writing and reasoning rubrics, a model comparison protocol, an agent compatibility checklist, advanced Obsidian dashboards, and tests.

Excluded neural embedding models, a vector database, hosted semantic search, automatic model calls in the evaluation runner, and automatic agent orchestration for every task.

## What was built

- A stable reranker at `server/ranking.py`.
- Reranking integration in `server/retrieval.py`, enabled by default.
- A twenty-task golden set at `evaluations/datasets/golden_tasks.jsonl`.
- A repeatable retrieval runner at `evaluations/runner.py`.
- Baseline and reranked result reports in `evaluations/results/`.
- A semantic retrieval decision record at `docs/ADR/0006-semantic-retrieval-deferred.md`.
- Writing and reasoning rubrics under `evaluations/`.
- A model comparison protocol and an agent compatibility checklist.
- Five specialist subagents under `.opencode/agents/`.
- Three advanced dashboards for active projects, research, and the evaluation lab.
- Tests for ranking and evaluation metrics.

## Retrieval results

The golden set has twenty tasks.

- FTS5 baseline hit rate 0.90, recall 0.875, precision 0.24, MRR 0.90.
- Stable reranked hit rate 0.90, recall 0.90, precision 0.25, MRR 0.90.
- Baseline average context 7798.5 characters.
- Reranked average context 7589.55 characters.

The reranker preserves the top BM25 result and reranks the rest. It improved recall, precision, and context size without a loss in MRR. It is enabled by default.

Neural semantic retrieval was deferred. The golden set does not show a semantic gap that justifies a model download, new runtime dependency, latency, and privacy surface. The decision is recorded in ADR 0006.

## Specialist agents

Five read-only specialists are configured in `.opencode/agents/`.

- `reasoning-analyst`
- `writing-editor`
- `knowledge-researcher`
- `quality-evaluator`
- `intelligence-curator`

They deny file edits and shell commands. The researcher and curator can use the PIR MCP evidence and proposal tools. None of them can approve memory.

The `reasoning-analyst` was invoked as a live self-check. It returned its role and the first two decision checks, so the project agent discovery works.

## Evaluation lab

The lab separates model quality from context quality.

- `evaluations/runner.py` measures retrieval.
- `evaluations/writing/rubric.md` measures writing.
- `evaluations/reasoning/rubric.md` measures reasoning.
- `evaluations/model-comparison/README.md` defines the model comparison protocol.
- `evaluations/agent-compatibility/README.md` defines the agent checklist.

Run the retrieval evaluation with

```sh
uv run python evaluations/runner.py --output evaluations/results/retrieval_baseline.json
uv run python evaluations/runner.py --rerank --label retrieval-rerank --output evaluations/results/retrieval_rerank.json
```

## How to use the specialists

Ask the primary agent to use a specialist when its capability is needed. Examples

- Use the reasoning analyst to review a decision.
- Use the writing editor to rewrite a document.
- Use the knowledge researcher to find sources.
- Use the quality evaluator to score an output.
- Use the intelligence curator to propose memory candidates.

Do not run every specialist for every task.

## Verification

- The test suite passed with 40 tests.
- The vault validator reported 16 records with no errors.
- The service health endpoint reported status ok, 16 records, a running watcher, MCP ready, and version 0.6.0.
- `mcp list` showed `pir connected`.
- The baseline and reranked evaluation reports were regenerated on the final sixteen-record vault.
- The reranker improved recall from 0.875 to 0.90, precision from 0.24 to 0.25, and reduced context from 7798.5 to 7589.55 characters with MRR unchanged at 0.90.
- The `reasoning-analyst` subagent responded through the project agent configuration.
- The three new dashboards are indexed and visible in the vault.

## Decisions and trade-offs

- The stable reranker preserves the top BM25 hit. This avoids destabilizing a strong lexical match while still improving the lower ranks.
- The reranker is enabled because it improved multiple measured outcomes without new infrastructure.
- Neural semantic retrieval is deferred. The current evaluation does not justify the extra model, dependency, latency, and privacy surface. The decision is documented in ADR 0006.
- Specialist agents are read-only for files and shell. The curator can propose memory but cannot approve it. The owner retains validation authority.
- The evaluation lab runs retrieval checks directly against SQLite. Model calls are not embedded in the runner. This keeps the harness repeatable and provider-independent.
- Writing evaluation is rubric-based because there are no approved writing samples yet. The rubric is calibrated from Ahmad's explicit preferences and corrections.
- The project now has three dashboards for active projects, research, and evaluation. They are views, not the source of truth.

## Next

No new phase is defined. The system is in evaluation-driven maintenance. Further changes require a measured need and an approved plan.

## Reading guide

- `evaluations/README.md` for the lab structure and commands.
- `evaluations/results/` for the retrieval reports.
- `docs/ADR/0006-semantic-retrieval-deferred.md` for the semantic retrieval decision.
- `docs/RETRIEVAL_DESIGN.md` for the stable reranker.
- `.opencode/agents/` for the specialist prompts.
- `vault/09-Dashboards/` for the advanced dashboards.
- `server/ranking.py` for the reranker implementation.
- `tests/test_ranking.py` and `tests/test_evaluation.py` for verified behavior.
