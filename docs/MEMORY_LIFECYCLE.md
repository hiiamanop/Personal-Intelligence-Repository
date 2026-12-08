# Memory Lifecycle

## Purpose

Memory is curated knowledge, not raw conversation history. The lifecycle protects the quality and trust of personal knowledge while allowing the system to learn from interactions.

## States

- `candidate` is a proposed memory that has not been accepted.
- `validated` is a candidate that Ahmad approved but that has not yet been consolidated into the vault.
- `consolidated` is a record that has been written to the vault and indexed.
- `deprecated` is a record that is no longer current but is kept for history.
- `rejected` is a candidate that Ahmad declined.

## Workflow

1. An interaction produces a candidate.
2. The candidate is classified by domain and record type.
3. The system checks for duplicates.
4. The system checks for conflicts with existing records.
5. The system assigns confidence and sensitivity.
6. The system assesses long-term usefulness.
7. Ahmad validates the candidate when the record concerns identity, values, or important preferences.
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
- Only Ahmad can confirm identity, values, and important preferences.
- The system must record the source of every candidate.
- The system must not extract sensitive information merely because it appeared in a conversation.

## Duplicate detection

Check in this order.

1. Exact id match.
2. Exact content hash.
3. Same domain and normalized title.
4. Same project and overlapping content.
5. Semantic similarity after the retrieval baseline is reliable.

When a duplicate is found, propose a merge instead of creating a new record.

## Conflict detection

A conflict exists when a new candidate contradicts an existing confirmed record on a material field.

The system must not overwrite the existing record. It must present both versions, the source of each, and the practical difference. Ahmad decides which version is current. The audit log records the resolution.

## Confidence transitions

- `unverified` to `observed` requires repeated evidence.
- `observed` to `confirmed` requires explicit owner validation.
- `confirmed` to `deprecated` requires a new confirmed record or explicit owner action.
- A hypothesis never becomes confirmed automatically.

## Validation experience

A memory proposal should show the proposed content, domain, confidence, sensitivity, source, and any conflict.

Ahmad can approve, edit, reject, or defer. Deferring a candidate does not make it knowledge. Rejected candidates are kept as a record of the decision.

Approval should be quick for low-risk facts and deliberate for identity, values, and preferences.

## Consolidation

Consolidation writes the approved record to the correct vault path, updates related records, and indexes the change. If the record replaces an older one, the new record references the old id with a `supersedes` relation. The old record is marked `deprecated`, not deleted.

## Expiration and review

Temporary facts receive a `review_after` date. When the date passes, the record appears in a review queue. Time-sensitive records include prices, tool versions, role titles, and project status.

## Audit

Every state change records the event type, record id, actor, timestamp, and details. The audit log answers who changed what, when, and why.

## Rules

- Do not store raw conversations.
- Do not promote hypotheses silently.
- Do not overwrite confirmed records.
- Do not hide contradictions.
- Do not store secrets in memory.
- Do not ask Ahmad to repeat a decision that is already recorded.
- Do not leave the user with an open memory question when the system can resolve it from existing context.
