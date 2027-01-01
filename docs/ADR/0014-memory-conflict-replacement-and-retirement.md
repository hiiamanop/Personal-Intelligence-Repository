# ADR 0014. Memory Conflict Review and Record Retirement

## Context

ADR 0004 and the Phase 4 memory lifecycle made agents propose candidates and gave the owner a local CLI approval gate. Conflict detection already compared a new candidate with active confirmed or observed records in the same domain and stored `conflict_with` on the candidate. Approval was blocked when the conflicting record was confirmed.

That still left stale approved facts in place. The CLI printed only the conflicting record id, not the old note next to the candidate. There was no CLI action to retire an approved fact after it stopped being true. Documentation mentioned `supersedes`, `deprecated`, and a `review_after` review queue, but the code did not implement them. Precision@5 measures relevance, not freshness, so a stale note could still match a prompt well and remain eligible for automatic context.

## Decision

Make conflict review the place where the owner replaces or retires an old fact.

- Records gain an optional `status` field with values `active` and `deprecated`. Missing status means `active`.
- A replacement record stores `supersedes: <old-id>`. The retired record stores `status: deprecated` and `superseded_by: <new-id>`. Both fields are indexed in SQLite and the `record_links` table records the `supersedes` relation.
- `pir memory review` loads the conflicting active record and prints it next to the candidate before asking for action. The approved record block shows id, title, metadata, and content, followed by the candidate block.
- `pir memory approve <candidate-id> --supersede` approves the candidate and retires the conflicting active record in one flow. In `pir memory review`, choosing approve for a conflict prompts whether to retire the conflicting record.
- Approval without supersede keeps the old block on conflicts with confirmed records. Conflicts with observed records can still be approved without retirement.
- `pir memory retire <record-id> --note "..."` retires a record without requiring a replacement.
- Deprecated records remain in the vault and can be read by id through `get_record`, CLI, or Obsidian. `search`, `recent`, the prompt context path, and MCP search/list tools exclude deprecated records so stale facts stop competing with current ones. Conflict detection against deprecated records is skipped.
- Deprecation updates `updated`, `updated_by`, `updated_at`, and `version`, preserves the body, and writes `memory_record_superseded` or `memory_record_deprecated` audit events. The approval event records the superseded id.
- New writes happen in a safe order. The replacement record is written and indexed first. Retiring the old record then writes and reindexes it. If deprecation fails, the new record is removed and the old file is restored.
- `review_after` remains metadata on records. This decision does not add an automatic expiry queue.

## Options considered

1. Keep the conflict id only and edit records manually in Obsidian.
2. Implement conflict comparison plus supersede and manual retirement in the CLI, excluding deprecated records from search.
3. Add an automatic expiry worker that deprecates records when `review_after` passes.

Option 2 was adopted. Option 1 leaves stale approved facts discoverable and makes retirement error-prone. Option 3 adds a time-based lifecycle that can retire a fact without the owner confirming that it is wrong. Explicit conflict review and retirement keep the owner in control while giving the CLI complete tools for the job.

## Consequences

- The owner can see what an incoming candidate contradicts before approving it.
- Replacing a fact leaves a clear chain from the new record to the old one without deleting history.
- Deprecated records no longer rank in retrieval or enter automatic prompt context, so conflicting old and new versions do not both land in a prompt.
- Conflict detection remains lexical. Title equality or at least 50 percent token overlap triggers it, so semantic contradictions with little shared wording can be missed and related notes can be flagged as conflicts.
- Retrieval by explicit record id still returns deprecated records with `status: deprecated` and `superseded_by` for inspection.
- Existing records default to active without migration edits in Markdown.
- The docs now match implemented behavior for `supersedes` and `deprecated`. `review_after` is documented as metadata only.

## Verification

Tests cover conflict approval blocking, explicit supersede approval, manual retirement, hidden deprecated records in search with by-id visibility, skipped conflicts against deprecated records, CLI conflict display, interactive replacement, audit events, record links, validator rules, and database migration 004.

## References

- ASDAT feedback on showing candidates next to the approved note and retiring old memory in the same CLI.
- ADR 0011 external evidence quarantine.
- `docs/MEMORY_LIFECYCLE.md` candidate lifecycle and retirement flow.
- `docs/DATA_MODEL.md` lifecycle fields and record links.
