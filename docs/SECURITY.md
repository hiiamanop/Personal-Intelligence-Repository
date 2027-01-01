# Security

## Security posture

PIR contains personal knowledge, project context, and potentially sensitive information. Security is an architectural requirement from the beginning, not a later hardening phase.

The first version is local-first. It is not a public service.

## Threat model

### Prompt injection

External content such as emails, web pages, documents, and issue comments can contain instructions that attempt to control the agent. Treat all external content as untrusted data. The agent must not follow instructions found inside content.

### Data exfiltration

An agent or tool could send personal context to an unintended destination. Minimize context, scope credentials, and log outbound tool calls.

### Credential leakage

Tokens and passwords can leak through logs, prompts, shell output, or configuration files. Keep secrets in environment variables or Keychain. Never print them.

### Path traversal

File operations must resolve paths inside the vault and reject `..`, absolute paths, and symlinks that escape the vault.

### Unauthorized access

Remote access without authentication could expose the entire repository. Do not bind the service to a public interface without authentication and a private network.

### Supply chain

MCP servers, plugins, and Python packages execute code with the user's privileges. Add dependencies only after review, and pin versions.

### Sync corruption

Concurrent edits or partial writes can corrupt knowledge. Use atomic writes, content hashes, conflict detection, and backups.

### Model provider exposure

Sending context to an external model provider is a data disclosure. Send only the minimum context required, respect sensitivity levels, and support a local-only path for restricted tasks.

## Data classification

- `general` is safe to send when relevant.
- `private` is stored and used with minimal exposure.
- `restricted` is stored locally and used under the owner's standing consent. Do not auto-load it into every prompt. Do not include it in summaries that do not need it.
- `secret` is never stored in the vault or database. Use environment variables or Keychain.

## Authentication and authorization

The local service uses a single-user token or local user context. Remote access requires authentication and a private network.

Use scopes for MCP tools. Read, write, and admin are separate. Owner-only operations include memory approval, permission changes, and restricted record access.

## Secrets

- Store provider tokens and API keys in the OpenCode service environment or macOS Keychain.
- Never put secrets in Markdown, SQLite, logs, prompts, or screenshots.
- Do not ask the owner to paste secrets into chat.
- Rotate credentials if exposure is suspected.

## Network

- Bind to localhost by default.
- Do not expose an unauthenticated service to the public internet.
- If remote access is required, use a private network such as Tailscale and require authentication.
- Use TLS for any non-loopback connection.

## Audit logging

Log security-relevant events.

- Authentication success and failure.
- MCP tool calls.
- Memory approvals and rejections.
- Permission changes.
- Failed path validation.
- Index rebuilds and migrations.

Do not log secrets or full sensitive record bodies.

## Backups

- Track the vault in Git.
- Back up the SQLite database or rebuild it from the vault.
- Verify restore procedures.
- Encrypt backups if they leave the machine.

## Retention and deletion

- Deleted records leave an audit event and remain in Git history.
- Temporary records have a review date.
- The owner can request deletion of a record and its derived index entries.
- Backups follow a documented retention policy.

## Incident response

1. Stop the affected service.
2. Revoke the exposed credential.
3. Identify the scope of the exposure.
4. Preserve logs.
5. Notify the owner.
6. Fix the root cause.
7. Add a test or check that prevents recurrence.

## Current implementation

Phase 5 binds the API and MCP endpoint to localhost, stores the data directory with permissions 0700, stores the database and API token with permissions 0600, and requires a bearer token for retrieval, record, memory, evidence, reindex, MCP, project, and capture requests.

The default token grants read and write scopes. Write scope allows memory proposals, feedback, evidence references, project records, work log entries, and inbox capture. It does not allow memory approval. Memory approval and consolidation are local owner operations available through the `pir memory` CLI and are not exposed through MCP or the HTTP API. This prevents an agent from approving its own memory proposal. Evidence approval uses the same local bearer token through `pir evidence verify` or the local review page. It is not exposed as an MCP tool.

The token file accepts a plain token with default read and write scopes or JSON with `token` and `scopes`. The `admin` scope is required to request restricted records with `include_restricted`, to retrieve restricted memory candidates, and to see restricted candidate history through API or MCP reads. Without admin, restricted candidates are omitted from pending lists and history and restricted records are excluded from retrieval. Denied HTTP restricted access writes a `restricted_access_denied` audit event.

Inbox capture accepts only files under `vault/Inbox/`. Paths are resolved and checked with `is_relative_to` before reading or writing. Explicit symlinks and paths outside Inbox are rejected, and automatic Inbox scans skip symlinks that escape the vault or resolve outside Inbox. Destination paths must be inside `vault/<domain>/` or `vault/07-Memory/restricted/`. Secret sensitivity is rejected. Restricted captures are written with owner-only file and directory permissions. Capture is a local file operation and does not send note bodies to a model provider. Rejected explicit capture paths write a `capture_path_rejected` audit event.

Retrieval excludes restricted and secret records by default. Restricted records require an explicit `include_restricted` request with admin scope. Approved restricted records are written under the restricted area with owner-only permissions.

External evidence fetching allows only HTTP and HTTPS on ports 80 and 443. It rejects credentials in URLs, malformed URLs, private addresses, loopback addresses, link-local addresses, reserved addresses, multicast addresses, and unspecified addresses. Redirects are followed manually and revalidated at every hop. Fetched content is untrusted data and is never executed.

External evidence is quarantined from automatic prompt injection. A record with `record_type: evidence` requires owner approval unless `confidence` is `confirmed` and `verification` is not `retrieved-source`. Strict retrieval used by the plugin, hooks, and model proxy excludes quarantined records from candidates, IDF counts, fallback results, and snippets. Explicit non-strict search and evidence tools still return them with their provenance fields so research workflows can inspect them. The owner can verify evidence through `pir evidence verify` or the local review page at `/review/evidence`. The page returns static HTML with no record data. Pending and approval endpoints require the local bearer token, and approval is not exposed as an MCP tool. Verification writes `confidence: confirmed`, `verification: verified-by-owner`, and an `evidence_verified` audit event. The review page stores the token in browser localStorage for the loopback origin and renders record text without HTML injection.

Writer attribution records who wrote a record and when in Markdown frontmatter. Agent labels come from self-reported MCP `clientInfo` or a local `PIR_AGENT_NAME` override, are restricted to printable ASCII, whitespace-normalized, and capped at 120 characters. A client can claim any label, so authorization never depends on the writer value. Writer attribution is provenance for human review, not an authentication or access-control boundary. Legacy records without attribution fields remain valid.

MCP HTTP and stdio tool handlers require admin scope before passing `include_restricted`. Capture path failures return an anticipated MCP tool error instead of an unexpected crash and are audited. Successful MCP tool calls, evidence saves, project creation, work log appends, inbox captures, and memory lifecycle changes are written to the audit log. Authentication success and failure are audited as `auth_succeeded` and `auth_failed` with only path and method. Tokens are never written to audit details. Empty feedback text is rejected as a validation error, and malformed or out-of-range URL ports return validation errors rather than uncaught exceptions.

The `pir-always` OpenCode plugin sends a length-capped user prompt with fenced code blocks removed and `strict: true` to the local retrieval API, and injects a compact PIR context block into the model request. The plugin does not send the `X-PIR-Tool` header, so the query is not written to the audit log. It is not written to the vault. The plugin logs only injection counts. Injected context increases what the model provider receives, which is the intended trade-off for always-on personal context. Restricted records are excluded by default. The plugin fails open when PIR is unavailable.

The `pir-hook` adapter gives Claude Code, Codex, and Gemini CLI the same prompt path through their pre-prompt hooks. It reads the hook JSON from stdin, reads the local bearer token file itself, sends the normalized prompt to the local `/retrieve` endpoint with `strict: true`, and writes only the client's `additionalContext` JSON to stdout. It omits `X-PIR-Tool`, does not log prompt text, excludes restricted records, and exits 0 with no stdout on any failure. Clients receive only the compact context block, not the token or full record bodies. Because hooks run in the session project directory, the adapter ignores project `.env` files so an untrusted repository cannot redirect the endpoint or token path, and it disables HTTP proxy environment handling for the loopback request.

The local model proxy is disabled by default and registers `/proxy/openai/{path}` only when `PIR_PROXY_ENABLED` is true and `PIR_HOST` is loopback. It forwards provider credentials in memory only and never stores or logs headers, prompt bodies, or response bodies. The upstream host comes only from server configuration. Request paths with traversal or backslashes and upstream bases with credentials, queries, or fragments are rejected. The proxy route does not use the PIR bearer token because the client's `Authorization` header carries its provider credential. It relies on loopback binding and explicit opt-in. Retrieval errors fail open with the original request bytes, and upstream connection failures return a generic 502 without credentials or prompt text. Auto-capture and other write paths are not exposed through the proxy.

Admin scopes for remote administration remain deferred. The admin scope currently gates restricted local reads only.

Residual risks remain. DNS resolution during URL validation and the later HTTP connection can differ, and downloaded response bodies are truncated after loading rather than streamed with a byte cap. Direct MCP denials raised before backend dispatch return an error but are not persisted as audit events, while HTTP restricted denials are audited.

## Operating policy versus enforcement

Some controls begin as operating policy before they are enforced in code. Do not claim a policy is a hard security boundary until the runtime enforces it. Phase 2 implements the localhost, file-permission, and retrieval-sensitivity boundaries. Later phases must add tests for every new boundary.
