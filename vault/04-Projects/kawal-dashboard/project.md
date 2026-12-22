---
id: project-kawal-dashboard
title: Kawal Dashboard
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-22'
updated: '2026-12-22'
last_verified: '2026-12-22'
review_after: null
sensitivity: private
sources:
- cli:project-new
- repo:README.md
repo: /Users/ahmad/Projects/kawal-dashboard
related: []
tags:
- project
- rust
- dashboard
version: 2
---

# Kawal Dashboard

## Objective

KAWAL City Operations Dashboard. A Laravel Rust application for one-city municipal complaint operations. It intakes complaints, deterministically routes valid complaints to responsible agencies, tracks SLA deadlines, and records reassignments, status changes, and follow-ups in an audit trail.

## Status

Active. Runs as a Rust and Axum application with SQLite and an Inertia React interface built with TypeScript, Tailwind CSS, and Vite.

## Architecture

- Rust with Axum and Tokio, SQLite storage, and Inertia React with TypeScript, Tailwind CSS, and Vite.
- One dashboard per city or regency with agencies, category mappings, SLA policies, tickets, and audit events isolated by `jurisdiction_id`.
- Deterministic Rust routing for `EXECUTE`, `REQUEST_CLARIFICATION`, `ESCALATE_TO_HUMAN`, and `REJECT_IGNORE` with stored reason codes and decision traces.
- City operations board with status lanes, grouping, filters, saved views, backlog, reports, Pulse metrics, and a ticket drawer.

## Constraints

- No external government dispatch or outbound citizen messaging is implemented.
- Initial setup uses SQLite at `storage/app/database.sqlite`. Copy `.env.example` to `.env` and never commit `.env` or secrets.
- Role boundaries separate city admins, agency operators, and viewers.

## Decisions

- Use fully Rust application and Axum with SQLite storage.
- Use deterministic routing with stored reason codes and decision traces.

## Lessons

No PIR lessons recorded yet.

## Next milestone

See the dashboard implementation and deployment records in the KAWAL repository.

## Work log

### 2026-12-22 — Initial project record

- Goal. Give the Kawal Dashboard repository a PIR project record.
- Actions.
  - Created the PIR project record with repository path `/Users/ahmad/Projects/kawal-dashboard`.
  - Captured the objective, architecture, constraints, and decisions from README.md.
- Evidence.
  - README.md describes the Rust application, routing model, and dashboard features.
- Next. Append project work logs from future sessions.
