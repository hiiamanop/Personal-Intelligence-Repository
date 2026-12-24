# Prompt Hook Integration

Prompt hooks let supported agent clients ask the local PIR service for context after a prompt is submitted and before the model sees it. The shared adapter is `.venv/bin/pir-hook`.

The adapter reads one hook payload from stdin, keeps the prompt text, strips fenced code blocks, caps the prompt at 1200 characters, calls `POST /retrieve` with `strict: true` and `fallback: false`, and writes the client's expected JSON output. It uses the same compact `<pir_context>` block and passage snippets as the OpenCode plugin. It excludes restricted records, reads the bearer token from the local token file without exposing it to the client or model, and sends no `X-PIR-Tool` header so prompts are not written to the audit log.

Failures are silent and exit 0. A missing token, unreachable service, timeout, invalid input, or empty retrieval result produces no output so the prompt continues normally. Hook commands run with the session project as the working directory. The adapter ignores project `.env` files and disables HTTP proxy environment handling for the loopback request, so a repository cannot redirect the token path or destination endpoint.

## Coverage

| Client | Hook event | Adapter status |
| --- | --- | --- |
| OpenCode | `pir-always` plugin | Existing native plugin |
| Claude Code | `UserPromptSubmit` | Supported. Manual adapter call verified against the local service. Client hook configuration must be installed |
| Codex | `UserPromptSubmit` | Supported by fixture tests. Requires Codex install and `/hooks` trust review |
| Gemini CLI | `BeforeAgent` | Supported by fixture tests. Requires Gemini CLI install |
| Cursor | `beforeSubmitPrompt` | Not supported because the event cannot inject context |
| Agents without a prompt hook | none | Use MCP tools or rules explicitly, not automatic injection |

The adapter does not implement session bootstrap, session capture reminders, or work log reminders for these clients. Those remain explicit MCP calls or client instruction files. A future adapter can add session-start hooks separately.

## Claude Code

Add this to `~/.claude/settings.json`.

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "/Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-hook --client claude-code"
          }
        ]
      }
    ]
  }
}
```

Start a new Claude Code session or reload hooks. The output uses `hookSpecificOutput.hookEventName: UserPromptSubmit` and `additionalContext`.

## Codex

Add this to `~/.codex/hooks.json`.

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "/Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-hook --client codex",
            "statusMessage": "Loading PIR context",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

Codex requires a review of new or changed non-managed hooks. Open `/hooks` in Codex CLI and trust this hook before expecting output. The timeout is in seconds. The adapter times out its local request after 1.5 seconds and returns silently.

## Gemini CLI

Add this to `~/.gemini/settings.json`.

```json
{
  "hooks": {
    "BeforeAgent": [
      {
        "hooks": [
          {
            "type": "command",
            "name": "pir-context",
            "command": "/Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-hook --client gemini-cli",
            "timeout": 5000
          }
        ]
      }
    ]
  }
}
```

The timeout is in milliseconds. Hooks are enabled by default in current Gemini CLI releases through `hooksConfig.enabled`. A changed hook definition requires a new CLI session.

## Manual check

The adapter can be tested without an agent client.

```sh
printf '%s' '{"hook_event_name":"UserPromptSubmit","prompt":"preferensi tooling aku apa aja?"}' \
  | /Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-hook --client claude-code
```

An unrelated prompt such as a generic commit question should produce no output. An invalid payload should exit 0 with no output. The PIR service must be running for records to appear.

## Behavior and limits

- Automatic injection depends on the client exposing a pre-prompt hook. MCP alone cannot push context automatically.
- Cursor's `beforeSubmitPrompt` documentation does not allow context injection.
- A local model proxy is intentionally not part of this adapter. It would sit between every agent and its model provider and rewrite raw model requests. That adds protocol translation, streaming, tool call, and credential handling across providers.
- The adapter processes only the prompt text sent by the hook. It does not read the client transcript, repository files, or client environment variables.

## References

- Claude Code hooks guide, https://code.claude.com/docs/en/hooks-guide
- Codex hooks reference, https://developers.openai.com/codex/hooks
- Gemini CLI hooks reference, https://geminicli.com/docs/hooks/reference
- Cursor hooks reference, https://cursor.com/docs/hooks
