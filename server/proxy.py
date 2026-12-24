"""Opt-in local model proxy that injects PIR context into OpenAI Chat Completions."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
from typing import Any
from urllib.parse import unquote, urlsplit

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from .context_block import DEFAULT_RECORDS, MARKER, normalize_query, render_context
from .models import RetrievalHit
from .retrieval import Retriever

logger = logging.getLogger(__name__)

HOP_BY_HOP_HEADERS = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
        "host",
        "content-length",
    }
)
RESPONSE_SKIP_HEADERS = HOP_BY_HOP_HEADERS | {"proxy-connection"}


def is_loopback_host(host: str) -> bool:
    value = host.strip().strip("[]").lower()
    if value == "localhost":
        return True
    try:
        return ipaddress.ip_address(value).is_loopback
    except ValueError:
        return False


def validate_upstream_base_url(base_url: str) -> str:
    parsed = urlsplit(base_url.strip())
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("invalid upstream port") from exc
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise ValueError(
            "upstream base URL must be http(s) without credentials, query, or fragment"
        )
    return base_url.strip().rstrip("/")


def build_upstream_url(base_url: str, path: str, query: str = "") -> str:
    base = validate_upstream_base_url(base_url)
    clean = path.strip("/")
    decoded = unquote(clean)
    if any(".." in segment or "\\" in segment for segment in (clean, decoded)):
        raise ValueError("invalid upstream path")
    url = f"{base}/{clean}" if clean else base
    if query:
        url = f"{url}?{query}"
    return url


def is_chat_completions_path(path: str) -> bool:
    parts = [part for part in path.strip("/").split("/") if part]
    return len(parts) >= 2 and parts[-2:] == ["chat", "completions"]


def filter_request_headers(headers: Any) -> dict[str, str]:
    return {
        key: value
        for key, value in headers.items()
        if key.lower() not in HOP_BY_HOP_HEADERS
    }


def filter_response_headers(headers: httpx.Headers) -> dict[str, str]:
    return {
        key: value
        for key, value in headers.items()
        if key.lower() not in RESPONSE_SKIP_HEADERS
    }


def latest_user_message(messages: list[Any]) -> dict[str, Any] | None:
    for message in reversed(messages):
        if isinstance(message, dict) and message.get("role") == "user":
            return message
    return None


def message_text(content: Any) -> str | None:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        texts: list[str] = []
        for part in content:
            if isinstance(part, str):
                texts.append(part)
            elif (
                isinstance(part, dict)
                and part.get("type") in (None, "text", "input_text")
                and isinstance(part.get("text"), str)
            ):
                texts.append(part["text"])
        return "\n".join(texts)
    return None


def inject_into_content(content: Any, block: str) -> Any | None:
    if isinstance(content, str):
        return f"{block}\n\n{content}"
    if isinstance(content, list):
        return [{"type": "text", "text": block}, *content]
    return None


def _record_dict(hit: RetrievalHit) -> dict[str, Any]:
    return {
        "id": hit.id,
        "title": hit.title,
        "domain": hit.domain,
        "confidence": hit.confidence,
        "sensitivity": hit.sensitivity,
        "created_by": hit.created_by,
        "sources": hit.sources,
        "snippet": hit.snippet,
        "content": hit.content,
    }


def inject_chat_request(raw_body: bytes, retriever: Retriever) -> tuple[bytes, bool]:
    try:
        data = json.loads(raw_body)
        if not isinstance(data, dict):
            return raw_body, False
        messages = data.get("messages")
        if not isinstance(messages, list):
            return raw_body, False
        message = latest_user_message(messages)
        if message is None:
            return raw_body, False
        text = message_text(message.get("content"))
        if not text or MARKER in text:
            return raw_body, False
        query = normalize_query(text)
        if not query:
            return raw_body, False
        records = retriever.search(
            query,
            limit=DEFAULT_RECORDS,
            fallback=False,
            strict=True,
        )
        if not records:
            return raw_body, False
        block = render_context(
            [_record_dict(hit) for hit in records],
            max_records=DEFAULT_RECORDS,
        )
        updated_content = inject_into_content(message.get("content"), block)
        if not block or updated_content is None:
            return raw_body, False
        message["content"] = updated_content
        encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
        return encoded, True
    except Exception as exc:
        logger.warning("proxy context injection skipped: %s", type(exc).__name__)
        return raw_body, False


def create_proxy_client(timeout_seconds: float) -> httpx.AsyncClient:
    timeout = httpx.Timeout(
        connect=10.0,
        read=timeout_seconds,
        write=30.0,
        pool=10.0,
    )
    return httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=False,
        trust_env=False,
    )


def register_proxy_routes(app: FastAPI) -> None:
    @app.api_route(
        "/proxy/openai/{upstream_path:path}",
        methods=["GET", "POST"],
        include_in_schema=False,
    )
    async def proxy_openai(upstream_path: str, request: Request) -> Any:
        settings = request.app.state.settings
        try:
            upstream_url = build_upstream_url(
                settings.proxy_openai_base_url,
                upstream_path,
                request.url.query,
            )
        except ValueError:
            return JSONResponse(
                {
                    "error": {
                        "message": "Invalid proxy path or upstream configuration.",
                        "type": "proxy_error",
                    }
                },
                status_code=400,
            )

        raw_body = await request.body()
        if request.method == "POST" and is_chat_completions_path(upstream_path):
            retriever = getattr(request.app.state, "retriever", None)
            if isinstance(retriever, Retriever):
                raw_body, _ = await asyncio.to_thread(
                    inject_chat_request, raw_body, retriever
                )

        proxy_client = getattr(request.app.state, "proxy_client", None)
        if proxy_client is None:
            return JSONResponse(
                {
                    "error": {
                        "message": "PIR model proxy is not ready.",
                        "type": "proxy_error",
                    }
                },
                status_code=503,
            )

        try:
            upstream_request = proxy_client.build_request(
                request.method,
                upstream_url,
                headers=filter_request_headers(request.headers),
                content=raw_body,
            )
            upstream_response = await proxy_client.send(upstream_request, stream=True)
        except httpx.HTTPError:
            logger.warning("proxy upstream connection failed")
            return JSONResponse(
                {
                    "error": {
                        "message": "PIR proxy could not reach the upstream provider.",
                        "type": "proxy_error",
                    }
                },
                status_code=502,
            )

        async def stream_upstream():
            try:
                if upstream_response.is_stream_consumed:
                    yield upstream_response.content
                    return
                async for chunk in upstream_response.aiter_raw():
                    yield chunk
            finally:
                await upstream_response.aclose()

        return StreamingResponse(
            stream_upstream(),
            status_code=upstream_response.status_code,
            headers=filter_response_headers(upstream_response.headers),
        )
