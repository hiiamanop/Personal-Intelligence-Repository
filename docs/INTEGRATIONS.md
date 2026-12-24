# Integrations

## Principles

- Use built-in tools first.
- Add an integration only when it fills a measured gap.
- Keep credentials in the operating system or the local service environment.
- Give agents the smallest scope that completes the task.
- Treat external content as untrusted data.
- Keep the core service independent of any single provider.

## PIR MCP endpoint

PIR exposes one local MCP endpoint from the core service. The service starts at login as a macOS LaunchAgent and stays alive. Every agent connects to the same endpoint.

OpenCode uses the `pir-mcp` stdio bridge by default and can also use remote MCP over localhost HTTP. Claude Code and Codex use remote MCP when supported, or the `pir-mcp` stdio bridge when they only support local servers. Agents do not start their own PIR core.

Automatic per-prompt injection is available in OpenCode through the `pir-always` plugin and in clients with prompt hooks through the shared `pir-hook` adapter. Current hook coverage is Claude Code, Codex, and Gemini CLI. Cursor and clients without a pre-prompt hook cannot inject automatically through a hook. See `docs/HOOK_INTEGRATION.md`.

An opt-in local model proxy is available for agents without hooks that allow a custom OpenAI-compatible base URL. It is disabled by default, requires a loopback `PIR_HOST`, and forwards provider credentials without storing them. See `docs/MODEL_PROXY.md`.

## OpenCode

OpenCode is the first agent client. It reads the global working contract, the PIR project instructions, skills, and MCP tools.

The PIR MCP server is added under `mcp.servers` in the OpenCode configuration. The server exposes narrow retrieval and memory tools. It does not expose unrestricted file access.

OpenCode also loads the `pir-always` plugin from `plugins/pir-always`. The plugin hooks the model context and injects a compact PIR context package when relevant records exist. It is fail-open, excludes restricted records by default, and logs only injection counts.

The plugin does not store raw prompts. It sends a length-capped prompt with fenced code blocks removed and `strict: true` to the local retrieval API, and renders the matching passage snippet. The server shapes the query and gates relevance.

## GitHub

GitHub access uses the official remote MCP server in read-only mode. The current toolsets are `context`, `repos`, `issues`, and `pull_requests`.

Authentication uses a fine-grained personal access token stored in the OpenCode service environment. The token is not stored in the vault, the database, or the repository.

The owner approved access to all repositories. The server remains read-only. Write operations require a separate decision.

## Google Workspace

Google Workspace uses the official `gwscli` tool rather than the remote MCP servers for the first integration.

Reasons

- Reliable OAuth refresh token handling.
- Lower context usage than one MCP toolset per Google service.
- An official agent skill.
- Incremental, least-privilege scopes.

Google authentication is deferred until the owner starts the setup. Reading email or document content sends that content into the model context, so restricted Google data needs an explicit path.

## Context7

Context7 provides current library and API documentation. It is used before writing code that depends on a library, framework, SDK, or cloud service.

## Browser

The browser tool controls the user's real browser. It is used for interactive web tasks that cannot be completed with `webfetch` or `websearch`. Logins, two-factor authentication, and payment confirmation remain with the user.

## Future integrations

Potential future integrations include calendar, task management, and other document sources. Each one needs a separate decision that covers the data scope, the authentication model, and the sensitivity boundary.

## Integration record

Every integration should record

- The service and endpoint.
- The authentication method.
- The data scope.
- The permission scope.
- The sensitivity implications.
- The owner's decision.
- The verification date.
