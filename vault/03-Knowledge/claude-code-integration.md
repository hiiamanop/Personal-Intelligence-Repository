---
id: integration-claude-code
title: Claude Code Integration
domain: 03-Knowledge
record_type: knowledge
confidence: confirmed
verification: verified-tools
created: 2026-12-24
updated: 2026-12-24
last_verified: 2026-12-24
review_after: null
sensitivity: private
sources:
  - conversation:2026-12-24
  - claude mcp list
related:
  - integration-github
  - integration-google-workspace
tags:
  - integration
  - claude-code
  - mcp
  - pir
version: 1
---

# Claude Code Integration

## Decision

Connect Claude Code to PIR through the local `pir` MCP server in user scope, so Claude Code sessions can use PIR context and record project work logs.

## Setup

- Added the MCP server to `~/.claude.json` with `claude mcp add --scope user --transport stdio pir -- /Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-mcp`.
- Added global Claude Code instructions at `~/.claude/CLAUDE.md` covering session-start project context, project record creation, relevant context lookup, end-of-session work logs, memory proposals, and mirroring interim memory into the vault.
- The existing 3D Model workspace at `/Users/ahmad/Projects/3d-model` is not a Git repository, so it was invisible to `pir project audit`. It now has a PIR project record at `04-Projects/3d-model/project.md`.

## Status

Verified on 2026-12-24 with `claude mcp list` and `claude mcp get pir`. The server reports connected over stdio using the local bridge.

## Usage

Existing Claude Code sessions must be restarted or reloaded to pick up the new MCP server and global instructions. New sessions can call the `pir` tools directly. The stdio bridge reads the local PIR API token itself, so the token is never placed in Claude Code settings or chat.

## Relationship to OpenCode

OpenCode uses the `pir-always` plugin for automatic context injection and capture reminders. Claude Code uses the global `CLAUDE.md` instructions plus the `pir` MCP tools, so the session agent calls PIR explicitly at the start and end of project work.
