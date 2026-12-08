# Product Requirements Document

## Purpose

PIR is a personal intelligence infrastructure. It gives multiple AI agents a shared, permissioned understanding of one person and keeps that understanding consistent across models, applications, and time.

The owner is Ahmad, a software engineer in Bandung, Indonesia. He is building a Principal Software Engineer portfolio and deepening his AI engineering practice.

## Problem

Every new AI conversation starts with incomplete knowledge about the person using it. The model does not automatically know the person's background, current projects, existing knowledge, decision style, values, communication preferences, rejected approaches, or long-term goals.

The result is repeated explanation, inconsistent output, lost context, and advice that ignores constraints the person has already established.

Existing note-taking tools store information but do not provide task-aware retrieval, provenance, confidence, memory lifecycle, or agent interoperability. Existing memory features inside AI products create isolated silos. Switching models loses the understanding.

## Target user

The primary user is Ahmad. He works alone with multiple AI agents and wants one source of personal context that survives model changes.

Secondary users are AI agents acting on his behalf. They need scoped access to the same context and must respect the same intellectual standards.

PIR is not a multi-tenant product in its first version.

## Product capabilities

### Personal knowledge base

Store identity, professional background, skills, projects, goals, preferences, decisions, lessons, and references.

### Intelligence repository

Store how AI should interpret and work with Ahmad. This includes thinking patterns, decision frameworks, communication style, learning preferences, engineering philosophy, quality expectations, and intellectual standards.

### Personal AI runtime

Provide context retrieval, memory search, context prioritization, knowledge updates, evidence retrieval, conflict detection, agent interoperability, and permission-controlled access.

## Goals

- Give every authorized agent the same validated personal context.
- Make model switching lossless for personal understanding.
- Distinguish confirmed facts from observations and hypotheses.
- Preserve provenance for every important record.
- Retrieve only context relevant to the current task.
- Keep knowledge human-readable and under Ahmad's control.
- Support controlled, auditable memory updates.
- Retrieve external evidence when stored knowledge is insufficient.
- Improve the quality of reasoning, decisions, and writing over time.

## Non-goals

- A general note-taking application.
- A chatbot product.
- A multi-tenant SaaS platform.
- A replacement for Obsidian.
- A system that stores every conversation as permanent knowledge.
- A vector database project.
- A system that automatically accepts model-generated facts.
- A product that optimizes for user agreement over truth.

## User stories

- As Ahmad, I want an agent to load my relevant context before answering a technical question.
- As Ahmad, I want to edit knowledge in Obsidian and have the index update without corrupting my notes.
- As Ahmad, I want an agent to propose a memory update and show me the evidence before it becomes confirmed.
- As Ahmad, I want a writing agent to follow my communication preferences and avoid generic AI prose.
- As Ahmad, I want a research agent to find primary sources and preserve citations.
- As Ahmad, I want to switch models without re-explaining who I am.
- As Ahmad, I want restricted information to stay local unless I explicitly allow its use.
- As Ahmad, I want to see why a record is trusted, when it was verified, and where it came from.

## Functional requirements

1. Store knowledge as Markdown files with YAML frontmatter.
2. Index Markdown files into SQLite with full-text search.
3. Detect file creation, modification, deletion, and rename.
4. Validate frontmatter against a schema.
5. Retrieve context by task type, domain, project, confidence, and sensitivity.
6. Return provenance and confidence with every context package.
7. Detect duplicate and conflicting records.
8. Support a memory candidate workflow with user validation.
9. Maintain an audit log for memory changes.
10. Expose retrieval and memory operations through an API and an MCP server.
11. Support external evidence records with source, date, and reliability.
12. Enforce sensitivity boundaries for external model providers.
13. Keep the backend usable while Obsidian is closed.
14. Rebuild the index from the vault without data loss.

## Non-functional requirements

- Local-first deployment for one user.
- No unauthenticated public exposure.
- Deterministic retrieval baseline before semantic retrieval.
- Index rebuild under a reasonable time for a personal vault.
- Clear error messages and no silent data loss.
- Backups for the vault and database.
- Tests for indexing, retrieval, memory lifecycle, and security boundaries.
- Documentation that matches actual behavior.
- Provider-independent core logic.

## Success criteria

PIR is successful when the following are measurably true.

- Agents retrieve relevant context and avoid unrelated personal information.
- Context packages distinguish confirmed facts from hypotheses.
- Switching models preserves personal context and standards.
- Memory updates are controlled, traceable, and reversible.
- Obsidian edits and backend indexing do not corrupt each other.
- External research cites real sources and separates evidence from interpretation.
- Writing and reasoning outputs improve against a model-only baseline.
- Restricted data does not reach an external provider without a defined policy path.

## Constraints

- Single user in the first version.
- macOS development environment.
- Python 3.12 or newer for the backend.
- Markdown must remain readable and editable outside PIR.
- The system must not depend on a specific AI provider.
- The initial retrieval baseline must run without a vector database.

## Assumptions

- Ahmad will validate important personal facts.
- The vault will remain small enough for SQLite FTS5 in the first version.
- Obsidian remains the primary human editing interface.
- External model providers are acceptable for general and private context under the sensitivity policy.
- A local model path will be needed for restricted tasks if the user requires it.

## Risks

- Memory quality degrades if candidates are accepted without evidence.
- Retrieval becomes noisy if domains and ranking are poorly designed.
- File synchronization can corrupt data if writes are not atomic.
- Sensitive data can leak through prompts or tool output.
- Documentation can become detached from implementation.
- The system can overfit to one model if evaluation is not model-independent.
- Premature infrastructure can make the system harder to maintain than the problem requires.

## Phase 0 scope

Phase 0 produces the architecture, data model, memory lifecycle, retrieval design, evidence design, Obsidian integration design, MCP design, security model, evaluation strategy, roadmap, and ADRs.

Phase 0 does not produce application code, a running server, a populated vault, or a production deployment.
