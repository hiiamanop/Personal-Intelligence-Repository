# Local Model Proxy

The local model proxy lets an agent without a prompt hook receive PIR context automatically. The agent points its OpenAI-compatible base URL at PIR. The proxy reads the latest user message, retrieves context with the same strict gate as the hook, prepends a `<pir_context>` block to the latest user message, and forwards the request to the configured upstream provider.

The feature is opt-in and disabled by default. It is a vertical slice for OpenAI-compatible Chat Completions. It is not a replacement for MCP or [prompt hooks](HOOK_INTEGRATION.md).

## Enable it

Set environment variables before starting the service, or regenerate the LaunchAgent with them.

```sh
PIR_PROXY_ENABLED=true
PIR_PROXY_OPENAI_BASE_URL=https://api.openai.com
```

To install the LaunchAgent with the proxy on or off explicitly.

```sh
PIR_PROXY_ENABLED=true ./scripts/install_launch_agent.sh
```

Optional settings are `PIR_PROXY_TIMEOUT_SECONDS`, default 300 for the streaming read, and `PIR_PROXY_OPENAI_BASE_URL` for another OpenAI-compatible host such as an internal gateway or a local model server. The proxy starts only when `PIR_HOST` is a loopback address. `/health` reports `proxy_enabled`.

The upstream base URL is the scheme and host plus any fixed prefix. The request path after `/proxy/openai/` is appended to it. With the default upstream, the agent base URL is:

```text
http://127.0.0.1:8765/proxy/openai/v1
```

An OpenAI-compatible client then calls `POST /proxy/openai/v1/chat/completions`, which maps to `https://api.openai.com/v1/chat/completions`. For an upstream with an extra path prefix such as `https://openrouter.ai/api`, use base URL `http://127.0.0.1:8765/proxy/openai/v1`, which maps to `https://openrouter.ai/api/v1/chat/completions`. For a local server with base `http://127.0.0.1:11434/v1`, the agent can use `http://127.0.0.1:8765/proxy/openai`.

The agent sends its own provider API key as normal. The proxy forwards provider headers such as `Authorization` or `x-api-key` and never stores provider credentials.

Example with the OpenAI Python SDK.

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8765/proxy/openai/v1",
    api_key="provider-key-from-your-secret-store",
)
```

## What the proxy does

1. Accepts `GET` and `POST` under `/proxy/openai/{path}` on localhost.
2. For `POST` paths ending in `chat/completions`, reads the latest user message text.
3. Removes fenced code blocks, caps the query at 1200 characters, and calls the local retriever with `strict: true`, `fallback: false`, and `limit: 5`. Restricted records stay excluded.
4. Prepends the compact `<pir_context>` block to the same message. String content becomes a prefixed string. Part-list content gets a leading text part, preserving images and other parts.
5. Re-encodes the JSON request and forwards it to the configured upstream with the original method, query string, body fields, provider headers, and response status and stream.

The system message, assistant messages, tool calls, tool results, model name, sampling fields, `stream`, and other request fields are not changed. If the latest user message already contains `<pir_context>`, or the body is invalid, has no user text, retrieves no records, or retrieval fails, the original request bytes are forwarded unchanged. Provider responses including SSE streams are relayed raw. A 502 with a generic proxy error is returned only when the upstream cannot be reached.

## Enable coverage

- Works with any agent that lets you set an OpenAI-compatible Chat Completions base URL and send provider credentials.
- Useful for clients without a prompt hook, including some desktop or IDE agents that allow a custom provider endpoint.
- Cursor can use a custom base URL only where its edition and provider mode allow it. Closed web and desktop clients that do not allow changing the provider endpoint remain unsupported.

## Security and privacy boundaries

- Disabled by default. Routes do not exist when disabled or when `PIR_HOST` is not loopback.
- The proxy route does not require the PIR bearer token because provider clients send their provider key in the `Authorization` header. It relies on loopback binding and explicit opt-in. Do not expose the PIR service beyond localhost.
- Upstream target comes only from server configuration. The request path cannot change the scheme, host, credentials, query, or fragment. Paths with traversal segments or backslashes are rejected.
- Prompt text, response bodies, and provider credentials are never logged by the proxy. Error logs contain only an exception class name or a fixed connection failure message.
- Hop-by-hop headers and request `content-length` are removed before forwarding. Response `content-length` is recomputed by the streaming response.
- Prompt text still reaches the upstream model provider inside the forwarded request, with the same data exposure as a hook or direct agent request. PIR does not control the provider retention policy.

## Current limits

- Only OpenAI-compatible Chat Completions is rewritten. Anthropic Messages, OpenAI Responses, Gemini generate content, and provider-specific tool protocols are passed through the generic path without injection or are not supported yet.
- Only the latest user message is used as the retrieval query. System instructions, assistant history, tool results, and transcripts are not indexed or uploaded.
- Multimodal content is preserved, but only text parts form the retrieval query.
- No session bootstrap, capture reminder, work log reminder, model routing, logging, caching, rate limiting, or provider fallback.
- The whole request body is read into memory for JSON parsing. Large inline multimodal payloads cost additional memory and latency.
- The proxy has no per-client auth beyond loopback and opt-in. Any local process that can set its own provider key can call it while enabled.

## Verify

```sh
uv run pytest -q tests/test_proxy.py
uv run pytest -q
```

The proxy tests cover URL and traversal validation, strict request injection, code-fence stripping, latest-user selection, multimodal part preservation, duplicate marker skipping, fail-open retrieval errors, streaming passthrough, provider header forwarding, provider error passthrough, generic 502 handling, disabled routes, and non-loopback refusal.
