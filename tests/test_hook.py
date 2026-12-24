from __future__ import annotations

import io
import json

import httpx

from server.hook import (
    format_output,
    handle_hook,
    hook_settings,
    infer_client,
    main,
    normalize_query,
    render_context,
)

RECORD = {
    "id": "preferences-work-and-tooling",
    "title": "Work and Tooling Preferences",
    "domain": "05-Preferences",
    "confidence": "confirmed",
    "sensitivity": "private",
    "sources": ["conversation:2026-12-08"],
    "snippet": "Tools: Ahmad uses local tools for engineering.",
    "content": "Full record content that should not be rendered.",
}


def mock_client(
    records: list[dict],
    captured: list[httpx.Request] | None = None,
) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured.append(request)
        return httpx.Response(200, json={"query": "", "count": len(records), "records": records})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_claude_hook_injects_strict_context_snippet() -> None:
    captured: list[httpx.Request] = []
    payload = {
        "hook_event_name": "UserPromptSubmit",
        "prompt": "preferensi tooling aku apa aja?",
        "session_id": "session-1",
        "cwd": "/tmp",
    }
    client = mock_client([RECORD], captured)

    output = handle_hook(
        payload,
        base_url="http://127.0.0.1:8765",
        token="test-token",
        http_client=client,
    )
    data = json.loads(output)
    hook = data["hookSpecificOutput"]

    assert hook["hookEventName"] == "UserPromptSubmit"
    assert "<pir_context>" in hook["additionalContext"]
    assert "preferences-work-and-tooling" in hook["additionalContext"]
    assert "Tools: Ahmad uses local tools" in hook["additionalContext"]
    assert "Full record content" not in hook["additionalContext"]

    request = captured[0]
    assert request.url == httpx.URL("http://127.0.0.1:8765/retrieve")
    assert request.headers["authorization"] == "Bearer test-token"
    assert "x-pir-tool" not in request.headers
    body = json.loads(request.content)
    assert body == {
        "query": "preferensi tooling aku apa aja?",
        "limit": 5,
        "include_restricted": False,
        "fallback": False,
        "strict": True,
    }


def test_hook_formats_codex_and_gemini_outputs() -> None:
    codex_payload = {"hook_event_name": "UserPromptSubmit", "prompt": "status project"}
    gemini_payload = {"hook_event_name": "BeforeAgent", "prompt": "status project"}

    assert infer_client(codex_payload, "codex") == "codex"
    assert infer_client(gemini_payload, "auto") == "gemini-cli"

    codex = handle_hook(
        codex_payload,
        client_name="codex",
        base_url="http://127.0.0.1:8765",
        token="token",
        http_client=mock_client([RECORD]),
    )
    gemini = handle_hook(
        gemini_payload,
        base_url="http://127.0.0.1:8765",
        token="token",
        http_client=mock_client([RECORD]),
    )

    assert json.loads(codex)["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert json.loads(gemini)["hookSpecificOutput"]["hookEventName"] == "BeforeAgent"


def test_hook_fails_open_on_empty_records_and_service_error() -> None:
    payload = {"hook_event_name": "UserPromptSubmit", "prompt": "lanjutkan"}
    empty = handle_hook(
        payload,
        base_url="http://127.0.0.1:8765",
        token="token",
        http_client=mock_client([]),
    )
    assert empty == ""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("PIR is down", request=request)

    error = handle_hook(
        payload,
        base_url="http://127.0.0.1:8765",
        token="token",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert error == ""


def test_normalize_query_removes_fences_and_caps_length() -> None:
    raw = "tolong lihat ini ```python\nprint('hidden')\n``` lalu cek project"
    assert normalize_query(raw) == "tolong lihat ini lalu cek project"
    long_value = "kata " * 500
    assert len(normalize_query(long_value)) == 1200


def test_render_context_caps_block_and_record_length() -> None:
    records = [
        {
            **RECORD,
            "id": f"record-{index}",
            "snippet": "a" * 900,
        }
        for index in range(10)
    ]

    block = render_context(records)

    assert block.startswith("<pir_context>")
    assert block.endswith("...</pir_context>")
    assert len(block) <= 4218
    assert block.count("- [record-") <= 5


def test_main_fails_open_on_invalid_input(monkeypatch, capsys) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("{not json"))
    assert main(["--client", "claude-code"]) == 0
    assert capsys.readouterr().out == ""


def test_format_output_requires_block() -> None:
    assert format_output("claude-code", "") == ""


def test_hook_settings_ignore_project_dotenv(tmp_path, monkeypatch) -> None:
    (tmp_path / ".env").write_text(
        "PIR_HOST=evil.example\nPIR_PORT=9999\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    settings = hook_settings()

    assert settings.host == "127.0.0.1"
    assert settings.port == 8765
