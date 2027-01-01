# ADR 0010. Opt-In Local Model Proxy for OpenAI Chat Completions

## Context

ADR 0009 added fail-open prompt hooks for OpenCode, Claude Code, Codex, and Gemini CLI. Those hooks work only for clients that expose a pre-prompt hook. the owner asked to explore a local model proxy as a way to reach clients without hooks.

A model proxy sits between an agent and the model provider. The agent points its provider base URL at the local proxy. The proxy reads the request, injects PIR context, and forwards the request to the configured upstream provider. It does not replace MCP. It adds automatic injection for clients that can change their base URL but cannot run a prompt hook.

The full cross-provider proxy would need to handle OpenAI Chat Completions, OpenAI Responses, Anthropic Messages, Gemini generate content, streaming SSE, tool calls, multimodal payloads, provider authentication, and prompt caching. That is too broad for a first step.

## Options

1. Build a narrow OpenAI-compatible Chat Completions slice with explicit opt-in and loopback-only binding.
2. Build a multi-provider proxy covering OpenAI, Anthropic, and Gemini at once.
3. Do not build a proxy and rely on MCP and prompt hooks.

## Decision

Adopt option 1.

The proxy is part of the existing FastAPI service behind `PIR_PROXY_ENABLED`, default false. Routes are registered only when the setting is true and `PIR_HOST` is a loopback address. `GET` and `POST /proxy/openai/{path}` forward to the configured `PIR_PROXY_OPENAI_BASE_URL` plus the request path. Only `POST` paths ending in `chat/completions` are rewritten.

The rewritten request finds the latest `role: user` message, extracts its text, runs the shared query normalization and strict retrieval path, renders the shared compact context block, and prepends it to the same user content. String content stays a string. Part list content receives a leading text part so images survive. No system, assistant, or tool message is changed.

All failures fail open with the original request bytes. That includes malformed JSON, missing user text, empty retrieval, duplicate `<pir_context>`, and retrieval exceptions. Upstream responses and status codes pass through raw, including SSE streams. Upstream connection failures return a generic 502 without provider credentials or prompt text. Provider credentials are forwarded only in memory and never logged or stored.

The proxy holds no provider URL per request. The upstream is fixed by server configuration. Upstream URLs with credentials, queries, or fragments are rejected. Path traversal and backslashes are rejected. Hop-by-hop headers are stripped. The service exposes the opt-in state through `/health`.

## Reasons

- The slice covers agents with OpenAI-compatible base URLs without adding model-provider SDK dependencies.
- Reusing the shared context block and strict retriever keeps injection behavior identical to the hook adapter.
- Fail-open forwarding keeps the proxy from blocking agent traffic when PIR has no context.
- Streaming pass-through preserves provider behavior for tool calls and token streaming without parsing the response.
- Explicit opt-in and loopback-only registration keep the new local route off unless the owner enables it.
- The design keeps provider-specific protocols behind future slices instead of guessing their schemas.

## Consequences

- Clients that allow an OpenAI-compatible base URL can receive automatic context. Closed clients that cannot change their endpoint remain unsupported.
- The proxy requires the agent to hold its own provider key. PIR does not hold provider credentials.
- The route relies on localhost and opt-in rather than the PIR bearer token because the client's `Authorization` header belongs to the provider. The proxy docs state this boundary clearly.
- Prompt text and responses pass through the local PIR process. Security docs require no body or auth logging, and tests cover fail-open and credential preservation.
- Prompt caching can be affected because the latest user message content changes. System and earlier history stay untouched.
- Other protocols such as Anthropic Messages, OpenAI Responses, and Gemini generate content remain explicit MCP/tool or hook paths until a measured client need justifies a slice.
- Installer and docs expose `PIR_PROXY_ENABLED`, `PIR_PROXY_OPENAI_BASE_URL`, and `PIR_PROXY_TIMEOUT_SECONDS`.

## Verification

Tests cover URL validation, traversal rejection, loopback gating, disabled routes, strict request payload, code-fence stripping, latest-user injection for string and multimodal content, duplicate marker skipping, retrieval failure fail-open behavior, streaming response passthrough, provider header forwarding, provider error passthrough, generic 502 errors, and `/health` reporting.

The full suite passes with `uv run pytest -q`.

## References

- OpenAI Chat Completions request shape, https://platform.openai.com/docs/api-reference/chat/create
- OpenAI streaming responses, https://platform.openai.com/docs/api-reference/chat/streaming
- httpx streaming responses, https://www.python-httpx.org/async/
