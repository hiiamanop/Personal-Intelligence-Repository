# Agent Compatibility

The goal is to verify that multiple agents share one PIR core service and one index.

## OpenCode

Status: connected and verified.

OpenCode uses the `pir` local MCP server, which runs `.venv/bin/pir-mcp`. The bridge reads the local token and calls the HTTP API.

Verified tools include retrieval, memory proposals, evidence search, evidence fetch, and evidence record access.

## Claude Code and Codex

Both can use the stdio bridge when the host supports local MCP servers.

```text
command: /Users/ahmad/Projects/personal-intelligence/.venv/bin/pir-mcp
```

Remote-capable hosts can connect to `http://127.0.0.1:8765/mcp/` with the bearer token at `~/Library/Application Support/PIR/api_token`.

## Test checklist

- The agent lists the PIR tools.
- A read tool returns a record with provenance.
- A write-scoped tool creates a pending memory candidate.
- The agent cannot approve the candidate.
- Evidence search returns local and external results.
- The audit log contains the agent calls.
- No second PIR core starts.

## Rule

All agents must connect to the running core service. They must not start their own PIR core or write to the database directly.
