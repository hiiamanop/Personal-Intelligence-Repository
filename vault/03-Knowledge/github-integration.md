---
id: integration-github
title: GitHub Integration
domain: 03-Knowledge
record_type: knowledge
confidence: confirmed
verification: verified-tools
created: 2026-12-08
updated: 2026-12-22
last_verified: 2026-12-08
review_after: null
sensitivity: private
sources:
  - official GitHub MCP docs
  - official OpenCode MCP docs
  - conversation:2026-12-08
related:
  - integration-google-workspace
tags:
  - integration
  - github
  - mcp
version: 1
---

# GitHub Integration

## Decision

Use GitHub's official remote MCP server in read-only mode with a fine-grained personal access token.

The endpoint is `https://api.githubcopilot.com/mcp/readonly`.

The enabled toolsets are `context`, `repos`, `issues`, and `pull_requests`.

Authentication uses the header `Authorization: Bearer {env:GITHUB_PERSONAL_ACCESS_TOKEN}`.

OAuth is disabled in OpenCode because GitHub does not support dynamic client registration for this flow. A personal access token is the reliable path.

## Owner decision

Ahmad explicitly chose access to all of his GitHub repositories on 2026-12-08. This is a recorded risk acceptance. Do not ask again which repositories to include. The token should still be read-only and should be limited to the permissions needed for the enabled toolsets.

## Status

The token is installed and the MCP server is connected in read-only mode.

Verified on 2026-12-08 with `get_me` and `search_repositories`. The authenticated account is `hiiamanop`. The repository search returned 74 accessible repositories.

## Setup

1. Create a fine-grained personal access token at `https://github.com/settings/personal-access-tokens/new`.
2. Select all repositories.
3. Grant read-only permissions for Contents, Metadata, Issues, Pull requests, and optionally Actions.
4. Run `~/.local/bin/setup-github-mcp.sh` in Terminal.app, not inside OpenCode, because the script restarts the background service.
5. The script prompts for the token with hidden input and stores it in the OpenCode service environment.
6. Reopen OpenCode or start the service again.
7. Tell the agent the token is installed. The agent will enable the server and verify it with `mcp list`.

## Security

The token is never placed in `opencode.json` or memory. The token is read by the MCP client process. The model does not need to see it.

The token is stored in the local OpenCode service configuration with file permissions 0600. The agent runtime can read the environment, so the token scope must stay minimal. A stronger boundary would use a local broker backed by Keychain.

Start read-only. Add write tools only after a concrete need.

## Verification

The check succeeded on 2026-12-08. `mcp list` shows `github connected`, `get_me` returned the authenticated account, and a read-only repository search succeeded.
