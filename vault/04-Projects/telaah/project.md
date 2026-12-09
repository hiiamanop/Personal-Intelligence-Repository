---
id: project-telaah
title: Telaah
domain: 04-Projects
record_type: project
confidence: confirmed
verification: retrieved-source
created: '2026-12-09'
updated: '2026-12-09'
last_verified: '2026-12-09'
review_after: null
sensitivity: private
sources:
- repo:README.md
- git:e68fc32
- cli:project-new
repo: /Users/ahmad/Projects/Telaah
related: []
tags:
- project
- python
- research
- rag
- local-first
version: 3
---

# Telaah

## Objective

Telaah is a research partner for thesis and dissertation work. It collects academic papers, indexes them into a local vector database, and answers questions only from the collected evidence. Answers include citations and page numbers, and each quotation is checked against the source text.

## Status

The repository exists at /Users/ahmad/Projects/Telaah. The last recorded commit is e68fc32, which merged PR #10 for auto-index. The repository README describes the project as an evidence-first research partner that runs in the terminal.

## Architecture

- Python CLI distributed with uv and uvx.
- Local project data under `data/<project>/`.
- Chroma vector database for paper indexing.
- OpenRouter for embeddings and language-model calls.
- OpenAlex as the default paper source, with optional Scopus search.
- Local `memory.db` for project-scoped conversation, answers, decisions, and notes.

## Constraints

- Answers must be grounded in collected papers.
- Every claim needs an exact quotation and citation.
- The system must refuse or reject weak evidence instead of inventing an answer.
- PDFs from paywalled publishers are not downloaded automatically.
- Research data stays local, but OpenRouter receives paper excerpts, questions, and conversation context for embedding and generation.

## Decisions

- Use a local vector database instead of a hosted retrieval service.
- Keep research data project-scoped.
- Prefer evidence-backed answers with page-level citations.
- Treat weak evidence as a refusal, not a prompt to guess.

## Lessons

- The project README already states the privacy boundary. Sensitive manuscripts need a provider decision before use.
- Automatic PDF retrieval is limited to open access and arXiv copies.

## Next milestone

Not defined in the repository. Current use is as the evidence layer for II5022, where its OpenAlex grabber and quote verifier support the survey paper.

## Source

- `/Users/ahmad/Projects/Telaah/README.md`
- Git commit `e68fc32`

## Work log

### 2026-12-09 — Record reconciliation

- Goal. Bring the Telaah record in line with the repository and its current use.
- Actions.
  - Read the repository README and commit e68fc32.
  - Recorded the architecture, constraints, decisions, and the use of Telaah as the evidence layer for II5022.
- Evidence.
  - README.md documents the evidence-first research assistant.
  - Commit e68fc32 merged PR #10 for auto-index.
- Next. Keep the record aligned with the repository.
