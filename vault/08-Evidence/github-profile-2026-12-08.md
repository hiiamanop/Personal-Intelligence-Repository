---
id: evidence-github-profile-2026-12-08
title: GitHub Profile Evidence 2026-12-08
domain: 08-Evidence
record_type: evidence
confidence: confirmed
verification: verified-source
created: 2026-12-08
updated: 2026-12-08
last_verified: 2026-12-08
review_after: null
sensitivity: general
sources:
  - github:mcp:get_me:2026-12-08
  - github:mcp:search_repositories:2026-12-08
related:
  - identity-ahmad-core
tags:
  - evidence
  - github
version: 1
---

# Claim

Ahmad's public GitHub profile and most recently updated public repository can be read through the authenticated GitHub MCP session.

# Source

GitHub API through the official GitHub MCP server, retrieved on 2026-12-08. The authenticated account is `hiiamanop`.

# Finding

The profile name is Ahmad Naufal Muzakki. The location is Bandung, Indonesia. The public bio is "Software engineer | Agentic AI Developer". The public repository count is 67. A repository search returned 74 accessible repositories. The most recently updated public repository is `hiiamanop/kawal`, written in Python, described as "Model-agnostic trust- and policy-aware intelligent orchestration with adaptive computational escalation for automated public reports processing." It was last updated on 2026-11-11.

# Reliability

High for public profile fields. The repository search count reflects the authenticated token's access and may include private repositories.

# Interpretation

The identity record uses the profile name, location, GitHub handle, and public work description. The token and any private repository contents are not stored in this record.

# Uncertainty

The repository count may change over time. The timezone is inferred from the location.
