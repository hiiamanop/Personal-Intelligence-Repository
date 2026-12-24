---
id: project-3d-model
title: 3D Model
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-24'
updated: '2026-12-24'
last_verified: '2026-12-24'
review_after: null
sensitivity: private
sources:
- cli:project-new
- conversation:2026-12-24
repo: /Users/ahmad/Projects/3d-model
related: []
tags:
- project
version: 2
---

# 3D Model

## Objective

3D animation workspace at `~/Projects/3d-model`. It contains Bumper Mission Control and Software Engineering Series, with Episode 1 and Episode 2: System Design.

## Status

Active. Claude Code handles the project sessions, and the workspace is now connected to PIR through the `pir` MCP server and global Claude Code instructions.

## Architecture

- `Bumper Mission Control` holds Thena Bumper and Rocket Blender files, Bumper audio, preview images, and rendered MP4s for Reels and Post.
- `Software Engineering Series` holds the episode productions. Each episode has `Source`, `Preview`, scene script Markdown, and working render files.
- Episode 2 keeps scene direction in `scene.md` and intermediate render passes in `.kerja`.

## Constraints

- The workspace is not a Git repository, so PIR project audits do not discover it automatically. Its project record is managed explicitly.
- Episode production uses Blender, generated image sequences, TTS audio, and final MP4 rendering.

## Decisions

- Connect Claude Code to PIR in user scope so project sessions can read context and append work logs.
- Keep the 3D Model project record at `04-Projects/3d-model/project.md` with repository path `/Users/ahmad/Projects/3d-model`.

## Lessons

No PIR lessons recorded yet.

## Next milestone

Continue Episode 2 production and record future work logs through PIR.

## Work log

### 2026-12-24 — Create project record and connect Claude Code to PIR

- Goal. Explain why 3D Model memory was absent from Obsidian, add a PIR project record, and connect PIR to Claude Code.
- Actions.
  - Identified that 3D Model runs in Claude Code and is not a Git repository, so PIR had no project record for it.
  - Created the 3D Model project record with repository path `/Users/ahmad/Projects/3d-model`.
  - Added the PIR stdio MCP server to Claude Code user scope and global instructions in `~/.claude/CLAUDE.md`.
  - Mirrored the Claude Code integration note into the PIR vault.
- Decisions.
  - Use the same `pir-mcp` stdio bridge as OpenCode, configured at user scope in Claude Code.
  - Use global `CLAUDE.md` plus MCP tools because the `pir-always` plugin is OpenCode-only.
- Evidence.
  - `claude mcp list` and `claude mcp get pir` report connected over stdio.
  - PIR project list includes `project-3d-model`.
- Next. Restart existing Claude Code sessions and use PIR tools for context and work logs.
