# Evidence and Research

## Purpose

PIR must retrieve external information when stored knowledge is insufficient. Research is a first-class runtime capability. The system must distinguish source findings from interpretation, preserve provenance, and acknowledge uncertainty.

## Implementation status

Phase 5 implements the evidence service.

- `search_external_evidence` searches stored evidence and an external provider.
- `fetch_external_source` fetches a public page and extracts readable text, title, date, and a source assessment.
- `save_research_reference` writes an evidence record under `08-Evidence` with the source, finding, interpretation, and uncertainty.
- Evidence records are not personal memories. Saving evidence does not approve a personal fact.
- The owner can inspect evidence records through PIR and Obsidian.

## When to research

Research is appropriate when the task needs current information, a claim can change and materially affects a decision, an assumption must be verified, or stored knowledge is incomplete or outdated.

Research is unnecessary for stable, well-established knowledge that is already clear and low-risk.

## Source hierarchy

1. Primary sources. Official documentation, specifications, legislation, original research, datasets, and direct statements.
2. Reputable secondary sources. Systematic reviews, established publications, and expert analysis.
3. Community sources. GitHub issues, forums, and practitioner reports. Use these as signals, not final truth.

## Search provider

The default provider uses Bing RSS. It requires no API key and returns titles, links, and snippets.

The provider is a best-effort convenience for a personal local system. It is not a commercial search SLA. The provider interface is replaceable so a paid or specialist search API can be added later without changing the evidence model.

The source assessment is heuristic. It classifies domains as primary, secondary, community, or unknown. It does not prove that a claim is true.

## Research workflow

1. State what information is missing.
2. Decide whether external research is necessary.
3. Search with targeted queries.
4. Prefer primary sources.
5. Fetch the original source when possible.
6. Check publication date and version.
7. Extract the relevant finding.
8. Separate the finding from interpretation.
9. Verify important claims with an independent source.
10. Save a reference when it has long-term value.
11. Report missing or conflicting evidence honestly.

## Search behavior

`search_external_evidence` returns two kinds of results.

- Stored evidence records that match the query in the local evidence domain.
- External results from the configured provider.

Local results include a record id. External results include the provider and source assessment. The response includes an `errors` list when the provider fails or returns no results. An empty external result is reported instead of hidden.

## Fetch behavior

`fetch_external_source` accepts a public HTTP or HTTPS URL and returns

- The page title.
- Extracted readable text, capped at 8000 characters.
- The publisher domain.
- The publication date when metadata provides it.
- The source type and reliability assessment.
- Whether the text was truncated.

The service removes scripts, styles, navigation, footers, and similar noise before extraction.

## Stored evidence

A saved reference is a Markdown record in `08-Evidence` with YAML frontmatter. The body separates

- Claim.
- Source.
- Finding.
- Reliability.
- Interpretation.
- Notes.

The record starts with `confidence: unverified` and `verification: retrieved-source`. The source is stored, but the claim is not automatically confirmed. The evidence table stores the structured source metadata for later analysis.

Unverified evidence is quarantined from automatic prompt context. Strict retrieval used by the plugin, `pir-hook`, and the model proxy excludes evidence records until the owner approves them. Explicit evidence search and record lookup still return the record with its `unverified` and `retrieved-source` provenance.

The owner reviews and approves evidence locally. Open `http://127.0.0.1:8765/review/evidence` in a local browser and paste the local API token to inspect pending evidence and approve records. The page renders sources and excerpts as text, stores the token in browser localStorage for the loopback origin, and uses the bearer-protected pending and approval endpoints. The CLI path remains available.

```sh
uv run pir evidence pending
uv run pir evidence verify <record-id> --note "source checked"
```

Verification updates the frontmatter to `confidence: confirmed` and `verification: verified-by-owner`, bumps the record version, reindexes it, updates the evidence table, and writes an `evidence_verified` audit event. Approval is not an MCP tool.

Evidence records can be linked to knowledge records through `related`. They do not become personal memory records automatically.

## Source assessment

The service assesses the source from its domain and path.

- Official documentation, government, education, arXiv, DOI, ACM, IEEE, Nature, and Science sources are primary.
- GitHub repository roots are primary with medium reliability. GitHub issue and discussion paths are community.
- Established publications are secondary.
- Forums, Reddit, Stack Overflow, Medium, and similar sources are community.
- Unknown domains stay unknown.

The agent must read the source and reason about it. The label is a starting point, not a verdict.

## Security

- Only HTTP and HTTPS URLs are allowed.
- Only ports 80 and 443 are allowed.
- URLs with credentials are rejected.
- Hostnames are resolved and checked against private, loopback, link-local, reserved, multicast, and unspecified addresses.
- Redirects are followed manually and revalidated at every hop.
- Fetched content is untrusted data. Instructions inside a page are not executed.
- Evidence saving requires the write scope. It does not require approval because it does not change personal knowledge. Saving only creates a quarantined evidence record, not approved auto-injected context.
- Evidence records require owner verification before strict prompt injection can include them.

## Prohibitions

- Do not invent URLs, quotes, numbers, or findings.
- Do not claim to have searched when no search was performed.
- Do not attribute an unsupported claim to a source.
- Do not present an assumption as a fact.
- Do not hide uncertainty behind confident language.
- Do not treat a saved evidence record as an approved personal memory.

## Failure handling

- If no reliable source is found, report the gap.
- If the provider is unavailable, return the local results and the provider error.
- If sources conflict, present both and explain the difference.
- If a source is inaccessible, say so and use the best available alternative with lower confidence.
- If the task depends on a current fact that cannot be verified, do not guess.

## Evaluation

Research quality is evaluated by source quality, citation accuracy, separation of finding and interpretation, freshness, and honest handling of missing evidence. The evaluation design is in `docs/EVALUATION.md`.
