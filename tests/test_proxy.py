from __future__ import annotations

import json
import logging
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from server.api import create_app
from server.config import Settings
from server.models import RetrievalHit
from server.proxy import (
    build_upstream_url,
    inject_chat_request,
    is_chat_completions_path,
    is_loopback_host,
    validate_upstream_base_url,
)

from .helpers import write_record

AUTH = {"Authorization": "Bearer test-token"}


def make_settings(tmp_path: Path, **overrides) -> Settings:
    values = {
        "vault_path": tmp_path / "vault",
        "db_path": tmp_path / "pir.sqlite3",
        "watcher_enabled": False,
        "api_token": "test-token",
        "search_provider": "none",
    }
    values.update(overrides)
    return Settings(**values)


def write_preference(vault: Path) -> None:
    write_record(
        vault / "05-Preferences" / "work-and-tooling.md",
        "preferences-work-and-tooling",
        title="Work and Tooling Preferences",
        domain="05-Preferences",
        record_type="preference",
        tags=["preferences", "tooling"],
        body=(
            "# Work and Tooling Preferences\n\n"
            "## Engineering\n\n"
            "Quality and maintainability come before speed. "
            "Ahmad uses local tools for engineering."
        ),
    )


def test_upstream_url_rules() -> None:
    assert is_loopback_host("127.0.0.1")
    assert is_loopback_host("localhost")
    assert is_loopback_host("::1")
    assert not is_loopback_host("0.0.0.0")
    assert not is_loopback_host("192.168.1.20")

    assert validate_upstream_base_url("https://api.openai.com/") == "https://api.openai.com"
    assert (
        build_upstream_url(
            "https://api.openai.com",
            "v1/chat/completions",
            "foo=bar",
        )
        == "https://api.openai.com/v1/chat/completions?foo=bar"
    )
    assert (
        build_upstream_url("http://127.0.0.1:11434/v1", "chat/completions")
        == "http://127.0.0.1:11434/v1/chat/completions"
    )

    for bad_base in (
        "ftp://example.com",
        "https://user:pass@example.com",
        "https://example.com/v1?x=1",
        "https://example.com/v1#frag",
    ):
        with pytest.raises(ValueError):
            validate_upstream_base_url(bad_base)

    for path in ("v1/../admin", "v1/%2e%2e/admin", "v1\\admin"):
        with pytest.raises(ValueError):
            build_upstream_url("https://api.openai.com", path)

    assert is_chat_completions_path("v1/chat/completions")
    assert is_chat_completions_path("chat/completions/")
    assert not is_chat_completions_path("v1/responses")
    assert not is_chat_completions_path("v1/mychat/completions")


def fake_hit() -> RetrievalHit:
    return RetrievalHit(
        id="preferences-work-and-tooling",
        title="Work and Tooling Preferences",
        domain="05-Preferences",
        record_type="preference",
        confidence="confirmed",
        sensitivity="private",
        verification="verified-by-owner",
        sources=["conversation:2026-12-08"],
        tags=["preferences", "tooling"],
        path="05-Preferences/work-and-tooling.md",
        content="Full body is not shown when a snippet exists.",
        snippet="Tools: Ahmad uses local tools.",
        score=-5.0,
    )


class FakeRetriever:
    def __init__(
        self,
        hits: list[RetrievalHit] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.hits = hits or []
        self.error = error
        self.queries: list[str] = []
        self.calls: list[tuple[int, bool, bool]] = []

    def search(
        self,
        query: str,
        *,
        limit: int,
        fallback: bool,
        strict: bool,
    ) -> list[RetrievalHit]:
        self.queries.append(query)
        self.calls.append((limit, fallback, strict))
        if self.error is not None:
            raise self.error
        return self.hits


def test_inject_chat_request_prepends_context_to_latest_user() -> None:
    payload = {
        "model": "gpt-test",
        "stream": True,
        "messages": [
            {"role": "system", "content": "System stays untouched."},
            {"role": "user", "content": "Earlier question"},
            {"role": "assistant", "content": "Earlier answer"},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "preferensi tooling aku apa aja?"},
                    {"type": "image_url", "image_url": {"url": "https://example.invalid/a.png"}},
                ],
            },
        ],
    }
    retriever = FakeRetriever([fake_hit()])

    encoded, injected = inject_chat_request(
        json.dumps(payload).encode("utf-8"),
        retriever,  # type: ignore[arg-type]
    )
    data = json.loads(encoded)

    assert injected is True
    assert retriever.queries == ["preferensi tooling aku apa aja?"]
    assert retriever.calls == [(5, False, True)]
    assert data["messages"][0]["content"] == "System stays untouched."
    assert data["messages"][1]["content"] == "Earlier question"
    latest = data["messages"][-1]["content"]
    assert latest[0]["type"] == "text"
    assert latest[0]["text"].startswith("<pir_context>")
    assert "preferences-work-and-tooling" in latest[0]["text"]
    assert "Tools: Ahmad uses local tools." in latest[0]["text"]
    assert "Full body is not shown" not in latest[0]["text"]
    assert latest[1:] == payload["messages"][-1]["content"]
    assert data["stream"] is True


def test_inject_chat_request_fails_open_and_skips_duplicates(caplog) -> None:
    raw = b"{not json"
    retriever = FakeRetriever([fake_hit()])
    output, injected = inject_chat_request(raw, retriever)  # type: ignore[arg-type]
    assert output is raw
    assert injected is False
    assert retriever.calls == []

    already = json.dumps(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "<pir_context>already present</pir_context>\n\nhello",
                }
            ]
        }
    ).encode("utf-8")
    output, injected = inject_chat_request(already, retriever)  # type: ignore[arg-type]
    assert output is already
    assert injected is False
    assert retriever.calls == []


def test_inject_chat_request_strips_fenced_code_from_query() -> None:
    payload = {
        "messages": [
            {
                "role": "user",
                "content": "cek preferensi tooling ```python\nprint('secret')\n``` sekarang",
            }
        ]
    }
    retriever = FakeRetriever([fake_hit()])

    _, injected = inject_chat_request(
        json.dumps(payload).encode("utf-8"),
        retriever,  # type: ignore[arg-type]
    )

    assert injected is True
    assert retriever.queries == ["cek preferensi tooling sekarang"]


def test_inject_chat_request_retrieval_error_fails_open(caplog) -> None:
    raw = json.dumps(
        {
            "messages": [
                {"role": "user", "content": "preferensi tooling aku apa aja?"}
            ]
        }
    ).encode("utf-8")
    retriever = FakeRetriever(error=RuntimeError("boom"))

    with caplog.at_level(logging.WARNING, logger="server.proxy"):
        output, injected = inject_chat_request(raw, retriever)  # type: ignore[arg-type]

    assert output is raw
    assert injected is False
    assert "RuntimeError" in caplog.text
    assert "preferensi tooling" not in caplog.text


class ChunkStream(httpx.AsyncByteStream):
    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = chunks

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk


def test_proxy_route_injects_and_streams_response(tmp_path: Path, monkeypatch) -> None:
    settings = make_settings(
        tmp_path,
        proxy_enabled=True,
        proxy_openai_base_url="http://upstream.test",
    )
    write_preference(settings.vault_path)
    captured: list[httpx.Request] = []
    chunks = [
        b'data: {"choices":[{"delta":{"content":"o"}}]}\n\n',
        b'data: {"choices":[{"delta":{"content":"k"}}]}\n\n',
        b"data: [DONE]\n\n",
    ]
    sse_body = b"".join(chunks)

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(
            200,
            stream=ChunkStream(chunks),
            headers={
                "content-type": "text/event-stream",
                "x-upstream-id": "up-1",
            },
        )

    def make_client(timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    monkeypatch.setattr("server.api.create_proxy_client", make_client)
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.post(
            "/proxy/openai/v1/chat/completions?foo=bar",
            headers={
                "authorization": "Bearer sk-provider-test",
                "x-provider-custom": "keep-me",
            },
            json={
                "model": "gpt-test",
                "stream": True,
                "messages": [
                    {"role": "system", "content": "System prompt."},
                    {"role": "user", "content": "preferensi tooling aku apa aja?"},
                ],
            },
        )
        health = client.get("/health").json()

    assert response.status_code == 200
    assert response.content == sse_body
    assert response.headers["content-type"] == "text/event-stream"
    assert response.headers["x-upstream-id"] == "up-1"
    assert health["proxy_enabled"] is True
    assert len(captured) == 1
    upstream_request = captured[0]
    assert str(upstream_request.url) == "http://upstream.test/v1/chat/completions?foo=bar"
    assert upstream_request.headers["authorization"] == "Bearer sk-provider-test"
    assert upstream_request.headers["x-provider-custom"] == "keep-me"
    forwarded = json.loads(upstream_request.content)
    latest = forwarded["messages"][-1]["content"]
    assert latest.startswith("<pir_context>")
    assert "preferences-work-and-tooling" in latest
    assert forwarded["messages"][0]["content"] == "System prompt."


def test_proxy_route_passthrough_without_context_and_upstream_errors(
    tmp_path: Path, monkeypatch
) -> None:
    settings = make_settings(
        tmp_path,
        proxy_enabled=True,
        proxy_openai_base_url="http://upstream.test",
    )
    write_preference(settings.vault_path)
    captured: list[httpx.Request] = []
    responses = [
        httpx.Response(200, json={"id": "chatcmpl-1", "choices": []}),
        httpx.Response(401, json={"error": {"message": "bad key"}}),
        httpx.Response(200, json={"ok": True}),
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return responses.pop(0)

    def make_client(timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    monkeypatch.setattr("server.api.create_proxy_client", make_client)
    app = create_app(settings)

    with TestClient(app) as client:
        no_match = client.post(
            "/proxy/openai/v1/chat/completions",
            headers={"authorization": "Bearer sk-provider-test"},
            json={
                "model": "gpt-test",
                "messages": [
                    {"role": "user", "content": "gimana cara bikin commit di repo ini"}
                ],
            },
        )
        upstream_unauthorized = client.post(
            "/proxy/openai/v1/chat/completions",
            headers={"authorization": "Bearer sk-bad"},
            json={"messages": [{"role": "user", "content": "preferensi tooling"}]},
        )

        def fail_search(*args, **kwargs):
            raise RuntimeError("retrieval down")

        monkeypatch.setattr("server.retrieval.Retriever.search", fail_search)
        fail_open = client.post(
            "/proxy/openai/v1/chat/completions",
            headers={"authorization": "Bearer sk-provider-test"},
            json={
                "messages": [
                    {"role": "user", "content": "preferensi tooling aku apa aja?"}
                ]
            },
        )

    assert no_match.status_code == 200
    assert no_match.json() == {"id": "chatcmpl-1", "choices": []}
    forwarded_no_match = json.loads(captured[0].content)
    assert forwarded_no_match["messages"][0]["content"] == "gimana cara bikin commit di repo ini"

    assert upstream_unauthorized.status_code == 401
    assert upstream_unauthorized.json() == {"error": {"message": "bad key"}}
    assert captured[1].headers["authorization"] == "Bearer sk-bad"

    assert fail_open.status_code == 200
    assert fail_open.json() == {"ok": True}
    forwarded_fail_open = json.loads(captured[2].content)
    assert forwarded_fail_open["messages"][0]["content"] == "preferensi tooling aku apa aja?"


def test_proxy_upstream_connection_error_returns_502_without_details(
    tmp_path: Path, monkeypatch
) -> None:
    settings = make_settings(
        tmp_path,
        proxy_enabled=True,
        proxy_openai_base_url="http://upstream.test",
    )
    write_preference(settings.vault_path)

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection failed", request=request)

    def make_client(timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    monkeypatch.setattr("server.api.create_proxy_client", make_client)
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.post(
            "/proxy/openai/v1/chat/completions",
            headers={"authorization": "Bearer sk-provider-test"},
            json={"messages": [{"role": "user", "content": "preferensi tooling"}]},
        )

    assert response.status_code == 502
    assert response.json()["error"]["type"] == "proxy_error"
    assert "sk-provider-test" not in response.text
    assert "preferensi tooling" not in response.text


def test_proxy_disabled_by_default_and_requires_loopback(tmp_path: Path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)
    with TestClient(app) as client:
        assert client.post("/proxy/openai/v1/chat/completions", json={}).status_code == 404
        assert client.get("/health").json()["proxy_enabled"] is False

    non_loopback = make_settings(
        tmp_path,
        proxy_enabled=True,
        host="0.0.0.0",
    )
    app = create_app(non_loopback)
    with TestClient(app) as client:
        assert client.post("/proxy/openai/v1/chat/completions", json={}).status_code == 404
        assert client.get("/health").json()["proxy_enabled"] is False
