---
id: project-ai-engineering-journey
title: AI Engineering Journey
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-19'
updated: '2026-12-19'
last_verified: '2026-12-19'
review_after: null
sensitivity: private
sources:
- cli:project-new
repo: /Users/ahmad/Projects/ai-engineering-journey
related: []
tags:
- project
version: 10
---

# AI Engineering Journey

## Objective

Structured 24-week learning path toward AI engineer roles with an optional 12-week forward deployed engineer extension. PIR is the evaluation-driven laboratory and this repository holds the roadmap, notes, and portfolio evidence.

## Status

active

## Architecture

The workspace is a documentation-first Git repository. `README.md` explains the purpose, working rules, and baseline. `TIMELINE.md` holds the 24-week sprint schedule, checklists, and optional 12-week forward deployed engineer extension.

PIR at `~/Projects/personal-intelligence` remains the evaluation-driven laboratory. Experiments, measurements, and reports in this project reference PIR commits, service versions, and evaluation outputs.

## Constraints

- Keep one active sprint at a time.
- Target 6 to 8 focused hours per week.
- Make PIR changes only for a measured need with explicit acceptance criteria.
- Do not add embeddings, frameworks, or infrastructure before evaluation justifies them.
- Do not mix learning experiments with unrelated local changes in PIR.
- Write documentation, reports, code, and commit messages in English.

## Decisions

- Use PIR as the single project spine for learning AI engineering.
- Run a 24-week core path with an optional 12-week forward deployed engineer extension.
- Start with a read-only baseline refresh because the recorded Phase 6 retrieval results predate the current 22-record vault.

## Lessons

- Stored evaluation metrics age with the vault. Refresh the baseline before interpreting drift.
- The active reranker improves English MRR through promotion of long project records while adding substantial context cost. Keep average context as an acceptance guardrail.
- Literal plural handling caused the `ret-003` reranker miss, but the fix belongs in reranker tokens and domain inference. Adding variants to FTS changed unrelated context and was rejected.
- FTS candidate presence does not imply reranker promotion. Check candidate rank and reranker signals before broadening query expansion.
- Possessive apostrophes and Indonesian source terms need explicit protection in query normalization.
- Context budget matters more than the available window. In Sprint 3, three project records supplied 51.4 percent of reranked English context and their Work log sections were 78.9 to 90.5 percent of record bodies.
- PIR context did not beat a concise manual brief in the Sprint 3 answer evaluation and used 70.8 times the brief context characters. Do not claim answer-quality improvement without the same-rubric comparison.
- Lowering the reranker domain weight from 1.2 to 0.4 preserved all ranking metrics and reduced English average context by 4.7 percent. The change was accepted and merged in pull request 2 at `e915d6a`.
- Restricted records and restricted memory candidates require admin scope. Read/write tokens cannot opt in to restricted reads.
- Inbox scans must skip symlinks and explicit capture must reject symlinks and path escapes with a `capture_path_rejected` audit event.
- Auth success and failure and restricted HTTP denials are audited without tokens. Malformed URL ports and whitespace feedback must return validation errors, not uncaught exceptions.
- Sprint 4 security hardening was accepted and merged in pull request 3 at `8caf706`.
- In Sprint 5, in-process retrieval p95 was 0.964 ms and HTTP p95 was 2.215 ms on the local 23-record baseline. The initial local target is HTTP p95 at or below 10 ms on this setup, not a production guarantee.
- Context is heavy-tailed. English reranked context averaged 16,138.2 characters with median 7,729 and maximum 63,852, and long Work log sections keep increasing the average.
- A restore drill rebuilt 23 records in 198.96 ms and matched every baseline metric and per-task result. A fresh Git restore lost restricted directory and file modes, so operators must chmod 700 the directory and 600 the files inside.
- Logs and audit rows are not automatically rotated or pruned. Review size monthly, archive before deletion, and keep manual rotation in operations.
- Sprint 5 operations documentation was accepted and merged in pull request 4 at `2c125ed`.
- Sprint 6 completed the core deliverables with a documented pilot substitution. No prospective two-week external trial ran. An 11-day retrospective usage audit plus controlled before-and-after benchmarks was completed instead.
- Actual PIR usage from 2026-12-08 to 2026-12-19 was 11 active days, 23 records, 6 project records, 33 work log appends, and 50 deliberate agent MCP calls. Automatic Inbox capture checks produced 1,469 of 1,519 MCP tool audit rows. Four memory proposals were all rejected.
- The controlled pilot shows PIR context improves over model only but does not beat a concise manual brief and uses 70.8 times its context characters. Do not claim productivity savings or answer-quality superiority.
- Architecture review found documentation drift in reranker defaults, retrieval metrics, and MCP future work. ADR 0007 records admin scope for restricted reads; documentation changes are in pull request 5 for owner review.

## Next milestone

The 24-week core path deliverables are complete. The optional FDE extension starts only with a real external user and a measured workflow baseline. Otherwise continue evaluation-driven maintenance with section-aware Work log context projection as the main quality-cost experiment and reduce automatic Inbox audit noise.

## Work log

### 2026-12-19 — Complete Sprint 6 architecture review and case study

- Goal. Finish the 24-week core learning path with an architecture and decision review, pilot evidence, an English case study, a five-minute demo, and a non-technical one-page summary.
- Actions.
  - Fast-forwarded local main to merged pull request 4 at 2c125ed, ran 88 passing tests, and validated 23 vault records. The merge was documentation only, so no LaunchAgent restart was required.
  - Created linked worktree /Users/ahmad/Projects/.worktrees/pir-sprint-6 on branch learning/sprint-6 with isolated database and vault paths.
  - Reviewed architecture, retrieval, evaluation, and MCP documents and found stale reranker defaults, historical metrics presented as current, and outdated future-work items.
  - Added ADR 0007 for admin-scoped restricted reads, updated the architecture ADR index, corrected retrieval and evaluation docs, and opened documentation pull request 5 at e21e7f3 without merging.
  - Audited live PIR use read-only and produced pilot_analysis.json covering 11 active days and controlled before-and-after benchmarks.
  - Wrote reports/sprint-06-case-study.md, reports/sprint-06-demo.md, and reports/sprint-06-one-page-summary.md, and verified the live demo health and retrieval commands.
  - Committed learning evidence and progress updates as 82af10c.
- Decisions.
  - Treat Sprint 6 as complete with a documented pilot substitution. No prospective two-week external user trial was run; the retrospective 11-day usage audit plus controlled benchmarks replace it and the limitation is stated repeatedly.
  - Do not claim PIR beats a concise manual brief or saves measured time. The case study records both the improvement over no context and the failure to beat the brief.
  - Keep PIR as an evaluation-driven personal laboratory. The next quality-cost experiment is section-aware Work log context projection against the same manual-brief benchmark.
  - Do not start the optional FDE extension until a real external user and measured workflow baseline exist.
  - Keep pull request 5 open for owner review and do not merge it without explicit approval.
- Evidence.
  - Live audit snapshot at 2026-12-19 05:01 UTC covered 11 active days, 23 records, 6 project records, 33 work log appends, 4 rejected memory candidates, 50 deliberate agent MCP calls, and 1,469 automatic Inbox capture rows.
  - Controlled answer evaluation means were model only 23.50, manual brief 30.81, and PIR context 30.25 of 35. PIR context improved over no context by 19.3 points of 35 but used 70.8 times the brief context characters.
  - Sprint 5 reliability evidence remained valid at in-process p95 0.964 ms, HTTP p95 2.215 ms, and restore rebuild 198.96 ms with identical results.
  - Architecture documentation commit e21e7f3 is in https://github.com/hiiamanop/personal-intelligence/pull/5 and the worktree base passes 88 tests.
  - Learning repository commit 82af10c contains the case study, demo, one-page summary, pilot analysis, and updated progress documents.
- Next. Review and merge pull request 5 when ready. If a real external user is available, begin the optional FDE extension. Otherwise run the next measured section-aware context projection experiment and compare it with the manual brief.

### 2026-12-19 — Complete Sprint 5 reliability measurements and restore drill

- Goal. Measure retrieval latency and context size on an isolated baseline, verify index restore from the vault, review operational failure modes, document missing procedures, and update learning progress.
- Actions.
  - Fast-forwarded local main to merged pull request 3 at 8caf706, ran 88 passing tests, validated 23 vault records, and restarted the LaunchAgent with healthy service status.
  - Created linked worktree /Users/ahmad/Projects/.worktrees/pir-sprint-5 on branch learning/sprint-5 with isolated database and vault paths.
  - Measured 3,000 in-process reranked retrieval samples and 300 HTTP samples on 30 golden tasks after warmup.
  - Measured English reranked context distribution by task and record and recorded the heavy-tailed result.
  - Ran a restore drill from a copied vault into an empty database with PIR_VAULT_PATH and PIR_DB_PATH and compared all three evaluation configurations against baseline.
  - Reviewed live health, logs, audit row counts, and database size, and mapped seven failure modes with operator actions.
  - Updated docs/OPERATIONS.md in the worktree with reliability baseline, restore drill, Git permission repair, failure modes, and manual log and audit retention.
  - Committed documentation cd3e9bc, pushed learning/sprint-5, opened pull request 4 without merging, and recorded evidence as bf79197.
- Decisions.
  - Accept the local reliability target of HTTP retrieval p95 at or below 10 ms on the measured setup, with healthy status, running watcher, and zero index errors.
  - Do not add continuous metrics infrastructure yet because no sustained production failure was measured; keep snapshot health, logs, and audit as current observability.
  - Document manual log rotation and audit growth review and correct the unsupported automatic rotation claim.
  - Require chmod 700 on vault/07-Memory/restricted and chmod 600 on its files after a fresh Git archive restore.
  - Keep pull request 4 open for owner review and do not merge it without explicit approval.
- Evidence.
  - In-process retrieval p50 0.811 ms, p95 0.964 ms, p99 1.158 ms over 3,000 samples. HTTP p50 1.820 ms, p95 2.215 ms, p99 5.475 ms over 300 samples.
  - English reranked context mean 16,138.2 characters, median 7,729, maximum 63,852. Project-pir and project-ai-engineering-journey contributed 26.38 and 24.75 percent of context characters.
  - Restore drill indexed 23 files with zero errors in 198.96 ms, doctor exited 0, and all metrics and per-task results matched baseline for three evaluation configurations.
  - Fresh git archive checkout produced restricted directory mode 0755 and README mode 0644. Documentation now specifies chmod 700 and chmod 600.
  - Live service remained healthy with 23 records and zero index errors. Out log had 6,539 200 responses, 26 404, 2 401, and 1 400 with no 5xx. Audit log had 1,563 rows at review.
  - Pull request https://github.com/hiiamanop/personal-intelligence/pull/4 is open at commit cd3e9bc. Learning evidence commit is bf79197.
- Next. Review and merge pull request 4 when ready. Start Sprint 6 with an architecture review, a measured usage pilot, an English case study, a five-minute demo, and a one-page non-technical summary.

### 2026-12-19 — Complete Sprint 4 security audit and update progress

- Goal. Audit PIR security and memory boundaries with at least 10 adversarial cases, fix real gaps with tests, record residual risks, and update the learning progress for Sprint 4.
- Actions.
  - Fast-forwarded local main to the merged Sprint 3 pull request 2 at e915d6a, ran 78 passing tests, validated the vault, and restarted the LaunchAgent with healthy 23-record service status.
  - Created linked worktree /Users/ahmad/Projects/.worktrees/pir-sprint-4 on branch learning/sprint-4 with isolated database and vault paths.
  - Read security, MCP, memory lifecycle, evidence, memory, capture, auth, API, and MCP code and built 15 adversarial cases.
  - Wrote failing tests first, then fixed admin scope enforcement for restricted retrieval and candidates, symlink-safe Inbox scanning, auth and capture path auditing, empty feedback validation, and malformed URL validation.
  - Verified 88 passing tests and server compileall, checked residual risks, and updated PIR security, MCP, and memory lifecycle documentation in the branch.
  - Committed code 9f23a15, pushed learning/sprint-4, and opened pull request 3 without merging.
  - Wrote reports/sprint-04-security.md and adversarial_cases.json, updated PROGRESS.md, README.md, and TIMELINE.md, and committed learning evidence as 92e47fa.
- Decisions.
  - Require admin scope for restricted indexed records and restricted memory candidates or history. Default read/write tokens cannot opt in.
  - Reject explicit symlinks in capture and skip symlink or out-of-vault candidates during Inbox scans.
  - Audit authentication success and failure, denied HTTP restricted access, and rejected capture paths without logging tokens or record bodies.
  - Keep pull request 3 open for owner review and do not merge it without explicit approval.
  - Track DNS rebinding, unbounded fetched response size, and direct MCP pre-dispatch denial audit coverage as residual risks.
- Evidence.
  - Sprint 4 branch commit 9f23a15 is at https://github.com/hiiamanop/personal-intelligence/pull/3 and is open.
  - Branch test suite passes with 88 tests, up from 78, and server compileall succeeds.
  - 15 adversarial cases are recorded in reports/evaluations/2026-12-19/sprint-4/adversarial_cases.json.
  - Closed gaps cover non-admin restricted access, symlink escape and crash, missing auth and capture path audits, whitespace feedback 500, and malformed URL ValueError.
  - OpenCode remains verified through the stdio bridge and MCP client tests. Claude Code and Codex were not installed.
  - Learning repository commit 92e47fa recorded the Sprint 4 report, matrix, and updated progress documents.
  - Live service remains healthy on the merged pull request 2 application code with 23 indexed records and zero index errors.
- Next. Review and merge pull request 3 when ready, then update main, run tests, and restart the LaunchAgent. Start Sprint 5 with latency measurements, a restore drill, and a reliability report.

### 2026-12-19 — Complete Sprint 3 context budget and answer evaluation

- Goal. Complete Sprint 3 by measuring PIR context composition, testing one reranker context-control hypothesis, running an eight-task answer evaluation with manual scoring, and documenting LLM context budget rules.
- Actions.
  - Created linked worktree /Users/ahmad/Projects/.worktrees/pir-sprint-3 on branch learning/sprint-3 from clean main revision 44e130c with isolated database path.
  - Captured before retrieval metrics and measured context contribution by record, task, section, and Work log share.
  - Wrote and ran a failing regression test first for the reranker domain-weight case, then changed domain_weight from 1.2 to 0.4 and verified 78 passing tests.
  - Recorded before and after English and Indonesian retrieval evaluations and a domain-weight sweep.
  - Created 8 answer tasks, ran 3 configurations with 2 repetitions each for 48 non-empty responses using an isolated tool-denied model agent, and completed manual rubric scoring.
  - Wrote reports/sprint-03-context-and-answer-eval.md and reports/sprint-03-llm-context-note.md, and added labs/tiny_transformer.py with passing causal mask, context window, and normalization checks.
  - Committed learning evidence as 152e5d6 and updated PROGRESS.md, README.md, TIMELINE.md, and the PIR project record.
  - Committed branch code d4e90d4, pushed learning/sprint-3, and opened pull request 2 without merging.
- Decisions.
  - Accept domain_weight 0.4 on the branch because all ranking metrics are unchanged and English average context falls 4.7 percent.
  - Do not claim PIR context improves answer quality over a manual brief. PIR context scored 30.25 of 35, manual brief 30.81, and model-only 23.50.
  - Treat Work log sections as the main context-budget follow-up and design a section-aware context projection before changing defaults.
  - Keep answer evaluation evidence in the learning repository and add no model provider dependency to the PIR core.
  - Keep pull request 2 open for owner review and do not merge it without explicit approval.
- Evidence.
  - English reranked metrics before and after are hit rate 0.95, recall@5 0.90, precision@5 0.24, and MRR 0.85. Average context falls from 14,560.80 to 13,881.45 characters. Indonesian average context falls from 13,808.70 to 13,780.50 with all metrics unchanged.
  - Three project records supplied 51.4 percent of reranked English context. Work log shares were 78.9 percent for project-pir, 80.1 percent for project-ai-engineering-journey, and 90.5 percent for project-markisha.
  - The 8-task answer evaluation scored model-only 23.50 out of 35, manual brief 30.81, and PIR context 30.25. Mean context was 0, 564.25, and 39,935.12 characters. Mean input tokens were 412.9, 517.8, and 11,300.2.
  - The branch has 78 passing tests and pull request https://github.com/hiiamanop/personal-intelligence/pull/2 is open and mergeable at commit d4e90d4.
  - The live PIR service remains on main revision 0a1b1d9 with 23 indexed records and zero index errors.
  - Learning commit 152e5d6 contains the reports, context analysis, retrieval results, answer tasks, raw model outputs, manual scores, and tiny transformer lab.
- Next. Review and merge pull request 2 when ready, then update main, run tests, and restart the LaunchAgent. Start Sprint 4 security and memory-integrity work after the context-control decision is settled.

### 2026-12-19 — Keep progress snapshot independent of vault log commits

- Goal. Prevent the learning progress board from going stale whenever PIR vault work log commits advance main.
- Actions.
  - Replaced the transient PIR main commit hash in PROGRESS.md with a stable description of the live application code and included vault work logs.
  - Committed the update to the learning repository as 6305a8d.
- Decisions.
  - Record the live application code revision in PROGRESS.md but do not record transient vault log commit hashes that change whenever a work log is appended.
- Evidence.
  - Learning repository commit 6305a8d updated one line in PROGRESS.md and the working tree is clean.
  - PROGRESS.md still records live application code revision 0a1b1d9, service version 0.12.0, 23 records, and 77 passing tests.
- Next. Start Sprint 3 in a new linked PIR worktree on a separate branch and open a pull request for review.

### 2026-12-19 — Add progress board and worktree PR workflow guidance

- Goal. Publish the completed PIR work, create an at-a-glance progress document for the AI engineering journey, and record the new worktree branch and pull request workflow.
- Actions.
  - Pushed PIR main commits from e58a325 to 547081e on origin/main.
  - Created PROGRESS.md with sprint status, outcomes, current PIR metrics, evidence index, and workflow.
  - Updated README.md and TIMELINE.md to link the progress board and require isolated worktree branches plus pull requests for PIR changes.
  - Committed the learning repository documentation as a9c57ba.
- Decisions.
  - Track overall learning status in PROGRESS.md and update it in every sprint closing ritual.
  - Use a linked PIR worktree, a separate branch, and a pull request for every PIR worktree change. Do not merge without explicit owner approval.
  - Keep the learning repository local for now because it has no configured remote.
- Evidence.
  - origin/main is at 547081e after a successful push.
  - PROGRESS.md records 2 of 6 core sprints complete and the Sprint 2 PIR metrics.
  - Learning repository commit a9c57ba added PROGRESS.md and updated README.md and TIMELINE.md.
  - Worktree workflow policy change is in PIR pull request https://github.com/hiiamanop/personal-intelligence/pull/1.
- Next. Start Sprint 3 in a new linked PIR worktree on a separate branch and open a pull request for review. Begin with context contribution analysis against the 12,672.40-character English reranked baseline.

### 2026-12-19 — Complete Sprint 2 plural normalization experiment

- Goal. Test the Sprint 1 priority hypothesis for ret-003 with conservative English plural normalization, keep only a change that passes quality and context guardrails, and record the result in the learning repository.
- Actions.
  - Captured before baseline on the isolated Sprint 2 worktree database at commit 74391f0.
  - Added failing tests first for ret-003 normalization, protected non-plural s-endings, domain inference, and possessive tokens.
  - Tested a broad implementation that also added singular variants to FTS query tokens.
  - Rejected the broad implementation after English no-rerank average context rose from 9,335.40 to 9,853.55 characters and ret-018 changed through the possessive Ahmad's.
  - Narrowed the change to reranker tokens and domain inference, kept FTS tokens unchanged, and protected possessive raw tokens.
  - Verified 77 passing tests, reran all three evaluations, merged commit 0a1b1d9 fast-forward to main, and restarted the live PIR service.
  - Wrote reports/sprint-02-retrieval.md with before, attempt1, and after results and committed the learning repository evidence as 2f72b1f.
  - Updated README.md, TIMELINE.md, and the PIR project record for Sprint 2 completion and the Sprint 3 milestone.
- Decisions.
  - Keep the narrowed reranking-only change because it passes all quality and context guardrails.
  - Reject FTS plural expansion because the expected ret-003 record was already in the reranker candidate set and FTS expansion caused unrelated context regression.
  - Protect possessive raw tokens and Indonesian bilingual keys from English plural normalization.
  - Deploy commit 0a1b1d9 to main and restart the live PIR service.
- Evidence.
  - Before English reranked metrics were hit rate 0.90, recall 0.85, precision 0.23, MRR 0.8250, and average context 12,677.35 characters.
  - After English reranked metrics are hit rate 0.95, recall 0.90, precision 0.24, MRR 0.8500, and average context 12,672.40 characters.
  - ret-003 moved from absent to rank 2, with recall 1.0, reciprocal rank 0.5, and context 7,682 characters.
  - English no-rerank metrics and context are unchanged. All 10 Indonesian tasks are unchanged.
  - All 77 tests pass and vault validation reports 23 records with no errors.
  - PIR service health after restart reports status ok, 23 records, watcher running, MCP ready, and zero index errors.
  - Learning repository report is at /Users/ahmad/Projects/ai-engineering-journey/reports/sprint-02-retrieval.md with raw results under reports/evaluations/2026-12-19/sprint-2/ and commit 2f72b1f.
- Next. Start Sprint 3 by measuring context contributions after the Sprint 2 change, building a small transformer outside PIR, and preparing the answer-level comparison with the existing rubrics.

### 2026-12-19 — Establish Sprint 1 baseline and failure analysis

- Goal. Complete Sprint 1 by refreshing the PIR retrieval baseline on the current vault, documenting coverage and ranking failures, checking statistical uncertainty, and selecting one testable Sprint 2 hypothesis.
- Actions.
  - Verified PIR health, ran pir doctor, validated the vault, and ran the test suite.
  - Ran English baseline, English reranked, and Indonesian reranked evaluations against the current 23-record index and saved timestamped JSON results in the learning repository.
  - Analyzed all coverage failures and ranking-only misses, including the two complete misses ret-003 and ret-012.
  - Investigated tokenization, inferred domains, expected record contents, and long-record context contributions for the failing cases.
  - Wrote reports/sprint-01-baseline.md with metrics, confidence intervals, failure tables, observations, and the Sprint 2 hypothesis.
  - Updated README.md and TIMELINE.md with the refreshed baseline, Sprint 1 completion, context acceptance guardrail, and revised Sprint 2 instructions.
  - Committed the Sprint 1 evidence and documentation as d789af8.
- Decisions.
  - Accept the 2026-12-19 baseline on 23 indexed records as the current Sprint 1 baseline.
  - Add average context characters to the Sprint 2 acceptance guardrail because the reranker increased average context by 28.84 percent for an MRR gain of 0.0083.
  - Test the ret-003 plural-token normalization hypothesis in Sprint 2 and keep ret-012 out of that experiment.
  - Defer the ret-012 domain-inference issue and the reranker context-bloat redesign to separate later experiments, with context work in Sprint 3.
- Evidence.
  - PIR service 0.12.0 indexed 23 records with zero index errors. Vault validation checked 23 records with no errors. All 71 tests passed in 1.96s.
  - English no-rerank baseline metrics were hit rate 0.90, recall 0.85, precision 0.23, MRR 0.8167, and average context 9,094.75 characters.
  - English reranked metrics were hit rate 0.90, recall 0.85, precision 0.23, MRR 0.825, and average context 11,717.55 characters.
  - Indonesian reranked metrics were hit rate 1.00, recall 0.90, precision 0.22, MRR 0.70, and average context 11,615.20 characters.
  - Sprint 1 report is at /Users/ahmad/Projects/ai-engineering-journey/reports/sprint-01-baseline.md and raw JSON results are under reports/evaluations/2026-12-19/.
  - Learning repository commit d789af8 recorded the report, raw results, refreshed baseline, and updated timeline. Working tree was clean after the commit.
- Next. Start Sprint 2 by confirming the ret-003 root cause with a failing test, then test conservative plural normalization across query tokenization, reranker overlap, and domain inference.

### 2026-12-19 — Create learning workspace and timeline

- Goal. Create a dedicated learning workspace, document the 24-week PIR-based learning timeline, register the project in PIR, and prepare the session to move into the new project directory.
- Actions.
  - Created /Users/ahmad/Projects/ai-engineering-journey and initialized a Git repository on main.
  - Wrote README.md with the project purpose, learning loop, PIR baseline summary, working rules, and start point.
  - Wrote TIMELINE.md with the dated PIR baseline, six four-week sprints, actionable checklists, and optional FDE extension.
  - Created the PIR project record project-ai-engineering-journey and filled its architecture, constraints, decisions, and next milestone.
  - Committed the initial workspace as 28f53d0 Create AI engineering learning roadmap.
- Decisions.
  - Use PIR as the single project spine for the learning path.
  - Run a 24-week core AI engineering path with an optional 12-week forward deployed engineer extension.
  - Refresh the PIR baseline before changing code because the stored Phase 6 metrics predate the current 22-record vault.
- Evidence.
  - Documentation files README.md and TIMELINE.md exist in /Users/ahmad/Projects/ai-engineering-journey.
  - Git commit 28f53d0 created three tracked files and the working tree is clean.
  - PIR health reported 23 indexed records with zero index errors after record creation.
  - Baseline snapshot from read-only runs on 2026-12-19 recorded PIR service 0.12.0 with 22 records, 71 passing tests, English reranked MRR 0.825 and context 11910.35 characters, Indonesian reranked MRR 0.70 and context 11198.1 characters.
- Next. Start Sprint 1 by refreshing the PIR retrieval baseline on the current vault and writing the one-page baseline and failure taxonomy report.
