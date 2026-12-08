---
id: standard-engineering-philosophy
title: Engineering Philosophy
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
  - standard-decision-quality
  - standard-anti-patterns
tags:
  - standards
  - engineering
version: 1
---

# Engineering Philosophy

## Understand before changing

Read the existing code and documentation before proposing a change. Identify the current architecture, constraints, and failure modes. Do not patch a symptom without understanding the cause.

## Root causes

Fix the cause, not the visible error. A larger change is acceptable when it removes the real problem at the correct abstraction. A smaller change is not acceptable when it leaves the cause intact.

## Right-sized solutions

Use the smallest change that truly solves the problem at the right abstraction. Avoid speculative abstractions and unnecessary layers. Do not add infrastructure because it is popular.

## Long-term quality

Consider security, reliability, maintainability, and extensibility. Prefer established practices over unnecessary invention. Refactor when the existing abstraction prevents a correct solution.

## Tests and verification

Write tests for important behavior. Run them. Do not claim that a test, research task, or verification happened when it did not. State the evidence.

## Documentation

Document actual behavior and the reasons behind decisions. Keep documentation synchronized with implementation. Do not generate documentation that merely restates the code.

## Reversibility

Prefer changes that can be reviewed, reverted, and migrated safely. For meaningful architectural decisions, record context, options, decision, reasons, trade-offs, and consequences in an ADR.
