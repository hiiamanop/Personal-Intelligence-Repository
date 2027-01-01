# Memory Lifecycle

## Purpose

Memory is curated knowledge, not raw conversation history. The lifecycle protects the quality and trust of personal knowledge while allowing the system to learn from interactions.

## Implementation status

Phase 4 implements the candidate lifecycle.

- Agents create pending candidates through the MCP `propose_memory` and `submit_feedback` tools or the HTTP API.
- Agents cannot approve candidates.
- The owner reviews and resolves candidates with the `pir memory` CLI.
- Approval writes a Markdown record, indexes it, and records an audit event.
- Rejection keeps the candidate history and does not write to the vault.
- Duplicate and conflict detection runs before a candidate is stored.
- Vault records carry the writer label and UTC timestamp in Markdown frontmatter. Memory candidates store `proposed_by` and approval carries that identity into `created_by`.
- Confirmed records are never overwritten automatically.
- Restricted candidates are written under `07-Memory/restricted/` with owner-only permissions.

## States

- `candidate` is a proposed memory that has not been accepted.
- `validated` is a candidate that the owner approved but that has not yet been consolidated into the vault.
- `consolidated` is a record that has been written to the vault and indexed.
- `deprecated` is a record that is no longer current but is kept for history.
- `rejected` is a candidate that the owner declined.

## Workflow

1. An interaction produces a candidate.
2. The candidate is classified by domain and record type.
3. The system checks for duplicates.
4. The system checks for conflicts with existing records.
5. The system assigns confidence and sensitivity.
6. The system assesses long-term usefulness.
7. the owner validates the candidate when the record concerns identity, values, or important preferences.
8. Approved candidates are consolidated into the vault.
9. The index is updated.
10. The audit log records the decision.
11. Historical versions remain traceable through Git and the audit log.

## What becomes a candidate

A candidate should be stable or recurring, useful in future interactions, specific, and verifiable.

Examples include a confirmed project decision, a repeated communication preference, a correction to an earlier assumption, or a lesson learned from a failed approach.

Raw chat, small talk, temporary facts, and speculation are not candidates.

## Extraction rules

- Explicit statements outrank inferred patterns.
- A single observation is not a confirmed preference.
- Repeated consistent behavior can raise confidence from `unverified` to `observed`.
- Only the owner can confirm identity, values, and important preferences.
- The system must record the source of every candidate.
- The system must not extract sensitive information merely because it appeared in a conversation.

## Duplicate detection

Phase 4 checks these cases.

1. A pending candidate with the same domain and normalized title.
2. A pending candidate with the same normalized content.
3. An indexed record with the same domain and normalized title and the same content.
4. An indexed record with the same domain and high token overlap.

An exact pending duplicate returns the existing candidate with a duplicate flag. An exact indexed duplicate creates a candidate with `duplicate` status and a reference to the existing record. A similar record becomes a conflict instead of a duplicate.

Semantic similarity and merge suggestions are deferred until the retrieval baseline has an evaluation set.

## Conflict detection

A conflict exists when a new candidate overlaps with an existing confirmed or observed record and the content differs.

The candidate stores the conflicting record id and stays pending. `pir memory review` prints the conflicting active record and its content next to the candidate. Approval is blocked while the conflict points to a confirmed record and the owner does not choose replacement. The owner can approve with `--supersede` or answer yes in the interactive review, which marks the old record `deprecated` and links the two records. The system never overwrites the confirmed record body.

## Confidence transitions

- An agent proposal cannot become confirmed on its own. A proposal submitted with confirmed confidence is capped at observed.
- `observed` to `confirmed` requires explicit owner validation.
- A hypothesis never becomes confirmed automatically.
- The owner chooses the final confidence during approval.

## Validation experience

The owner uses the local CLI. Agents never hold approval authority.

```sh
uv run pir memory review
uv run pir memory list --status pending
uv run pir memory show <candidate-id>
uv run pir memory approve <candidate-id> --confidence confirmed --note "..."
uv run pir memory approve <candidate-id> --supersede --note "..."
uv run pir memory retire <record-id> --note "..."
uv run pir memory reject <candidate-id> --note "..."
uv run pir memory history --limit 20
```

`pir memory review` is the fast path. It walks pending candidates one by one and asks for approve, reject, skip, or quit. For a conflict it shows the current approved record next to the candidate, then asks whether to retire the old record when approving.

Approval writes the Markdown record, indexes it, and marks the candidate consolidated. The record keeps the proposing agent in `created_by` and the proposal time in `created_at`. Owner approval sets `updated_by: owner` and a new `updated_at`. Approval with supersede sets `supersedes` on the new record, sets `status: deprecated` and `superseded_by` on the old record, and writes both audit events. Rejection marks the candidate rejected and keeps the decision history.

The always-on plugin checks pending candidates once per new session and injects a short summary. The model mentions the candidates and suggests the review command. It does not approve or reject them.

The owner can override the record id with `--id` and choose the confidence with `--confidence`. Restricted candidates are omitted from pending candidate lists and memory history returned through API or MCP without the admin scope. Restricted candidates are written under the restricted area with owner-only permissions.

## Consolidation

Consolidation writes the approved record to the correct vault path, indexes the change, and links it to related records. When the record replaces an older fact, the new record stores `supersedes: <old-id>`, the old record stores `status: deprecated` and `superseded_by: <new-id>`, and the old body is preserved. Deprecated records are excluded from search and automatic context but remain readable by id. `pir memory retire <record-id>` performs the same retirement without a replacement record.

## Expiration and review

Temporary facts may store a `review_after` date. PIR does not yet scan or enqueue expired records automatically. Conflict review, supersede approval, and `pir memory retire` are the current retirement paths for stale facts.

## Audit

Every state change records the event type, record id, actor, timestamp, and details. The audit log answers who changed what, when, and why. Superseding an old fact writes `memory_record_superseded`, manual retirement writes `memory_record_deprecated`, and approval writes `memory_candidate_approved` with the superseded id when applicable.

## Rules

- Do not store raw conversations.
- Do not promote hypotheses silently.
- Do not overwrite confirmed records.
- Do not hide contradictions.
- Do not store secrets in memory.
- Do not ask the owner to repeat a decision that is already recorded.
- Do not leave the user with an open memory question when the system can resolve it from existing context.
