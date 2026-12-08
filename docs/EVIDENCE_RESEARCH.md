# Evidence and Research

## Purpose

PIR must be able to retrieve external information when stored knowledge is insufficient. Research is a first-class runtime capability, not an afterthought. The system must distinguish source findings from interpretation, preserve provenance, and acknowledge uncertainty.

## When to research

Research is appropriate when the task needs current information, a claim can change and materially affects a decision, an assumption must be verified, or the stored knowledge is incomplete or outdated.

Research is unnecessary for stable, well-established knowledge that is already clear and low-risk.

## Source hierarchy

1. Primary sources. Official documentation, specifications, legislation, original research, datasets, and direct statements.
2. Reputable secondary sources. Systematic reviews, established publications, and expert analysis.
3. Community sources. GitHub issues, forums, and practitioner reports. Use these as signals, not final truth.

## Research workflow

1. State what information is missing.
2. Decide whether external research is necessary.
3. Choose the source types.
4. Search with targeted queries.
5. Open the original source when possible.
6. Check publication date and version.
7. Extract the relevant finding.
8. Separate the finding from interpretation.
9. Verify important claims with an independent source.
10. Record citations and access dates.
11. Store reusable evidence when it has long-term value.
12. If reliable information cannot be found, say so.

## Evidence record

```markdown
---
id: evidence-example
title: Example evidence record
domain: 08-Evidence
record_type: evidence
confidence: confirmed
verification: verified-source
created: 2026-12-08
updated: 2026-12-08
sensitivity: general
sources:
  - https://example.com/source
related: []
tags: [evidence]
version: 1
---

# Claim

The claim being supported.

# Source

Title, publisher, author, URL, publication date, retrieval date.

# Finding

The relevant excerpt or finding, kept separate from interpretation.

# Reliability

Primary, secondary, or community. High, medium, low, or unknown.

# Interpretation

What the finding means for the task.

# Uncertainty

What remains unclear or unverified.
```

## Research context versus permanent knowledge

A research result is not automatically a personal memory. Distinguish four cases.

- Temporary context that is useful only for the current task.
- Reusable domain knowledge that may become a knowledge record.
- Evidence that supports an existing personal record.
- Explicitly approved long-term knowledge.

Only the last case enters the personal knowledge base as a confirmed record.

## Source quality

- Prefer official documentation over tutorials.
- Prefer the original paper over a summary.
- Check whether the source is current.
- Check whether the source applies to the relevant version or jurisdiction.
- Check whether the claim is the author's finding or the author's opinion.
- Do not treat search snippets or AI summaries as sufficient evidence for important claims.

## Tools

The initial evidence layer can use the following.

- `websearch` and `webfetch` for general research.
- Context7 for current library and API documentation.
- GitHub MCP for repository evidence, issues, and code.
- Google Workspace CLI later, when the owner enables it.

The architecture must not depend on one search provider. The evidence service should expose a provider interface.

## Prohibitions

- Do not invent URLs, quotes, numbers, or findings.
- Do not claim to have searched when no search was performed.
- Do not attribute an unsupported claim to a source.
- Do not present an assumption as a fact.
- Do not hide uncertainty behind confident language.
- Do not store research results as personal memory without review.

## Failure handling

- If no reliable source is found, report the gap.
- If sources conflict, present both and explain the difference.
- If a source is inaccessible, say so and use the best available alternative with a lower confidence.
- If the task depends on a current fact that cannot be verified, do not guess.
