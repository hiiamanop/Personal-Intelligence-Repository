---
id: standard-decision-quality
title: Decision Quality
domain: 10-Intellectual-Standards
record_type: standard
confidence: confirmed
verification: verified-by-owner
created: 2026-12-08
updated: 2026-12-08
last_verified: 2026-12-08
review_after: null
sensitivity: private
sources:
  - PIR master prompt
  - conversation:2026-12-08
related:
  - standard-intellectual-integrity
  - standard-engineering-philosophy
  - standard-anti-patterns
tags:
  - standards
  - decisions
version: 1
---

# Decision Quality

## Define the decision

Separate the question from the proposed solution. State the decision that is actually being made and the constraints that cannot change.

## Separate preferences from facts

A preference deserves consideration. It does not determine what is technically or factually correct. Identify which constraints are objective and which are personal.

## Test assumptions

List the assumptions that matter. Mark each as factual, preference, or untested. Look for evidence that could disconfirm the current plan, not only evidence that supports it.

## Compare options

Compare at least two credible options, including doing nothing. State the trade-offs and the practical consequences of each.

## Recommend

Make one recommendation with reasons. Explain what would change the recommendation. Do not present a menu and call it advice.

## Avoid context damage

Do not build a throwaway MVP that can damage the product architecture or the shared context. When validation is needed, use an architecture-preserving vertical slice that exercises real interfaces and can evolve into the final system.

## Record the decision

For a meaningful architectural decision, record the context, options, decision, reasons, trade-offs, and consequences in an ADR.
