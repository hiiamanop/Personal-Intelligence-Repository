> **Start here**
>
> Open [[personal-overview]] for the dashboard. The core identity record is [[ahmad-core-profile]]. The active project is [[personal-intelligence-repository]].

# PIR Vault

This vault is the human-readable source of truth for PIR. Obsidian can open it directly. The backend indexes it into SQLite.

## Domains

- `00-Identity` for background, education, career, and goals.
- `01-Cognition` for thinking patterns, learning style, and decision tendencies.
- `02-Communication` for language, tone, structure, and formatting.
- `03-Knowledge` for technical and domain knowledge, references, and knowledge gaps.
- `04-Projects` for objectives, architecture, constraints, progress, and lessons.
- `05-Preferences` for tools, workflows, and technology choices.
- `06-Feedback` for corrections, rejected approaches, and quality feedback.
- `07-Memory` for consolidated experiences and long-term context.
- `07-Memory/restricted` for restricted notes with local-only permissions.
- `08-Evidence` for sources, citations, and verification records.
- `09-Dashboards` for navigation and overview notes.
- `10-Intellectual-Standards` for behavioral and intellectual constraints.

Create a domain folder when it has real content. Do not create empty folders to complete the taxonomy.

## Record format

Every record is a Markdown file with YAML frontmatter. Use the templates in `Templates/` as a starting point. The schema is documented in `docs/DATA_MODEL.md`.

## Restricted notes

Restricted notes live in `07-Memory/restricted/`. They are local-only by policy and are used under the owner's standing consent. Do not put secrets in this vault. Secrets belong in environment variables or Keychain.

## Obsidian

Open this directory as an Obsidian vault. The backend does not require Obsidian to be running. Prefer native Obsidian features before adding plugins.

## Git

The vault is tracked in Git. Commit meaningful changes with clear messages. Do not commit secrets, database files, or Obsidian workspace files.
