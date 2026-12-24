---
id: project-pir
title: Personal Intelligence Repository
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: 2026-12-08
updated: '2026-12-24'
last_verified: '2026-12-24'
review_after: null
sensitivity: private
sources:
- PIR master prompt
- conversation:2026-12-08
- commit:0ce386f
- commit:e7e4e76
repo: /Users/ahmad/Projects/personal-intelligence
related:
- identity-ahmad-core
- standard-intellectual-integrity
- standard-engineering-philosophy
- dashboard-personal-overview
tags:
- project
- pir
- architecture
version: 18
---

# Personal Intelligence Repository

## Objective

Build a shared personal intelligence infrastructure for multiple AI agents. It combines a personal knowledge base, an intelligence repository, and a runtime for retrieval, memory, evidence, and permissions.

## Status

Phase 0 is approved. Phases 1 through 6 are complete. The system is in evaluation-driven maintenance.

## Architecture decisions

- Local-first deployment for a single user.
- Markdown plus YAML frontmatter is the source of truth.
- SQLite with FTS5 is a derived index.
- FastAPI owns the core service.
- MCP is a thin adapter.
- One local service starts at login as a macOS LaunchAgent and stays alive.
- Agents connect to the same MCP endpoint. They do not start their own PIR core.
- FTS5 and metadata retrieval come before embeddings.
- The core is provider-independent.

## Phase 0

Phase 0 produced the PRD, architecture, data model, memory lifecycle, retrieval design, evidence research design, Obsidian integration design, MCP integration design, integrations, security model, evaluation strategy, roadmap, operations guide, and five ADRs.

## Phase 1

Phase 1 created the real vault, twelve initial records, templates, YAML validation, the restricted area, and Git history. The vault is the first source of truth for PIR knowledge. The validator reports twelve records with no errors, and the validation tests pass.

## Phase 2

Phase 2 built the FastAPI service, vault watcher, SQLite index, FTS5 retrieval, health endpoint, and LaunchAgent. The service runs on `127.0.0.1:8765`, reports twelve records, and the watcher indexed a live create and delete. The test suite passes.

## Phase 3

Phase 3 added the MCP adapter, the authenticated HTTP endpoint, the stdio bridge, the read-only tool set, audit logging, and OpenCode integration. OpenCode connects through the `pir` local MCP server and can retrieve the profile, records, and context packages.

## Phase 4

Phase 4 added the memory candidate lifecycle, duplicate and conflict detection, confidence capping for agent proposals, local owner approval through the `pir memory` CLI, restricted record handling, memory history, and MCP proposal tools. Agents can propose but cannot approve. Confirmed records are never overwritten automatically.

## Phase 5

Phase 5 added external search, source assessment, safe public fetching, local evidence retrieval, evidence records, citations, and shared MCP research tools. Saved evidence is separated from personal memory and starts as unverified.

## Phase 6

Phase 6 added the evaluation lab, a deterministic reranker, five specialist subagents, writing and reasoning rubrics, a model comparison protocol, an agent compatibility checklist, and advanced dashboards. The reranker improved MRR from 0.875 to 0.90 and reduced context size. Neural semantic retrieval was deferred with the evidence recorded in ADR 0006.

## Phase reports

- `reports/PHASE-1.md` covers the knowledge foundation.
- `reports/PHASE-2.md` covers the core backend.
- `reports/PHASE-3.md` covers the MCP adapter.
- `reports/PHASE-4.md` covers memory intelligence.
- `reports/PHASE-5.md` covers evidence and research.
- `reports/PHASE-6.md` covers advanced intelligence and evaluation.

## Next

No new phase is defined. The system is in evaluation-driven maintenance. Further changes require a measured need and an approved plan.

## Work log

### 2026-12-24 — Connect PIR to Claude Code and add 3D Model project record

- Goal. Make PIR available to Claude Code sessions and record the 3D Model workspace that was missing from Obsidian.
- Actions.
  - Added the PIR stdio MCP server to Claude Code user scope with claude mcp add --scope user --transport stdio pir -- /Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-mcp.
  - Created global Claude Code instructions at ~/.claude/CLAUDE.md covering session-start project context, project record creation, relevant context lookup, append_work_log, memory proposals, and interim-memory mirroring.
  - Allowed the 21 PIR MCP tools in ~/.claude/settings.json so Claude Code can use them without repeated approval prompts.
  - Created project-3d-model at vault/04-Projects/3d-model/project.md for /Users/ahmad/Projects/3d-model, which is not a Git repository so pir project audit did not detect it.
  - Added and mirrored the Claude Code integration knowledge record to 03-Knowledge and the 07-Memory index.
- Decisions.
  - Use the same pir-mcp stdio bridge for Claude Code and OpenCode so both agents share one PIR service.
  - Use global CLAUDE.md plus MCP tools for Claude Code because the pir-always plugin is OpenCode-only.
  - Give 3D Model an explicit project record because it is a non-Git workspace.
- Evidence.
  - claude mcp list reports pir connected; claude mcp get pir shows user scope and the pir-mcp command.
  - PIR project list includes project-3d-model and its attention endpoint returns no issues.
  - scripts/validate_vault.py reports 35 records with no errors; PIR health reports status ok, record_count 35, index_errors 0.
- Next. Restart or reload existing Claude Code sessions so they load the pir MCP server and global CLAUDE.md; future sessions can call PIR directly.

### 2026-12-22 — Mirror interim memory notes into the Obsidian vault and backfill missing project records

- Goal. Ensure all interim memory notes are visible in the Obsidian vault and every Git repository under ~/Projects has a PIR project record.
- Actions.
  - Added the new session-start feedback record to 06-Feedback and the GitHub and Google Workspace integration notes to 03-Knowledge with valid PIR frontmatter.
  - Recorded working-notes as a 07-Memory memory record and added a 07-Memory README index linking memory records across domains.
  - Created missing project records for Telaah 360, KAWAL, Kawal Dashboard, and OpenDesign with repository paths and descriptions from their README files.
  - Verified the vault has 32 valid records with zero validation or index errors and the PIR watcher indexed every new record.
- Decisions.
  - Keep memory records in their proper PIR domain folders instead of duplicating every note into 07-Memory.
  - Map integration notes to 03-Knowledge with record_type knowledge because integration is not a valid PIR record type.
  - Use existing vault records for interim profile, preferences, initial feedback, and project note content that was already migrated.
- Evidence.
  - scripts/validate_vault.py reports 32 records checked and no errors.
  - pir project audit --root ~/Projects reports 10 repositories, 10 recorded, and no missing records.
  - PIR health reports status ok, record_count 32, index_errors 0, watcher_running true.
- Next. Follow the session-start project record check and keep new memory notes mirrored to the PIR vault.

### 2026-12-19 — Document restricted-read ADR and case study evidence

- Goal. Close the core learning architecture review by recording the admin scope decision, correcting stale architecture and evaluation documentation, and preserving the pilot evidence.
- Actions.
  - Pulled merged Operations documentation from pull request 4 at 2c125ed, ran 88 passing tests, and validated 23 records. No service code changed.
  - Created isolated worktree /Users/ahmad/Projects/.worktrees/pir-sprint-6 on branch learning/sprint-6.
  - Added docs/ADR/0007-admin-scope-for-restricted-reads.md documenting the owner-only restricted read decision from Sprint 4.
  - Updated docs/ARCHITECTURE.md to list ADRs 0005 through 0007 and describe the enabled reranker with domain weight 0.4.
  - Updated README.md, docs/EVALUATION.md, and docs/RETRIEVAL_DESIGN.md to label stored metrics as historical vault-state-dependent snapshots and require dated rerun context.
  - Updated docs/MCP_INTEGRATION.md future work to remove stale Phase 6 items and distinguish restricted-read admin gating from deferred remote administration.
  - Committed documentation e21e7f3, pushed learning/sprint-6, and opened pull request 5 without merging.
- Decisions.
  - Record the restricted-read authorization model formally in ADR 0007. Admin scope gates restricted indexed records, pending candidates, and memory history; agent approval remains unavailable.
  - Do not present stored retrieval numbers as current because growing project work logs change both quality and context size.
  - Keep documentation pull request 5 open for owner review and do not merge it without explicit approval.
- Evidence.
  - README.md, docs/ARCHITECTURE.md, docs/EVALUATION.md, docs/RETRIEVAL_DESIGN.md, and docs/MCP_INTEGRATION.md changed together with new ADR 0007 in commit e21e7f3.
  - The worktree passes 88 tests and vault validation checks 23 records with no errors.
  - Pull request https://github.com/hiiamanop/personal-intelligence/pull/5 is open for review.
  - The retrospective adoption audit found 50 deliberate agent MCP calls among 1,519 MCP tool rows because 1,469 were automatic Inbox capture checks, and all 4 memory proposals were rejected.
  - Learning evidence is committed as 82af10c in /Users/ahmad/Projects/ai-engineering-journey.
- Next. Review pull request 5 when ready. Do not start a new phase without a measured need. Next operational or quality work would be section-aware context projection and reducing automatic Inbox audit noise.

### 2026-12-19 — Document reliability baseline and restore procedures

- Goal. Verify PIR reliability and restore behavior, review operational failure modes, and record the missing procedures and manual retention model.
- Actions.
  - Pulled merged security hardening at 8caf706, ran 88 tests, validated the vault, and restarted the LaunchAgent with 23 records and zero index errors.
  - Created isolated worktree /Users/ahmad/Projects/.worktrees/pir-sprint-5 on branch learning/sprint-5.
  - Benchmarked in-process and ephemeral HTTP retrieval on 30 golden tasks and measured per-task context size.
  - Ran a restore drill from a copied vault into an empty isolated database and compared all retrieval results with baseline.
  - Reviewed live health, logs, audit_log counts, database size, and launchd log paths.
  - Updated docs/OPERATIONS.md with the reliability baseline, local target, restore drill, Git permission repair, seven failure modes, manual log retention, and corrected rotation wording.
  - Committed documentation cd3e9bc, pushed learning/sprint-5, and opened pull request 4 without merging.
- Decisions.
  - Set an initial local reliability target of HTTP retrieval p95 at or below 10 ms on the measured Apple M1 Pro 23-record baseline.
  - Keep observability as health snapshots, logs, and audit rows until a sustained failure justifies metrics infrastructure.
  - Accept that launchd logs and audit rows need manual retention. Document review, archive, and restart handling rather than claim automatic rotation.
  - Require permission repair after a fresh Git restore and keep temporary restore work isolated from the live database.
- Evidence.
  - In-process p95 0.964 ms and HTTP p95 2.215 ms. English reranked context average 16,138.2 characters with median 7,729 and maximum 63,852.
  - Restore rebuilt 23 records in 198.96 ms into a 438,272-byte database and reproduced every baseline metric and per-task result.
  - Fresh git archive restored restricted directory at 0755 and README at 0644, requiring chmod 700 and chmod 600.
  - Live logs showed no 5xx responses in 6,568 request lines. Audit log had 1,563 rows and the live database was about 888 KB. launchd has no automatic log rotation configured.
  - Pull request https://github.com/hiiamanop/personal-intelligence/pull/4 is open at commit cd3e9bc with documentation only. The worktree base passes 88 tests.
  - Learning evidence is committed as bf79197 in /Users/ahmad/Projects/ai-engineering-journey.
- Next. Review and merge pull request 4 when ready. Continue with Sprint 6 architecture, adoption, and case study work.

### 2026-12-19 — Harden restricted access and security audit boundaries

- Goal. Audit PIR security and memory boundaries, fix measured gaps with tests, and document remaining risk before starting reliability work.
- Actions.
  - Pulled merged context-control changes at e915d6a, ran 78 tests, and restarted the LaunchAgent with 23 records and zero index errors.
  - Created isolated worktree /Users/ahmad/Projects/.worktrees/pir-sprint-4 on branch learning/sprint-4.
  - Enforced admin scope for include_restricted and restricted memory candidates or history in HTTP API and MCP adapters.
  - Added symlink-safe Inbox scanning, explicit symlink and path escape rejection, and capture_path_rejected auditing.
  - Added auth_succeeded and auth_failed audit events with path and method only, plus restricted HTTP denial auditing.
  - Validated empty or short feedback safely and converted malformed URL and port errors to EvidenceValidationError.
  - Updated docs/SECURITY.md, docs/MCP_INTEGRATION.md, and docs/MEMORY_LIFECYCLE.md, committed 9f23a15, pushed learning/sprint-4, and opened pull request 3 without merging.
- Decisions.
  - Restricted indexed records and restricted pending candidates or history require admin scope.
  - Explicit symlinks and path traversal in capture are rejected and audited; automatic Inbox scans skip escaping symlinks.
  - Authentication and restricted access denials are audited without tokens or full record bodies.
  - Do not merge pull request 3 without owner review. Do not add dependencies or migrate storage for these fixes.
  - Leave DNS rebinding, unbounded response body loading, and direct MCP denial persistence as documented residual risks.
- Evidence.
  - The branch passes 88 tests and server compileall.
  - Pull request https://github.com/hiiamanop/personal-intelligence/pull/3 is open at commit 9f23a15.
  - New tests cover auth audit events, restricted admin gates across API and MCP, restricted candidate and history filtering, inbox symlink escape, clean MCP capture errors, malformed URLs, redirect SSRF, feedback validation, and audit body exclusion.
  - A post-change retrieval check kept English reranked hit rate 0.95, recall@5 0.90, precision@5 0.24, and MRR 0.85 and Indonesian metrics 1.00, 0.90, 0.22, 0.70.
  - Learning report is at /Users/ahmad/Projects/ai-engineering-journey/reports/sprint-04-security.md with learning commit 92e47fa.
- Next. Review and merge pull request 3 when approved, then run tests and restart the LaunchAgent. The next planned work is Sprint 5 reliability, observability, and cost.

### 2026-12-19 — Improve context budget control and evaluate answer quality

- Goal. Reduce unnecessary reranked context using measured evidence and evaluate whether PIR context improves answer quality over model-only and manual-brief baselines.
- Actions.
  - Created isolated worktree /Users/ahmad/Projects/.worktrees/pir-sprint-3 on branch learning/sprint-3 from main revision 44e130c.
  - Measured context composition and found three project records at 51.4 percent of reranked English context, with Work log sections at 78.9 to 90.5 percent of those record bodies.
  - Added a failing reranker regression test, then changed the default domain_weight from 1.2 to 0.4 in server/ranking.py.
  - Ran all 78 tests and before and after English and Indonesian retrieval evaluations.
  - Produced 48 answer-level outputs for 8 tasks, 3 configurations, and 2 repetitions and scored them against PIR reasoning and writing rubrics without adding a model provider to the PIR core.
  - Committed branch change d4e90d4, pushed learning/sprint-3, and opened pull request 2 for owner review.
- Decisions.
  - Accept domain_weight 0.4 on the branch because English context falls 4.7 percent while hit rate, recall, precision, and MRR are unchanged.
  - Keep full Markdown records and Work log sections as source-of-truth data. Do not truncate content in this PR.
  - Do not claim PIR context beats a manual brief. Evaluate section-aware context projection next against the same rubric and brief baseline.
  - Keep the change out of main until pull request 2 is approved by the owner.
- Evidence.
  - Before context control, English reranked average context was 14,560.80 characters. After the branch change it is 13,881.45. Indonesian average context fell from 13,808.70 to 13,780.50. All ranking metrics are unchanged.
  - English no-rerank metrics and context are unchanged at hit rate 0.90, recall@5 0.85, precision@5 0.23, MRR 0.8125, and 10,381.85 characters.
  - Context analysis found project-pir at 22.0 percent, project-ai-engineering-journey at 17.0 percent, and project-markisha at 12.5 percent of reranked English context.
  - Answer evaluation means were model-only 23.50, manual brief 30.81, and PIR context 30.25 out of 35. Mean context characters were 0, 564.25, and 39,935.12.
  - Branch tests pass with 78 tests. Pull request https://github.com/hiiamanop/personal-intelligence/pull/2 is open and mergeable at commit d4e90d4.
  - Learning evidence is committed as 152e5d6 in /Users/ahmad/Projects/ai-engineering-journey.
- Next. Review and merge pull request 2 when approved, then run tests and restart the LaunchAgent. Next measured work is section-aware Work log projection or Sprint 4 security hardening.

### 2026-12-19 — Document worktree and PR workflow and publish pending work

- Goal. Publish pending PIR main commits and document the new worktree branch and pull request process without merging directly to main.
- Actions.
  - Pushed main from e58a325 to 547081e on origin/main.
  - Created linked worktree /Users/ahmad/Projects/.worktrees/pir-pr-workflow on branch docs/pr-workflow.
  - Updated AGENTS.md and docs/OPERATIONS.md in that worktree to require a separate branch, push, and pull request for worktree changes.
  - Committed the documentation change as ad5b527, pushed branch docs/pr-workflow, and opened pull request 1.
  - Left the pull request open for owner review instead of merging directly.
- Decisions.
  - Worktree changes to code, tests, evaluation harness, or repository documentation use a separate branch and a pull request.
  - Do not merge a pull request without explicit owner approval.
  - The primary main worktree remains the home of the LaunchAgent and routine vault records written by the running service.
- Evidence.
  - Pull request https://github.com/hiiamanop/personal-intelligence/pull/1 is open and mergeable with commit ad5b527 on branch docs/pr-workflow.
  - Primary main remains clean at 547081e and is synced with origin/main.
  - The documentation rule is recorded in the pull request for review before it becomes active on main.
- Next. Review and merge pull request 1 when ready. Start the next PIR experiment in a new worktree branch and open another pull request rather than merging directly.

### 2026-12-19 — Improve reranking with conservative plural normalization

- Goal. Fix the ret-003 retrieval miss by adding conservative English plural variants to reranker tokens and domain inference without regressing quality or context.
- Actions.
  - Implemented singular_variant and plural_variants in server/query_expansion.py with protected endings, non-plural exceptions, and bilingual-key protection.
  - Updated server/ranking.py to add plural variants to tokens used by reranker overlap and domain inference, excluding raw possessive tokens.
  - Added regression and unit tests in tests/test_query_expansion.py and tests/test_ranking.py, increasing the suite from 71 to 77 passing tests.
  - Ran the full English baseline, English reranked, and Indonesian reranked evaluations before and after each implementation attempt.
  - Merged commit 0a1b1d9 fast-forward to main and restarted the LaunchAgent service.
- Decisions.
  - Keep plural normalization in reranker tokens and domain inference only. FTS tokenization remains unchanged.
  - Reject FTS plural expansion because it increased English no-rerank average context by 518.15 characters and caused unrelated task changes.
  - Skip ies forms and non-plural s endings, and preserve Indonesian bilingual source keys and possessive apostrophe tokens.
- Evidence.
  - English reranked hit rate improved from 0.90 to 0.95, recall@5 from 0.85 to 0.90, precision@5 from 0.23 to 0.24, and MRR from 0.8250 to 0.8500.
  - English reranked average context fell from 12,677.35 to 12,672.40 characters.
  - Only ret-003 changed in the English reranked results. English no-rerank and Indonesian results are unchanged.
  - All 77 tests pass, the vault validates 23 records with no errors, and service health after restart reports zero index errors.
  - Learning evidence is committed as 2f72b1f in /Users/ahmad/Projects/ai-engineering-journey with report reports/sprint-02-retrieval.md.
- Next. Keep the change live and return to evaluation-driven maintenance. The next learning sprint will measure context contributions and answer-level quality before considering broader retrieval or reranker changes.

### 2026-12-19 — Reconcile vault working tree before Sprint 2

- Goal. Clean the PIR repository working tree by relocating unrelated thesis drafts and committing legitimate vault records before starting Sprint 2 experiments.
- Actions.
  - Moved nine WordCraft thesis draft files dated 2026-12-10 from the PIR repository root to /Users/ahmad/Documents/Kuliah/Tesis/WordCraft-2026-12-10 without deleting them.
  - Verified file hashes after the move matched the original hashes.
  - Reviewed the pending Markisha work logs, the AI Engineering Journey project record, and the generated dashboards.
  - Validated the vault with 23 records and no errors, ran 71 passing tests, and checked git diff for whitespace errors.
  - Committed the reconciled records and dashboards as ba6b75d Reconcile vault records and add AI Engineering Journey.
- Decisions.
  - Keep WordCraft thesis drafts outside the PIR repository in the Documents thesis archive because they are unrelated to PIR and later thesis revisions already exist.
  - Commit the Markisha logs, new AI Engineering Journey record, and generated dashboards together so cross-referenced records stay consistent in the same commit.
- Evidence.
  - All nine thesis files were preserved under /Users/ahmad/Documents/Kuliah/Tesis/WordCraft-2026-12-10 with unchanged SHA-256 hashes.
  - Vault validation checked 23 records with no errors and 71 tests passed before the commit.
  - Commit ba6b75d recorded 328 insertions and 12 deletions across the Markisha record, inbox dashboard, project register, and AI Engineering Journey record.
  - Working tree status was clean immediately after commit ba6b75d.
- Next. Create the isolated Sprint 2 worktree from the clean PIR history and run the ret-003 plural-normalization experiment with a separate database.

### 2026-12-10 — Automatic inbox capture

- Goal. Run inbox capture automatically on PIR startup and new OpenCode sessions without moving active notes.
- Actions.
  - Added automatic capture to the PIR service startup and the OpenCode plugin session bootstrap.
  - Added minimum-age skipping and current-day daily note skipping.
  - Defaulted older daily notes to 07-Memory memory records.
  - Added plugin options and service settings for automatic capture.
  - Added tests for recent-note and daily-note skipping.
- Decisions.
  - Skip notes modified within 60 seconds.
  - Keep today's daily note in Inbox/Daily.
  - Attribute plugin automatic captures to the agent in the audit log.
- Evidence.
  - 71 tests passed.
  - A temporary service auto-captured a stable note on startup and logged auto-captured 1 inbox notes.
  - The OpenCode plugin auto-captured a stable note on session creation and logged PIR auto-captured 1 notes.
  - Today's daily note stayed in Inbox/Daily during both checks.
  - Health reports version 0.12.0, 22 records, and index_errors at zero.
  - Commit d93eae0 is pushed to main.
- Next. Use Inbox normally. Auto-capture handles stable notes, and manual capture remains for active notes.

### 2026-12-10 — Obsidian inbox capture

- Goal. Turn free-form Obsidian notes into valid PIR records and make indexing gaps visible.
- Actions.
  - Added vault/Inbox, pir capture note, pir capture all, and pir capture status.
  - Added capture_note, capture_inbox, and capture_status MCP tools plus HTTP routes.
  - Added the generated inbox dashboard, last-sync error storage, health fields, and periodic reconciliation.
  - Configured native Obsidian Templates and Daily Notes, and added dynamic templates.
  - Added the capture spec, tests, and maintenance report.
- Decisions.
  - Keep Inbox outside the index until capture.
  - Treat user-authored notes as unverified and pending.
  - Default to knowledge records and allow overrides.
  - Write the destination before removing the source.
- Evidence.
  - 69 tests passed.
  - 22 records validated with no errors.
  - The service runs version 0.11.0 with index_errors at zero and last_sync_at set.
  - A temporary note was detected by the plugin as PIR inbox 1 notes waiting for capture.
  - Commit bec1e39 is pushed to main.
- Next. Use Inbox for free-form notes and capture them regularly.

### 2026-12-10 — Watcher atomic replace fix

- Goal. Keep project records indexed when an atomic replace emits a delete event.
- Actions.
  - Updated the watcher to re-index a live Markdown file instead of deleting its record.
  - Added a watcher test for a delete event that arrives for an existing file.
- Evidence.
  - 58 tests passed.
  - The test covers the delete event for a live file.
  - The service restarted at version 0.10.0 with 21 records.
- Next. Monitor the record count after atomic writes.

### 2026-12-10 — Capture detection and session cleanup

- Goal. Stop capture reminders after the PIR tool call and remove the blank verification sessions.
- Actions.
  - Updated the plugin to read the full session context when the hook messages do not show a tool call, then cache the captured state.
  - Deleted four blank test sessions created during verification.
- Decisions.
  - Detect the actual append_work_log tool call, not a prose mention.
- Evidence.
  - The plugin log shows PIR capture detected and no further capture reminders.
  - The session list no longer contains the test sessions.
  - 57 tests passed.
  - Commit b885fc5 is pushed to main.
- Next. Use the automatic session bootstrap normally.

### 2026-12-10 — Automatic session bootstrap

- Goal. Make PIR context and capture reminders start automatically in OpenCode.
- Actions.
  - Added the project attention endpoint and the pir project attention CLI command.
  - Updated the pir-always plugin to check health on load, subscribe to session creation, and inject a session block.
  - Added a capture reminder that stops after an append_work_log tool call.
  - Updated AGENTS.md and the documentation.
- Decisions.
  - Keep work log content agent-written because the summary needs judgment.
  - Match projects by repository path, not session title.
- Evidence.
  - 57 tests passed.
  - The plugin log showed startup version 0.10.0, session bootstrap, session block injection, and the capture reminder.
  - A test session at the project location produced one bootstrap after the location filter.
  - Commit dd23816 is pushed to main.
- Next. Use OpenCode normally. New sessions in a recorded project get the project context automatically, and the agent writes the work log at the end.

### 2026-12-10 — Repository published

- Goal. Publish the work log capture layer and record the verification result.
- Actions.
  - Committed the feature, documentation, tests, and backfill as 55b2ab3.
  - Pushed main to the private GitHub repository.
  - Restarted the service at version 0.9.0.
- Evidence.
  - The test suite passed with 55 tests.
  - The service reports 21 records, the watcher running, and MCP ready.
  - pir project audit reports no missing repositories and no incomplete records.
- Next. Use append_work_log at the end of every project session.

### 2026-12-10 — Work log capture

- Goal. Make project records capture what actually happened in a session.
- Actions.
  - Added append_work_log to the project service, CLI, MCP tools, and API.
  - Added a generated project register and incomplete-record reporting to the project audit.
  - Backfilled the PIR, Telaah, II5022, AI Style Audit, and Markisha records.
- Decisions.
  - Keep the work log inside the project record so the record stays the single source of truth.
  - Store structured summaries, not raw chat.
  - Generate the project register from the vault instead of maintaining a manual list.
- Evidence.
  - The test suite passed with 54 tests.
  - scripts/validate_vault.py reported 21 records checked with no errors.
  - pir project audit reported no missing repositories and no incomplete records.
  - pir index rebuilt 21 records with no errors.
  - The service restarted at version 0.9.0.
- Next. Use the log at the end of every project session.

### 2026-12-09 — Workflow hardening

- Goal. Make memory review, project coverage, and Indonesian retrieval usable in daily work.
- Actions.
  - Added the interactive pir memory review CLI and a pending summary in the OpenCode plugin.
  - Added pir project list, pir project audit, the repo field, and automatic project register refresh.
  - Added a 10-task Indonesian retrieval set and recorded the baseline.
  - Pushed the repository to GitHub as a private repository.
- Decisions.
  - Defer a local embedding model because the measured gap is ranking precision and context size.
  - Keep project coverage explicit through the audit instead of scanning every directory.
- Evidence.
  - 48 tests passed.
  - The project audit reports every Git repository under ~/Projects as recorded.
  - Indonesian retrieval reached hit rate 1.00, recall 0.90, precision 0.22, and MRR 0.75.
- Next. Use the audit and memory review in normal project work.
