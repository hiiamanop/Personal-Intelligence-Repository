# ADR 0012. Local Browser Review for Quarantined Evidence

## Context

ADR 0011 keeps unapproved external evidence out of automatic prompt context. The owner approves a quarantined record with `pir evidence verify`. That command works, but requiring a separate CLI invocation for every pending record creates friction during normal agent sessions.

The quarantine boundary still matters. An agent must not gain approval authority through an MCP tool. Approval should remain a local owner operation, and the public default must keep saving external evidence as unverified.

## Decision

Add a local browser review path while keeping the CLI.

- `GET /evidence/pending` lists evidence records that still require owner approval. It uses the existing bearer authentication and the `list_pending_verification` query.
- `POST /evidence/{record_id}/verify` approves one record through `EvidenceService.verify_reference`. Approval writes `confidence: confirmed`, `verification: verified-by-owner`, bumps the record version, reindexes it, updates the evidence table, and records an `evidence_verified` audit event with actor `owner`. It uses the existing bearer authentication.
- `GET /review/evidence` returns a self-contained HTML, CSS, and JavaScript page. It contains no record data. Responses use `Cache-Control: no-store`, a restrictive content security policy, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: no-referrer`.
- The review page asks the owner for the local API token, keeps it in browser localStorage for the loopback origin, loads pending records from `/evidence/pending`, and posts approval to `/evidence/{record_id}/verify`. Record text and sources are rendered with DOM text nodes, not HTML injection.
- The `pir-always` plugin fetches `/evidence/pending` during session bootstrap and points the owner to `http://127.0.0.1:8765/review/evidence`. Its prompt tells the agent not to approve evidence itself.
- The `pir evidence pending` and `pir evidence verify` commands remain supported with the same verification behavior.

No approval endpoint is added to MCP. Saving external evidence still produces `confidence: unverified` and `verification: retrieved-source` under the default configuration.

## Options considered

1. Keep only the CLI approval path.
2. Add a local browser page that uses the existing bearer-protected API.
3. Add a separate approval token for browser endpoints.
4. Expose evidence approval as an MCP tool.

Option 2 was adopted. Option 1 leaves the friction that motivated the change. Option 3 adds another secret file and setup step for a loopback service that already uses one owner token. Option 4 would let an agent approve the evidence it saved and break the quarantine boundary. The bearer token is already a local owner credential. Keeping approval out of the MCP tool list preserves the agent boundary without adding a second credential.

## Consequences

- The owner can review pending evidence with sources and excerpts in a browser and approve it without running a CLI command.
- The static review page exposes no vault data without the bearer token. Pending and approval endpoints require the token, and cross-origin pages cannot read the token or attach it to requests.
- Any local process that can read the bearer token can still call the approval endpoints. This matches the existing local trust boundary for CLI access. Remote pages and MCP clients do not receive the token.
- The browser stores the token in localStorage for the loopback origin. The page avoids script and HTML injection by rendering all record fields as text.
- Quarantine remains the default. Approval is not an MCP tool.

## Verification

Tests cover the static review page and its headers, absence of record data in the HTML, unauthorized pending and approval requests, pending listing, approval success and duplicate rejection, audit actor and note, strict retrieval after approval, and default-off secure behavior. The full suite reports 124 passed.

## References

- ADR 0011 external evidence quarantine.
- `docs/SECURITY.md` threat boundaries.
- `docs/EVIDENCE_RESEARCH.md` evidence lifecycle.
- `docs/OPERATIONS.md` review page and plugin bootstrap.
- `docs/MCP_INTEGRATION.md` MCP tool boundary.
