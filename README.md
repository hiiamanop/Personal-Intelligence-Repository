# Personal Intelligence Repository

PIR is a shared intelligence infrastructure for Ahmad. It gives multiple AI agents a consistent, permissioned understanding of his knowledge, work, preferences, and intellectual standards.

Status: Phase 1 complete. The vault, initial records, templates, YAML validation, and Git history exist. Phase 2, the core backend, starts after approval.

## What it is

PIR combines three capabilities.

- A personal knowledge base with facts, projects, decisions, and lessons.
- An intelligence repository that describes how AI should interpret and work with Ahmad.
- A runtime for retrieval, memory updates, evidence, and permissions.

## Architecture direction

- Markdown and YAML frontmatter are the source of truth.
- Obsidian is the human interface.
- SQLite with FTS5 is a derived index.
- FastAPI exposes the core service.
- MCP is a thin adapter for agents.
- The system is local-first and provider-agnostic.

These are decisions, not aspirations. See `docs/ARCHITECTURE.md` and `docs/ADR/`.

## Repository layout

```text
personal-intelligence/
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── DATA_MODEL.md
│   ├── MEMORY_LIFECYCLE.md
│   ├── RETRIEVAL_DESIGN.md
│   ├── EVIDENCE_RESEARCH.md
│   ├── OBSIDIAN_INTEGRATION.md
│   ├── MCP_INTEGRATION.md
│   ├── INTEGRATIONS.md
│   ├── OPERATIONS.md
│   ├── SECURITY.md
│   ├── EVALUATION.md
│   ├── ROADMAP.md
│   ├── PHASE-0.md
│   └── ADR/
├── evaluations/
│   └── README.md
├── scripts/
│   └── validate_vault.py
├── tests/
│   └── test_validate_vault.py
├── vault/
│   ├── README.md
│   └── Templates/
├── AGENTS.md
├── README.md
├── pyproject.toml
├── uv.lock
└── .gitignore
```

The `server/` tree is created in Phase 2 after the architecture is approved. There are no empty modules in Phase 0.

## Start here

Read `docs/PRD.md` for the problem and scope. Read `docs/ARCHITECTURE.md` for the system design. Read `docs/PHASE-0.md` for the deliverables, decisions, risks, and the approval gate. Open `vault/` in Obsidian for the knowledge source.

## Validate the vault

```sh
~/.local/bin/uv run python scripts/validate_vault.py
~/.local/bin/uv run pytest -q
```


## Principles

- Truth over agreement.
- Evidence over speculation.
- Root causes over patches.
- Markdown over lock-in.
- Local-first before remote.
- Explicit validation over silent assumptions.
- Human-readable knowledge over opaque storage.
