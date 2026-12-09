---
id: project-markisha
title: Markisha
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-09'
updated: '2026-12-09'
last_verified: '2026-12-09'
review_after: null
sensitivity: private
sources:
- cli:project-new
repo: /Users/ahmad/Projects/markisha
related: []
tags:
- project
version: 1
---

# Markisha

## Objective

Smart parking for ITB Ganesha faculty lots. Camera-based slot detection, public availability web and screens, Telegram notifications for officers, and an admin dashboard for UPT K3L.

## Status

Active. The contract-first monorepo is in place. PR #5 merged to `main` as `d2868d5` on 2026-12-09. The repository delivery log records the merged work through SCRUM-25.

## Architecture

- pnpm monorepo with generated contracts shared by every service.
- `packages/contracts` is the source of truth, with OpenAPI, JSON Schema, examples, and generated TypeScript and Pydantic models.
- `apps/api` is a Fastify service for health, public lots, display and SSE, ingest, officer actions, and admin auth and configuration.
- `apps/web` is a Next.js App Router app for the public page, kiosk display, and admin dashboard.
- `services/detector` is a Python detector managed with uv. It currently exposes a stub CLI.
- Optional local Postgres runs through `infra/docker-compose.yml`.
- CI validates the contract on pull requests.

## Constraints

- Node.js 26 and the pinned pnpm version.
- Python 3.14 for the detector.
- Contract lint, validation, generation, and check must pass.
- Jira boards hide `Done` items by default, so the delivery log is the durable archive.

## Decisions

- Use a contract-first monorepo so the API, web app, and detector share one payload source.
- Use a Telegram bot for officer notifications.
- Record every reviewed pull request in `docs/delivery-log.md` and label the Jira ticket with `artifact`.

## Lessons

- A Jira board is a work-in-progress view, not an archive. Keep a delivery log for completed work.
- Contract changes require the full bundle, validate, generate, and check sequence.

## Next milestone

Not defined in the PIR record. The repository delivery log is the source of current work, and the remaining PRD scope continues there.

## Work log

### 2026-12-09 — Record reconciliation

- Goal. Bring Markisha into PIR with an accurate project record.
- Actions.
  - Read the repository README, PRD headings, ADRs, and delivery log.
  - Recorded the architecture, constraints, decisions, and delivered work through PR #5.
- Evidence.
  - `README.md` documents the monorepo, scripts, and folder map.
  - `docs/delivery-log.md` records the merged work through SCRUM-25 and commit `d2868d5`.
- Next. Keep this record aligned with the repository delivery log.
