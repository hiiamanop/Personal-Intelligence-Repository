# Phase 5 Report

## Phase

Phase 5, evidence and research.

## Status

Complete on 2026-12-08. Implementation commit `356e6e7`.

## Goal

Give every connected agent a shared research capability. Agents had to be able to find external sources, inspect them safely, preserve citations, and store evidence without turning research results into unapproved personal memory.

## Scope

Included external search, source assessment, safe public fetching, local evidence retrieval, evidence records, citations, API and MCP tools, audit events, and tests. Excluded paid search APIs, academic provider integrations, automatic literature review, and automatic promotion of evidence into personal memory.

## What was built

- An evidence service at `server/evidence.py`.
- A Bing RSS search provider that requires no API key and can be replaced through a provider interface.
- Source assessment for primary, secondary, community, and unknown sources.
- Safe fetching for public HTTP and HTTPS sources with private-address and redirect protection.
- HTML text extraction with a title, publication date, publisher, and 8000-character cap.
- Local evidence retrieval through the existing FTS5 index.
- Evidence records in `08-Evidence` with claim, source, finding, reliability, interpretation, and notes.
- Structured evidence rows in the SQLite evidence table.
- API endpoints for search, fetch, save, list, and record lookup.
- MCP tools for search, fetch, record lookup, and saving references.
- Audit events for evidence saves and MCP calls.

## How it works

`search_external_evidence` searches stored evidence records in the `08-Evidence` domain and the external provider. It deduplicates by URL, labels local and external results, and returns provider errors in an `errors` list instead of hiding them.

`fetch_external_source` validates the URL, resolves the hostname, rejects private and loopback addresses, follows redirects manually with revalidation, and extracts readable text. The result includes the source assessment and a truncation flag.

`save_research_reference` validates the URL, assesses the source, writes a Markdown evidence record, indexes it, and stores structured metadata in the evidence table. The record starts as unverified and does not become personal memory.

Source assessment is heuristic. Official documentation, government, education, arXiv, DOI, ACM, IEEE, Nature, and Science sources are treated as primary. GitHub repository roots are primary with medium reliability. GitHub issue and discussion paths are community. Established publications are secondary. Forums and general community sites are community. Unknown domains stay unknown.

## How to use it

Agents use the MCP tools.

- `search_external_evidence` for local and external results.
- `fetch_external_source` for the readable text of a public source.
- `get_evidence_record` for a saved evidence record.
- `save_research_reference` to store a source, finding, and interpretation.

The HTTP API exposes the same capabilities at

- `POST /evidence/search`
- `POST /evidence/fetch`
- `POST /evidence/references`
- `GET /evidence`
- `GET /evidence/{record_id}`

The first real evidence record is `evidence-fastapi-lifespan-events-4ffd9c`. It covers FastAPI lifespan events from the official documentation and is stored as unverified evidence.

## Verification

- The test suite passed with 37 tests.
- The vault validator reported 13 records with no errors.
- The service health endpoint reported status ok, 13 records, a running watcher, MCP ready, and version 0.5.0.
- A live external search returned official FastAPI documentation and other sources with source assessments.
- A live fetch of the FastAPI lifespan page returned the title, primary source type, high reliability, and extracted text.
- A live evidence save wrote `08-Evidence/evidence-fastapi-lifespan-events-4ffd9c.md`, indexed it, and increased the record count to 13.
- OpenCode used the new evidence tools through the MCP bridge. It searched local and external evidence, read the saved record, and fetched the official source.
- Audit history recorded the evidence save and the MCP calls.

## Decisions and trade-offs

- Bing RSS is the default provider because it needs no API key and works for a personal local system. It is best effort, not a commercial search SLA. The provider interface allows replacement.
- Source assessment is heuristic. It helps the agent judge a source but does not prove a claim.
- Fetching is restricted to HTTP and HTTPS on ports 80 and 443. Private, loopback, link-local, reserved, multicast, and unspecified addresses are rejected. Redirects are revalidated at every hop.
- Text extraction is capped at 8000 characters. The service does not store full page copies; it returns a compact reading view.
- Evidence records are separate from personal memory. They start as unverified and are linked through the evidence domain. The owner can inspect them in Obsidian.
- Saving evidence requires write scope. It does not require memory approval because it does not change personal knowledge.
- No automatic research agent was added. The tools are shared capabilities; the calling agent decides when to research.

## Next phase

Phase 6 evaluates advanced intelligence. It covers semantic retrieval, reranking, specialist agents, writing-style evaluation, and the Personal Intelligence Evaluation Lab. It begins after approval.

## Reading guide

- `docs/EVIDENCE_RESEARCH.md` for the research model, provider, and security.
- `docs/MCP_INTEGRATION.md` for the evidence tools and scopes.
- `docs/OPERATIONS.md` for evidence tool operations.
- `docs/SECURITY.md` for the SSRF and data boundaries.
- `server/evidence.py` for the implementation.
- `server/api.py` for the HTTP surface.
- `tests/test_evidence.py` and `tests/test_mcp_evidence.py` for verified behavior.
