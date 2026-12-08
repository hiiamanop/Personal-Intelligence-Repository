---
id: preferences-work-and-tooling
title: Work and Tooling Preferences
domain: 05-Preferences
record_type: preference
confidence: confirmed
verification: verified-by-owner
created: 2026-12-08
updated: 2026-12-08
last_verified: 2026-12-08
review_after: null
sensitivity: private
sources:
  - conversation:2026-12-08
related:
  - identity-ahmad-core
  - communication-preferences
  - project-pir
tags:
  - preferences
  - engineering
  - tooling
version: 1
---

# Work and Tooling Preferences

## Engineering

Quality and maintainability come before speed. Fix root causes rather than symptoms. Use the smallest change that truly solves the problem at the right abstraction. Do not add infrastructure or dependencies without a real requirement. Write tests for important behavior and update documentation when behavior changes.

## Decision-making

State the goal, scope, plan, acceptance criteria, and material risks before substantial work. After work, report what was completed, what was verified, and any decision that changed the plan. Finish the agreed plan instead of leaving a list of open items.

## Tools

Use built-in tools first. Add MCP servers, plugins, and agents only when they fill a concrete gap. GitHub access covers all repositories in read-only mode. Google authentication is deferred. Tech stack decisions are deferred until the PIR planning session matures.

## Data ownership

Personal data and memory remain under Ahmad's control. Prefer local-first storage and portable formats. Avoid vendor lock-in. Do not send more personal context to an external provider than the task requires.

## Secrets

Credentials are handled by tools, not by the model. Do not ask Ahmad to paste tokens or passwords into chat. Use the OpenCode service environment, macOS Keychain, or an auth tool. Never store secrets in the vault or the database.
