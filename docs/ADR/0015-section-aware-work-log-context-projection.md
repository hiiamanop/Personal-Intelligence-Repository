# ADR 0015. Section-Aware Work Log Context Projection

## Context

Sprint 3 of the AI Engineering Journey measured a context-budget gap. The default context package returned full record bodies. Long project records dominated, and their `Work log` sections made up 78.9 to 90.5 percent of those records. On the eight-task answer evaluation, PIR context averaged 39,935 characters and 11,300 input tokens while scoring 30.25 out of 35, below the 30.81 manual brief that used 564 characters.

The retrieval path already produced a 700-character passage snippet for automatic plugin, hook, and proxy injection. The full-record gap remained in `get_relevant_context`, `get_project_context`, and the answer-evaluation package. By 2026-12-31 the live vault had 39 records and `project-example` alone contained 53,119 characters, of which 49,728 were Work log content.

## Decision

Add deterministic section-aware projection to the default context tools in `server/context_projection.py`.

- Records without a `## Work log` section pass through unchanged.
- When the task has no history or work-log intent, the Work log section is omitted from the projected content and replaced with a short note that states the omitted size and points to `get_knowledge_record` for the full record.
- History intent covers explicit requests such as work log, history, recent changes, what changed, sessions, implementation history, commits, and their common Indonesian equivalents.
- When history intent is present, matching Work log entries are ranked by query-term and heading overlap. At most two entries are selected and the whole Work log projection is bounded to 900 characters, with an explicit projection note.
- `get_relevant_context` and `get_project_context` return projected content. `search_personal_knowledge` and `get_knowledge_record` keep full record content so explicit research and record lookup are unchanged.
- Automatic plugin, hook, and proxy injection keeps using the existing passage snippet, which is already bounded.
- `evaluations/runner.py` reports `projected_context_chars` per task and `avg_projected_context_chars` per run alongside full and rendered context metrics. `PROJECTION_VERSION` is stored in evaluation configs.
- No schema migration is needed. Markdown remains the source of truth and the projection is computed at query time.

## Options considered

1. Shorten Work log records permanently or archive old entries.
2. Have a model summarize each project record on every query.
3. Apply a deterministic query-aware projection at read time for default context tools.

Option 3 was adopted. Option 1 destroys history or changes source files. Option 2 adds model latency, cost, and nondeterminism to every context request and sends vault content to a model provider just to build context. Option 3 is local, testable, reversible, and leaves full content intact.

## Consequences

- Default context becomes much smaller on project-heavy queries while ranking and retrieval metrics stay unchanged.
- The model sees the project objective, status, architecture, constraints, decisions, lessons, and next milestone, but not hundreds of lines of work history unless the task asks for history.
- Explicit history questions still receive the most relevant Work log entries, capped by budget.
- Full records remain one tool call away through `get_knowledge_record` and remain visible in Obsidian.
- Lexical history-intent and entry scoring can miss paraphrased historical questions or select an imprecise entry. The projection note makes omission visible.
- The answer-quality effect was judged against the manual brief and full PIR context on the same tasks, model, and rubric. The projected context matched full PIR context quality while using much less context, but neither PIR variant beat the manual brief. Context reduction alone is not evidence of better answers.

## Verification

Tests cover omitted Work log, matching entry selection, recent-entry fallback with history intent, bounded projection size, unchanged records, MCP projection for `get_relevant_context` and `get_project_context`, full `get_knowledge_record` and search results, and projected context metrics in the runner.

On the 39-record snapshot the runner measured average full context and projected context as follows.

| Dataset | Avg full context chars | Avg projected context chars | Reduction |
| --- | --- | --- | --- |
| English golden, rerank | 12,626.20 | 2,986.15 | 76.3% |
| Indonesian golden, rerank | 20,654.90 | 3,084.50 | 85.1% |
| Plugin prompts, rerank, strict | 5,745.54 | 1,206.88 | 79.0% |

Retrieval hit rate, recall, precision, MRR, and negative clean rate are identical before and after because ranking is untouched. On the eight answer-eval tasks, average projected content fell from 48,774.12 to 4,967.75 characters, a reduction of 89.8%. The average serialized prompt fell from 52,772.38 to 8,473.75 characters, a reduction of 83.9%.

The refreshed eight-task answer evaluation used the same model, prompt template, rubric, and two repetitions per cell as Sprint 3, with four configurations on the same 39-record snapshot.

| Configuration | Mean score out of 35 | Mean percent |
| --- | --- | --- |
| Model only | 24.125 | 68.9% |
| Manual brief | 31.125 | 88.9% |
| PIR full context | 28.500 | 81.4% |
| PIR projected context | 28.250 | 80.7% |

Projected context is effectively equal to full PIR context on this snapshot. The 0.25-point difference is 0.7 percent of the maximum and below the single-reviewer noise threshold. Both PIR configurations remain below the manual brief by about 2.6 to 2.9 points, which matches the Sprint 3 finding that PIR has not beaten a concise hand-written brief.

Two tasks explain most of the remaining gap. On `ans-01` and `ans-03` the current 39-record vault returned unrelated long project records ahead of the expected cognition and communication-preference records under both full and projected context. Retrieval drift is a separate problem from context projection and should be the next measured experiment. The decision is to enable projection by default for default context tools because it preserves PIR context quality relative to full context with materially less context, while continuing to report that PIR does not beat the manual brief.

## References

- Learning experiment reports are kept locally and are not part of the public repository.
- ADR 0008 deterministic relevance gating and passage snippets.
- `docs/RETRIEVAL_DESIGN.md` context projection behavior.
- `docs/MCP_INTEGRATION.md` context tool contracts.
- `docs/EVALUATION.md` projected context metrics.
