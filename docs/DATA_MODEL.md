# Data Model

## Source of truth

The vault is a directory of Markdown files with YAML frontmatter. Each file is one knowledge record. The file path is stable and human-readable. SQLite is a derived index and can be rebuilt from the vault at any time.

## Record format

```markdown
---
id: identity-owner-core
title: Owner Core Profile
domain: 00-Identity
record_type: profile
confidence: confirmed
verification: verified-by-owner
created: 2026-12-24
created_by: agent:opencode/1.2.3
created_at: '2026-12-24T09:00:00Z'
updated: 2026-12-24
updated_by: owner
updated_at: '2026-12-24T09:05:00Z'
last_verified: 2026-12-24
review_after: null
sensitivity: private
sources:
  - conversation:2026-12-08
related:
  - preferences-communication
tags:
  - identity
  - profile
version: 1
---

# Owner Core Profile

Content goes here.
```

## Field definitions

- `id` is a stable unique identifier. Use lowercase kebab case. Never reuse an id.
- `title` is the human-readable title.
- `domain` is one of the PIR domains.
- `record_type` describes the kind of record.
- `confidence` is one of `confirmed`, `observed`, `hypothesis`, or `unverified`.
- `verification` describes how the record was verified.
- `status` is `active` or `deprecated`. Missing status means `active`.
- `supersedes` names the older record retired by this replacement record.
- `superseded_by` names the replacement record on a deprecated record.
- Deprecated records stay in the vault and remain readable by id, but are excluded from search, recent lists, and automatic prompt context.
- `created` and `updated` are ISO dates.
- `created_by` and `created_at` are the writer label and UTC ISO 8601 timestamp for the initial write. Records created before attribution existed may omit them.
- `updated_by` and `updated_at` are the writer label and UTC ISO 8601 timestamp for the most recent PIR write.
- Writer labels are `owner`, `service`, or `agent:<client-name>[/<version>]`. The agent name comes from self-reported MCP `clientInfo` or the local `PIR_AGENT_NAME` override. It is provenance, not authentication.
- `last_verified` is the last time the record was checked.
- `review_after` is an optional date for temporary or time-sensitive records.
- `sensitivity` is one of `general`, `private`, `restricted`, or `secret`.
- `sources` lists conversation ids, URLs, documents, or other evidence.
- `related` lists related record ids.
- `tags` supports navigation and filtering.
- `version` increments when the meaning of the record changes.

## Inbox and capture

`vault/Inbox/` is a staging area for free-form Obsidian notes. It is not indexed. A note becomes a record through `pir capture note`, `pir capture all`, or the MCP capture tools.

Capture preserves the body and writes the required frontmatter. It adds the source `obsidian:Inbox/<path>`, moves the note to `vault/<domain>/<record-id>.md`, indexes it, and removes the inbox source. Failed notes stay in the inbox.

User-authored notes start as `confidence: unverified` and `verification: pending`. They are not agent memory proposals and do not require owner approval.

## Domains

| Domain | Purpose |
| --- | --- |
| 00-Identity | Background, education, career, goals |
| 01-Cognition | Thinking patterns, learning style, decision tendencies |
| 02-Communication | Language, tone, structure, formatting |
| 03-Knowledge | Technical and domain knowledge, references, gaps |
| 04-Projects | Objectives, architecture, constraints, progress, and work logs |
| 05-Preferences | Tools, workflows, technology choices |
| 06-Feedback | Corrections, rejected approaches, quality feedback |
| 07-Memory | Consolidated experiences and long-term context |
| 08-Evidence | Sources, citations, verification records |
| 09-Dashboards | Navigation and overview notes |
| 10-Intellectual-Standards | Behavioral and intellectual constraints |

The domains are a taxonomy, not a requirement to create eleven empty folders. Create a domain folder when it has real content.

## Record types

- `profile`
- `preference`
- `project`
- `decision`
- `feedback`
- `knowledge`
- `reference`
- `evidence`
- `memory`
- `standard`
- `dashboard`
- `template`

## Project work log

A project record keeps its history in a `## Work log` section. Each entry starts with a dated heading and records the goal, actions, decisions, evidence, and next step.

```markdown
## Work log

### 2026-12-09 — Work log capture

Written by owner at 2026-12-09T10:15:00Z.

- Goal. Make project records capture what happened in a session.
- Actions.
  - Added the work log service, CLI, MCP tool, and API.
- Decisions.
  - Keep the work log inside the project record.
- Evidence.
  - The test suite passed.
- Next. Use the log at the end of every project session.
```

The work log is part of the project record, not a separate record type. It is indexed with the record, so project history is retrievable. Each appended entry includes a `Written by <writer> at <timestamp>.` line. `append_work_log` updates `updated_by`, `updated_at`, `last_verified`, and `version`, then refreshes the project register dashboard.

The dashboard at `09-Dashboards/project-register.md` is generated from project records. Do not edit the table by hand.

## Confidence semantics

- `confirmed` means the owner stated it explicitly or it was directly verified.
- `observed` means a pattern appeared repeatedly but was not explicitly confirmed.
- `hypothesis` means an interpretation that may be correct but is not validated.
- `unverified` means the information was recorded but has not been checked.

Only the owner can promote a hypothesis about identity, values, or important preferences to confirmed.

## Sensitivity semantics

- `general` is safe to auto-load and send to an external provider when relevant.
- `private` is stored and used with minimal exposure.
- `restricted` is stored locally in `vault/07-Memory/restricted/` or an equivalent restricted area. It is used under the owner's standing consent and is never auto-loaded into every prompt.
- `secret` is never stored in the vault or database. Use environment variables or Keychain.

## SQLite schema

### records

| Column | Type | Notes |
| --- | --- | --- |
| id | TEXT PRIMARY KEY | Stable record id |
| path | TEXT UNIQUE NOT NULL | Relative vault path |
| title | TEXT NOT NULL | |
| domain | TEXT NOT NULL | |
| record_type | TEXT NOT NULL | |
| confidence | TEXT NOT NULL | |
| verification | TEXT | |
| status | TEXT NOT NULL | active or deprecated, defaults to active |
| supersedes | TEXT | Older record id retired by this record |
| superseded_by | TEXT | Replacement record id on a deprecated record |
| sensitivity | TEXT NOT NULL | |
| created | TEXT | ISO date |
| created_by | TEXT | Writer label, nullable for legacy records |
| created_at | TEXT | ISO 8601 UTC timestamp |
| updated | TEXT | ISO date |
| updated_by | TEXT | Writer label, nullable for legacy records |
| updated_at | TEXT | ISO 8601 UTC timestamp |
| last_verified | TEXT | ISO date |
| review_after | TEXT | ISO date or null |
| version | INTEGER NOT NULL DEFAULT 1 | |
| content_hash | TEXT NOT NULL | Hash of file bytes |
| mtime | INTEGER NOT NULL | File modification time |
| size | INTEGER NOT NULL | File size |
| indexed_at | TEXT NOT NULL | ISO timestamp |

### record_tags

| Column | Type | Notes |
| --- | --- | --- |
| record_id | TEXT NOT NULL | Foreign key to records |
| tag | TEXT NOT NULL | |
| PRIMARY KEY | record_id, tag | |

### record_links

| Column | Type | Notes |
| --- | --- | --- |
| from_id | TEXT NOT NULL | |
| to_id | TEXT NOT NULL | |
| relation | TEXT NOT NULL | related, evidence, parent, supersedes |
| PRIMARY KEY | from_id, to_id, relation | |

### evidence

| Column | Type | Notes |
| --- | --- | --- |
| id | TEXT PRIMARY KEY | |
| record_id | TEXT | Optional link to a knowledge record |
| title | TEXT NOT NULL | |
| url | TEXT | |
| publisher | TEXT | |
| published_at | TEXT | |
| retrieved_at | TEXT NOT NULL | |
| excerpt | TEXT | |
| source_type | TEXT | primary, secondary, community |
| reliability | TEXT | high, medium, low, unknown |
| verification | TEXT | |
| content_hash | TEXT | |

### memory_candidates

| Column | Type | Notes |
| --- | --- | --- |
| id | TEXT PRIMARY KEY | |
| title | TEXT NOT NULL | |
| domain | TEXT NOT NULL | |
| record_type | TEXT NOT NULL | |
| content | TEXT NOT NULL | |
| confidence | TEXT NOT NULL | |
| sensitivity | TEXT NOT NULL | |
| source | TEXT | |
| proposed_by | TEXT | Writer label of the proposing agent |
| status | TEXT NOT NULL | pending, approved, rejected, merged |
| proposed_at | TEXT NOT NULL | |
| reviewed_at | TEXT | |
| reviewer_note | TEXT | |
| conflict_with | TEXT | Optional record id |

### audit_log

| Column | Type | Notes |
| --- | --- | --- |
| id | INTEGER PRIMARY KEY AUTOINCREMENT | |
| event_type | TEXT NOT NULL | create, update, delete, approve, reject, merge, reindex |
| record_id | TEXT | |
| actor | TEXT NOT NULL | owner, agent, system |
| timestamp | TEXT NOT NULL | |
| details | TEXT | JSON payload |

### index_meta

| Column | Type | Notes |
| --- | --- | --- |
| key | TEXT PRIMARY KEY | |
| value | TEXT NOT NULL | |

### records_fts

An FTS5 virtual table over record title and body content. It uses external content from `records` and is rebuilt when records change.

```sql
CREATE VIRTUAL TABLE records_fts USING fts5(
  title,
  body,
  tags,
  content='records',
  content_rowid='rowid'
);
```

The final schema must be validated against the SQLite version shipped with the target Python runtime.

## Indexing rules

- Hash the full file bytes before parsing.
- Parse frontmatter with a YAML parser that preserves types.
- Validate against the record schema.
- Extract wikilinks and tags.
- Write record, tags, links, and FTS rows in one transaction.
- Skip unchanged files by comparing hashes.
- Detect renames by id and path history.
- Remove index rows when a file is deleted, but keep the audit event.
- Reconcile the vault and index on startup and periodically.

## Validation rules

- `id` must match the file name convention or be explicitly mapped.
- `domain` must be in the allowed set.
- `confidence` and `sensitivity` must be in their allowed sets.
- Dates must use ISO format.
- `secret` records are rejected from the vault.
- Duplicate ids are an error.
- A record cannot reference a missing related id without a warning.

## Migration

Schema changes use numbered SQL migrations stored under `server/migrations/` in Phase 2. The database records the applied version in `index_meta`. A migration must be tested against a copy of the vault and must be reversible or backed up before running.
