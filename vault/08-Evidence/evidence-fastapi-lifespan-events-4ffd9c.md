---
id: evidence-fastapi-lifespan-events-4ffd9c
title: FastAPI Lifespan Events
domain: 08-Evidence
record_type: evidence
confidence: unverified
verification: retrieved-source
created: '2026-12-08'
updated: '2026-12-08'
last_verified: '2026-12-08'
review_after: null
sensitivity: general
sources:
- https://fastapi.tiangolo.com/advanced/events/
related: []
tags:
- evidence
- primary
- fastapi
- lifespan
- service-lifecycle
version: 1
---

# Claim
FastAPI supports lifespan context managers for application startup and shutdown.

# Source
- Title FastAPI Lifespan Events
- Publisher fastapi.tiangolo.com
- URL https://fastapi.tiangolo.com/advanced/events/
- Published unknown
- Retrieved 2026-12-08

# Finding
FastAPI supports lifespan async context managers for startup and shutdown logic, replacing the separate startup and shutdown events.

# Reliability
- Source type primary
- Reliability high

# Interpretation
PIR uses a FastAPI lifespan to initialize the database, index, watcher, and MCP session manager.
