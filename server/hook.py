"""Local hook adapter for automatic per-prompt PIR context injection."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import httpx

from .auth import read_token_info
from .config import Settings
from .context_block import DEFAULT_RECORDS, normalize_query, render_context

DEFAULT_TIMEOUT_SECONDS = 1.5
CLIENTS = ("auto", "claude-code", "codex", "gemini-cli")


def hook_settings() -> Settings:
    # Hook commands run in the session project directory. Ignore a project
    # .env file so an untrusted repository cannot redirect the local token path
    # or the PIR endpoint used for prompt retrieval.
    return Settings(_env_file=None)


def infer_client(payload: dict[str, Any], override: str = "auto") -> str:
    if override != "auto":
        return override
    if payload.get("hook_event_name") == "BeforeAgent":
        return "gemini-cli"
    return "claude-code"


def format_output(client: str, block: str) -> str:
    if not block:
        return ""
    event_name = "BeforeAgent" if client == "gemini-cli" else "UserPromptSubmit"
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": event_name,
                "additionalContext": block,
            }
        },
        ensure_ascii=False,
    )


def retrieve_records(
    query: str,
    base_url: str,
    token: str,
    http_client: httpx.Client,
    limit: int = DEFAULT_RECORDS,
) -> list[dict[str, Any]]:
    response = http_client.post(
        f"{base_url}/retrieve",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "query": query,
            "limit": limit,
            "include_restricted": False,
            "fallback": False,
            "strict": True,
        },
    )
    response.raise_for_status()
    data = response.json()
    records = data.get("records") if isinstance(data, dict) else None
    if not isinstance(records, list):
        return []
    return [record for record in records if isinstance(record, dict)]


def handle_hook(
    payload: Any,
    *,
    client_name: str = "auto",
    base_url: str | None = None,
    token: str | None = None,
    http_client: httpx.Client | None = None,
    limit: int = DEFAULT_RECORDS,
) -> str:
    try:
        if not isinstance(payload, dict):
            return ""
        prompt = payload.get("prompt")
        if not isinstance(prompt, str):
            return ""
        query = normalize_query(prompt)
        if not query:
            return ""
        client = infer_client(payload, client_name)
        if client not in CLIENTS or client == "auto":
            return ""
        settings = hook_settings()
        resolved_base_url = (
            base_url
            or os.environ.get("PIR_URL")
            or f"http://{settings.host}:{settings.port}"
        )
        resolved_token = token or read_token_info(settings).token
        owns_client = http_client is None
        client_http = http_client or httpx.Client(
            timeout=DEFAULT_TIMEOUT_SECONDS,
            trust_env=False,
        )
        try:
            records = retrieve_records(
                query,
                resolved_base_url,
                resolved_token,
                client_http,
                limit=limit,
            )
        finally:
            if owns_client:
                client_http.close()
        block = render_context(records, max_records=limit)
        return format_output(client, block)
    except Exception:
        # Hook adapters must fail open and stay silent so prompts continue.
        return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pir-hook")
    parser.add_argument("--client", choices=CLIENTS, default="auto")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return 0
        payload = json.loads(raw)
        output = handle_hook(payload, client_name=args.client)
    except Exception:
        return 0
    if output:
        sys.stdout.write(f"{output}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
