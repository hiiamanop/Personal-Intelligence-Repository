# ADR 0009. Local Prompt Hooks for Multiple Agent Clients

Option 2 now has a first opt-in OpenAI Chat Completions slice in ADR 0010. The hook adapter decision remains unchanged.

## Context

ADR 0008 improved retrieval precision, but automatic per-prompt injection existed only in the OpenCode plugin. the owner asked for automatic injection across other AI agent clients.

Automatic injection requires an extension point in the agent harness before the model request is sent. MCP is a tool protocol. It lets an agent request context, but it cannot push context into the request on its own. Agent clients differ in the hook events they expose.

Research on 2026-12-24 found these pre-prompt hooks. Claude Code has `UserPromptSubmit` with `hookSpecificOutput.additionalContext`. Codex has `UserPromptSubmit` with `additionalContext` from hook scripts. Gemini CLI has `BeforeAgent` with `hookSpecificOutput.additionalContext`. Cursor's `beforeSubmitPrompt` can observe or block a prompt but cannot inject context. Some clients have no pre-prompt hook at all.

## Options

1. Add one shared local hook executable and configure it per compatible client.
2. Run a local model proxy that intercepts and rewrites every model request.
3. Keep automatic injection only in OpenCode and rely on explicit MCP tool calls elsewhere.

## Decision

Adopt option 1. Add the `pir-hook` console script in `server/hook.py` and document adapters for Claude Code, Codex, and Gemini CLI.

The hook reads client hook JSON from stdin, keeps the prompt text, removes fenced code blocks, caps the prompt at 1200 characters, calls the local authenticated `/retrieve` endpoint with `strict: true`, `fallback: false`, and `limit: 5`, and emits the client-specific JSON envelope. Claude Code and Codex receive `UserPromptSubmit`. Gemini CLI receives `BeforeAgent`. The injected block matches the OpenCode plugin format and uses server snippets.

The adapter stays fail-open. Invalid input, errors, timeouts, missing tokens, and empty result sets produce exit 0 with no stdout. It reads the local token file itself, never logs prompts or writes adapter logs, and omits the `X-PIR-Tool` audit header so prompts are not stored in the audit log. It ignores project `.env` files and disables HTTP proxy environment handling, so an untrusted working directory cannot redirect the endpoint or token path.

Option 2 is deferred and not part of this change. A local model proxy would sit between any agent and its model provider, rewrite requests, forward credentials, and handle provider-specific streaming and tool calls. It could cover more clients that allow a custom base URL but creates a larger security and reliability surface. It needs a separate ADR and measured need. Option 3 was rejected because clients with hooks can support the same automatic behavior safely.

## Scope

- Includes per-prompt context injection for Claude Code, Codex, and Gemini CLI through one executable.
- Includes fixture tests for all output formats, strict request payload, headers, snippet rendering, block caps, and fail-open behavior.
- Includes installation snippets in `docs/HOOK_INTEGRATION.md`.
- Does not include Cursor or clients without a pre-prompt hook.
- Does not include session bootstrap, capture reminders, or work log reminders for the new clients.
- Does not include a model proxy.

## Consequences

- One Python adapter covers the three documented prompt hook protocols without duplicating retrieval logic.
- The adapter was exercised manually against the running local service. Claude Code is installed locally, so its hook config can be added and verified directly after merge. Codex and Gemini CLI are not installed on this Mac, so their adapters are verified by tests against the documented schemas until a client is installed. This change does not edit user client configuration files itself.
- The adapter duplicates the small prompt normalization and rendering format used by the OpenCode TypeScript plugin. The constants and envelope behavior are covered by tests.
- Clients without prompt hooks continue using explicit MCP tools or project instructions.

## References

- Claude Code hooks guide, https://code.claude.com/docs/en/hooks-guide
- Codex hooks, https://developers.openai.com/codex/hooks
- Gemini CLI hooks reference, https://geminicli.com/docs/hooks/reference
- Cursor hooks, https://cursor.com/docs/hooks
