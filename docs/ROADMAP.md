# Roadmap

## Principles

Build PIR incrementally. Each phase has a concrete deliverable, acceptance criteria, and a gate. Do not start the next phase because the previous one feels finished. Start it because the acceptance criteria are met.

The order can change if research identifies a better dependency structure. Record the reason in an ADR.

## Phase 0. Discovery and architecture

Deliverables

- Product requirements.
- System architecture.
- Repository structure.
- Data model.
- Knowledge taxonomy.
- Memory lifecycle.
- Retrieval design.
- Evidence research design.
- MCP integration design.
- Obsidian integration design.
- Security model.
- Evaluation strategy.
- Roadmap.
- ADRs.

Acceptance criteria

- The documents are internally consistent.
- The architecture respects the source-of-truth and local-first decisions.
- The security boundaries are explicit.
- The evaluation plan can distinguish model quality from context quality.
- Ahmad approves the architecture.

## Phase 1. Knowledge foundation

Deliverables

- Vault structure with real initial records.
- Markdown record format and templates.
- YAML validation.
- Git versioning.
- Initial Obsidian vault.
- Restricted area with correct permissions.

Acceptance criteria

- Records validate against the schema.
- Obsidian can open and edit the vault.
- Git history is clean.
- No secrets are present.
- The initial records are real, not placeholder content.

Status: complete. Twelve records validate with no errors, the restricted directory is owner-only, and the validation tests pass.

## Phase 2. Core backend

Deliverables

- FastAPI service.
- macOS LaunchAgent for login startup and keep-alive.
- Health endpoint and `pir doctor`.
- Vault watcher.
- SQLite schema and migrations.
- FTS5 index.
- Index rebuild command.
- Basic retrieval engine.
- Provenance handling.
- Tests for indexing, sync, and retrieval.

Acceptance criteria

- The index can be rebuilt from the vault.
- The service starts at login and survives a crash.
- Only one core service owns the database and watcher.
- File changes are reflected within a defined interval.
- Concurrent edits do not cause silent data loss.
- Retrieval returns relevant records for the golden set.
- The service works with Obsidian closed.

Status: complete. The service runs as a LaunchAgent, the health endpoint reports twelve records, the watcher indexed a live create and delete, and the test suite passes.

## Phase 3. MCP integration

Deliverables

- PIR MCP endpoint served by the core service.
- Thin `pir-mcp` stdio bridge for local-only agents.
- Retrieval tools.
- Context tools.
- Permission scopes.
- OpenCode integration.
- Agent compatibility tests for OpenCode, Claude Code, and Codex.
- Integration tests.

Acceptance criteria

- An OpenCode session can retrieve personal context through MCP.
- Claude Code and Codex can connect through remote MCP or the stdio bridge.
- All agents share one core service and one index.
- Tool calls are audited.
- Permission violations are rejected.
- The context package is compact and includes provenance.
- No unrestricted file access is exposed.

Status: complete. The HTTP MCP endpoint is authenticated, the stdio bridge is connected to OpenCode, the read-only tool set is exposed, and audit events are recorded.

## Phase 4. Memory intelligence

Deliverables

- Candidate extraction.
- Duplicate detection.
- Conflict detection.
- Confidence assessment.
- Owner validation.
- Memory history.
- Controlled consolidation.

Acceptance criteria

- Duplicates and conflicts are detected on the golden set.
- Confirmed records are never overwritten silently.
- Every memory change has an audit event.
- Hypotheses are not promoted without validation.
- The owner can review and resolve proposals quickly.

Status: complete. The candidate lifecycle, duplicate and conflict checks, local owner approval, restricted handling, audit events, and MCP proposal tools are implemented and tested.

## Phase 5. Evidence and research

Deliverables

- External search providers.
- Source evaluation.
- Evidence records.
- Research retrieval.
- Citation handling.
- Shared research capability for agents.

Acceptance criteria

- Important claims have primary sources.
- Findings are separated from interpretation.
- Missing evidence is reported honestly.
- Research results do not become personal memory without review.

Status: complete. External search, source assessment, safe fetching, local evidence retrieval, evidence records, citations, and shared MCP research tools are implemented and tested.

## Phase 6. Advanced intelligence

Evaluate only after the core works reliably.

- Semantic retrieval and embeddings.
- Reranking.
- Advanced reasoning workflows.
- Specialist agents.
- Writing-style evaluation.
- Personal Intelligence Evaluation Lab.
- Advanced Obsidian dashboards.

Acceptance criteria

- Each addition improves a measured outcome.
- The added complexity is justified by evidence.
- The system remains maintainable and provider-agnostic.

Status: complete with evidence-based scope. The evaluation lab and deterministic reranker were adopted because the reranker improved MRR from 0.875 to 0.90 and reduced context size. Neural semantic retrieval was deferred because the golden set does not justify the added model, latency, dependency, and privacy surface. Specialist agents, writing and reasoning rubrics, model comparison, agent compatibility, and advanced dashboards are in place.

The system is now in evaluation-driven maintenance.

## Current status

Phase 0 is approved. Phases 1 through 6 are complete. The system is in evaluation-driven maintenance. Further changes require a measured need and an approved plan.

## Phase reports

- `reports/PHASE-1.md` covers the knowledge foundation.
- `reports/PHASE-2.md` covers the core backend.
- `reports/PHASE-3.md` covers the MCP adapter.
- `reports/PHASE-4.md` covers memory intelligence.
- `reports/PHASE-5.md` covers evidence and research.
- `reports/PHASE-6.md` covers advanced intelligence and evaluation.

## Maintenance reports

- `reports/MAINTENANCE-2026-12-09-pir-always.md` covers the always-on OpenCode plugin.
- `reports/MAINTENANCE-2026-12-09-project-creation.md` covers project record creation.
- `reports/MAINTENANCE-2026-12-09-workflow-hardening.md` covers memory review, Indonesian retrieval evaluation, and project coverage.
- `reports/MAINTENANCE-2026-12-09-worklog-capture.md` covers work log capture and the generated project register.
- `reports/MAINTENANCE-2026-12-10-session-bootstrap.md` covers the automatic session bootstrap and capture reminders.
- `reports/MAINTENANCE-2026-12-10-inbox-capture.md` covers Obsidian inbox capture, index health, and periodic reconciliation.
