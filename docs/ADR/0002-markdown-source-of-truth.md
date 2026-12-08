# ADR 0002. Markdown as the Source of Truth

## Context

PIR needs a knowledge store that is human-readable, editable, versionable, and portable. The owner uses Obsidian. The runtime needs fast search and structured metadata.

## Options

1. SQLite as the primary store with an export to Markdown.
2. Markdown plus YAML frontmatter as the primary store with SQLite as a derived index.
3. A proprietary database or hosted knowledge platform.

## Decision

Markdown plus YAML frontmatter is the source of truth. SQLite is a derived index and metadata store. The index can be rebuilt from the vault.

## Reasons

- The owner can read and edit knowledge without PIR.
- Git provides history and diffs.
- Obsidian works directly on the files.
- No vendor lock-in.
- The system can recover from a corrupted index.

## Consequences

- Synchronization and conflict handling are required.
- The index can lag the vault.
- Schema validation must run on file changes.
- Queries that span many files need a robust index.
- The vault must remain small enough for a personal SQLite index.
