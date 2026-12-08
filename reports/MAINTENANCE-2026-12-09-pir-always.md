# Maintenance Note. Always-On PIR in OpenCode

## Date

2026-12-09.

## Purpose

Ahmad wants PIR context applied to every OpenCode interaction, not only when the agent decides to call a tool.

## What changed

- Added the `pir-always` OpenCode plugin at `plugins/pir-always`.
- Loaded the plugin globally through `~/.config/opencode/opencode.json`.
- Added the `fallback` field to the retrieval request so the plugin can request strict matches only.
- Updated the global working contract and the integration, operations, and security documents.

## How it works

The plugin registers a `context` hook. On each model request it reads the latest user message, removes common Indonesian and English stopwords, and calls the local PIR retrieval API with `fallback: false`.

If relevant records exist, it injects a compact `<pir_context>` system block. The block contains at most five records and about 4200 characters. Each record includes its id, title, domain, confidence, sensitivity, provenance, and a trimmed content excerpt.

The plugin caches results by session and cleaned query for five minutes. It fails open with a two-second timeout. If PIR is unavailable or no records match, the prompt continues without injected context.

Restricted records are excluded by default. The plugin logs injection counts to `~/Library/Logs/PIR/plugin.log` and does not log prompt text.

## Verification

- The global OpenCode configuration is valid JSON.
- The plugin loaded and logged its startup.
- The plugin injected five records and about 4218 characters into a live model request.
- The PIR service reported version 0.6.1 with 16 records and a running watcher.
- The test suite passed with 40 tests.
- The PIR MCP server remained connected.

## Boundaries

This guarantees always-on context for OpenCode because the plugin hooks the model context. Claude Code and Codex do not use OpenCode plugins. They can still use the PIR MCP tools, but always-on injection for those harnesses would require a separate hook, proxy, or gateway.

The plugin does not store raw prompts in PIR. It sends a cleaned query to the local service for retrieval. The model provider still receives the original prompt plus the injected context.

## Trade-offs

- Every model request now adds a local retrieval call and, when records match, a context block. This adds latency and tokens.
- The hook is fail-open. A PIR outage does not block conversation, but it also means context may be absent.
- The context is compact and relevance-filtered, but it can still include records that are only partially relevant. The cache and the five-record limit keep the cost bounded.
- Restricted records stay excluded by default because automatically injecting all restricted content into every prompt would broaden exposure too much.

## Follow-up from the live demo

The first Indonesian demonstration query fell back to recent records because the vault is written in English and FTS5 is lexical. A small Indonesian to English query expansion map was added in `server/query_expansion.py`, together with Indonesian domain hints in the reranker. The same query now returns the decision and integrity standards.

The English golden set metrics stayed the same. The test suite passed with 42 tests. The service version is 0.6.2.

## Next

Monitor `~/Library/Logs/PIR/plugin.log` and the quality of answers. If irrelevant context appears often, reduce the record limit or add a stronger relevance threshold. No new phase is defined.
