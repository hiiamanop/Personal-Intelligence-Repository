# Phase 0. Discovery and Architecture

## Purpose

Phase 0 turns the PIR brief into a concrete, reviewable architecture. It does not build the application. It reduces uncertainty before code is written.

## Deliverables

- `docs/PRD.md` defines the problem, scope, users, requirements, and success criteria.
- `docs/ARCHITECTURE.md` defines components, data flows, deployment, and boundaries.
- `docs/DATA_MODEL.md` defines records, frontmatter, and the SQLite schema.
- `docs/MEMORY_LIFECYCLE.md` defines candidate extraction, validation, conflict handling, and audit.
- `docs/RETRIEVAL_DESIGN.md` defines task-aware retrieval and the context package.
- `docs/EVIDENCE_RESEARCH.md` defines the research workflow and evidence records.
- `docs/OBSIDIAN_INTEGRATION.md` defines vault synchronization and conflict handling.
- `docs/MCP_INTEGRATION.md` defines the agent interface, tools, and permissions.
- `docs/INTEGRATIONS.md` defines the current and future external integrations.
- `docs/SECURITY.md` defines the threat model and data boundaries.
- `docs/EVALUATION.md` defines how PIR will be measured.
- `docs/ROADMAP.md` defines the phases and gates.
- `docs/ADR/` records the key architectural decisions.

## Decisions

1. Local-first deployment for a single user.
2. Markdown plus YAML frontmatter as the source of truth.
3. SQLite with FTS5 as a derived index.
4. FastAPI for the core service.
5. MCP as a thin adapter.
6. FTS5 and metadata retrieval before embeddings.
7. Provider-independent core logic.
8. Explicit sensitivity levels and local storage for restricted data.
9. One local core service started at login as a macOS LaunchAgent, with a stdio bridge for agents that need it.

## Risks

- The vault and index can drift if synchronization is unreliable.
- Retrieval can become noisy if domain mapping and ranking are weak.
- Memory can drift if hypotheses are accepted without validation.
- Sensitive data can leak through prompts or tool output.
- Documentation can become detached from implementation.
- The project can overengineer before the core is useful.

## What Phase 0 does not include

- Application code.
- A running FastAPI service.
- A populated vault.
- A production deployment.
- A vector database.
- A multi-user permission system.

## Approval gate

Phase 1 begins after Ahmad reviews the architecture, the data model, the memory lifecycle, the retrieval design, and the security model.

The review should answer one question. Is this the right system to build for the next year?

## First milestone after approval

Phase 1 creates the vault structure, real initial records, templates, validation, and Git history. It does not create the server. The server starts in Phase 2 after the knowledge foundation is usable.
