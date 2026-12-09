---
id: project-pir
title: Personal Intelligence Repository
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: 2026-12-08
updated: 2026-12-08
last_verified: 2026-12-08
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
version: 1
---

# Personal Intelligence Repository

## Objective

Build a shared personal intelligence infrastructure for multiple AI agents. It combines a personal knowledge base, an intelligence repository, and a runtime for retrieval, memory, evidence, and permissions.

## Status

Phase 0 is approved. Phases 1 through 6 are complete. The system is in evaluation-driven maintenance. The repository is at `~/Projects/personal-intelligence`.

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
