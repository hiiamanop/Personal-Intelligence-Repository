# ADR 0013. Record Writer Attribution

## Context

PIR shares one vault across multiple AI agents. Existing records carry dates, sources, confidence, verification, and audit events, but they do not say which specific agent wrote a record. Audit events record a generic role such as `agent` and a tool name. When several agents write through the same local service, a reader cannot tell which client produced a given record from the Markdown file alone.

Joshua Vaz raised this gap in feedback on shared memory. If one agent writes a wrong note, knowing who wrote it and when helps the owner trace and correct it.

`created` and `updated` are date-level fields. Work log entries are dated headings. SQLite audit timestamps are precise, but SQLite is a derived index and the Markdown vault is the human-editable source of truth. Attribution written only to the database would be lost from the file a person actually opens.

MCP clients declare a `clientInfo` name and version during initialization. That value is self-reported. It is useful provenance, not an authentication mechanism, and it does not identify the underlying model.

## Decision

Add flat writer and timestamp fields to record frontmatter.

- Each new or updated PIR record stores `created_by`, `created_at`, `updated_by`, and `updated_at`.
- `created_by` and `created_at` describe the initial writer and UTC timestamp. `updated_by` and `updated_at` describe the most recent PIR write.
- Existing records without these fields remain valid. PIR does not invent historical attributions. New writes always include them, and updates to legacy records add the updated pair without fabricating the created pair.
- Writer labels use `owner`, `service`, or `agent:<client-name>[/<version>]`.
- MCP write tools read the connected client's `clientInfo`. If the name is missing, the writer is `agent:unknown`.
- The stdio bridge supports `PIR_AGENT_NAME` as an explicit label override for clients that send a generic name. The bridge forwards the resolved label to the core service through `X-PIR-Agent`.
- Direct HTTP writes without `X-PIR-Tool` are treated as `owner`. Requests with `X-PIR-Tool` but no `X-PIR-Agent` are recorded as `agent:unknown`.
- Work log entries include a line `Written by <writer> at <UTC timestamp>.` so each appended entry carries its own author and time, not only the project record's latest update.
- Memory candidates store `proposed_by`. When the owner approves a candidate, the resulting record uses the candidate writer as `created_by` and the proposal timestamp as `created_at`. The owner approval updates `updated_by` and `updated_at`.
- Evidence keeps the original saving agent in `created_by` when the owner approves it. Owner verification updates `updated_by` and `updated_at`. Auto-verification writes `service` as the updater.
- Inbox capture preserves the user as `created_by` for user-authored notes and records the capturing agent or service in `updated_by`.
- Generated dashboards use `service` as their writer.
- SQLite migration 003 adds nullable attribution columns to `records` and `memory_candidates`. Retrieval hits expose the new fields. The context block shows the writer for records that have one, and the evidence review page shows writer and timestamp.
- Write audit event details include the normalized writer label in addition to the existing role in `actor`.

## Options considered

1. Keep attribution only in `audit_log`.
2. Add flat writer and timestamp fields to frontmatter.
3. Add a nested append-only write history list to frontmatter.

Option 2 was adopted. Option 1 leaves the Markdown file opaque to the person editing it and loses attribution when SQLite is rebuilt. Option 3 records every edit inside the file, but nested objects are noisy in Obsidian and duplicate the audit log. Flat fields answer who wrote a record and when while the audit log keeps the event history.

## Consequences

- Readers of the Markdown file can see the writer and time without querying SQLite.
- Work log entries are individually attributable.
- The `clientInfo` label is self-reported and spoofable. It must never be used for authorization or trust decisions.
- The label identifies the MCP client application, not the model. A client that switches models keeps the same label unless its configuration changes.
- `PIR_AGENT_NAME` gives the owner a stable per-client label when client metadata is generic.
- Legacy records without attribution fields remain valid and readable.
- Writer text is restricted to printable ASCII, whitespace-normalized, and capped at 120 characters. YAML serialization handles quoting.
- Datetime fields must be ISO 8601 with a timezone. The validator checks pair consistency so a writer is not stored without its timestamp.

## Verification

Tests cover helper normalization, MCP clientInfo capture, the environment override, owner and service writes, per-worklog attribution, memory approval, evidence verification and auto-verification, HTTP header propagation, bridge header emission, context rendering, validator acceptance and rejection, and the migration from schema version 2 to 3. The full suite reports 137 passed.

## References

- Joshua Vaz feedback on shared memory attribution.
- `docs/DATA_MODEL.md` record format and SQLite schema.
- `docs/MCP_INTEGRATION.md` write tool contracts and client identity.
- `docs/MEMORY_LIFECYCLE.md` proposal and approval attribution.
- `docs/SECURITY.md` attribution boundary.
- `docs/OPERATIONS.md` writer labels and work log format.
