# ADR 0011. Quarantine Unapproved External Evidence from Automatic Prompt Context

## Context

PIR shares one vault and retrieval service across multiple agents. A record written by one agent can later be injected automatically into another agent's prompt.

External content enters the vault through the evidence service. `save_research_reference` writes an `08-Evidence` record with `confidence: unverified`, `verification: retrieved-source`, and the source URL. The prompt block already labels injected records as untrusted data, and agent memory proposals require local owner approval before becoming vault records.

However, an evidence record is indexed immediately and strict retrieval did not exclude unverified evidence. A fetched page or email summary containing adversarial instructions could therefore be auto-injected into later prompts. Prompt wrapper text is mitigation, not a trust boundary.

LinkedIn feedback from Mohammed Alabydh identified this path. Shared memory increases the importance of provenance because an injection can outlive the session that imported it. The suggested boundary is to tag origin and keep external content out of automatic context until a person approves it.

## Decision

Add a deterministic quarantine boundary for unapproved external evidence in automatic prompt context.

A record requires owner approval when `record_type` is `evidence` and either `confidence` is not `confirmed` or `verification` is `retrieved-source`. Approved evidence has `confidence: confirmed` and a verification value other than `retrieved-source`. Existing records such as confirmed, verified-source evidence stay eligible. Non-evidence records are not caught by this rule, including project records that use `verification: retrieved-source` for repository provenance.

`strict: true` retrieval, used by the OpenCode plugin, `pir-hook`, and the local model proxy, excludes quarantined evidence from candidates, document-frequency counts, record counts, and fallback-to-recent. Truncated excerpts and snippets cannot leak quarantined records because the SQL filter runs before ranking.

Explicit retrieval without strict mode keeps returning quarantined evidence with provenance fields such as `confidence`, `verification`, and `sources`. Explicit MCP research tools remain usable for research, and the caller sees that the record is unverified.

Owner approval stays local. Add:

- `pir evidence pending` to list quarantined evidence records.
- `pir evidence verify <record-id> [--note ...]` to confirm one record.

Verification updates frontmatter to `confidence: confirmed`, `verification: verified-by-owner`, bumps `version`, updates `updated` and `last_verified`, reindexes the record, updates the evidence table, and writes an audit event `evidence_verified` with actor owner. The approval is not exposed through MCP or the HTTP API. If indexing fails, the original file text is restored.

ADR 0012 later adds a local browser review page and bearer-protected local approval endpoints while preserving the MCP exclusion and the quarantine rule.

## Options considered

1. Filter only in the prompt renderer, leaving retrieval and the API unchanged.
2. Add a new frontmatter field and database migration for quarantine state.
3. Reuse existing provenance fields and enforce the filter in strict retrieval.

Option 3 was adopted. Existing evidence already carries the required provenance. It adds no schema migration and covers the API, hooks, plugin, and proxy through one retrieval path. Option 1 would duplicate security logic in multiple adapters and still allow quarantined records through `get_relevant_context`. Option 2 adds migration and backfill work without improving the boundary.

## Consequences

- The existing unverified `evidence-fastapi-lifespan-events-4ffd9c` record becomes quarantined for automatic injection until verified. Existing confirmed verified-source evidence remains eligible.
- Agent-created evidence remains immediately available through explicit research tools, preserving research flow, but never auto-injects before owner review.
- Prompt injection precision on the bundled plugin set is unchanged because no fixture expected quarantined evidence. Golden retrieval tests use explicit non-strict retrieval and remain unchanged.
- Memory proposals, user-authored inbox captures, project records, standards, and preferences follow their existing rules.
- Future connectors that save external content under a record type other than `evidence` must either use evidence records or extend the provenance policy explicitly. This limitation is documented rather than hidden.
- No schema migration is required.

## Verification

Tests cover predicate behavior, strict exclusion from search and fallback, explicit non-strict visibility with provenance, API strict versus explicit retrieval, evidence save quarantine, owner verification, audit logging, evidence table update, CLI pending and verify, and rejection of unknown or already approved records.

## References

- `docs/SECURITY.md` threat boundaries.
- `docs/EVIDENCE_RESEARCH.md` evidence lifecycle.
- `docs/RETRIEVAL_DESIGN.md` strict prompt injection gating.
