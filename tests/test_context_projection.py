from __future__ import annotations

import json
from pathlib import Path

import anyio
from mcp import Client

from server.context_projection import (
    MAX_WORKLOG_CHARS,
    content_without_worklog,
    project_context_records,
    project_record_content,
)
from server.db import Database
from server.indexer import Indexer
from server.mcp_local import LocalBackend, McpRuntime
from server.mcp_tools import build_mcp_server
from server.retrieval import Retriever

from .helpers import write_record

PROJECT_BODY = """# Example Project

## Objective

Build a local-first service.

## Status

Active. The service is healthy.

## Work log

### 2026-12-24 — Memory validation work

- Goal. Add conflict validation.
- Actions.
  - Implemented memory validation and conflict review.

### 2026-12-23 — UI styling

- Goal. Adjust dashboard styling.
- Actions.
  - Changed colors and spacing.
"""


def test_projection_omits_work_log_without_history_intent() -> None:
    projected = project_record_content(PROJECT_BODY, "What is the project status?")

    assert "Active. The service is healthy." in projected
    assert "Memory validation work" not in projected
    assert "UI styling" not in projected
    assert "Work log omitted from projected context" in projected
    assert len(projected) < len(PROJECT_BODY)


def test_projection_selects_matching_work_log_entry() -> None:
    projected = project_record_content(
        PROJECT_BODY,
        "What did we implement in the work log for memory validation?",
    )

    assert "Work log projected" in projected
    assert "Memory validation work" in projected
    assert "Implemented memory validation" in projected
    assert "UI styling" not in projected


def test_projection_uses_recent_entries_for_generic_history_query() -> None:
    projected = project_record_content(
        PROJECT_BODY,
        "Show me the history of this project",
    )

    assert "Work log projected" in projected
    assert "Memory validation work" in projected
    assert "UI styling" in projected


def test_projection_bounds_work_log_size() -> None:
    long_entry = "word " * 800
    body = (
        "# Long Project\n\n## Status\n\nActive.\n\n## Work log\n\n"
        f"### 2026-12-24 — Long entry\n\n{long_entry}\n"
    )
    projected = project_record_content(
        body,
        "Show the work log history",
        max_worklog_chars=MAX_WORKLOG_CHARS,
    )

    worklog_start = projected.index("## Work log")
    worklog = projected[worklog_start:]
    assert len(worklog) <= MAX_WORKLOG_CHARS + 200
    assert worklog.rstrip().endswith("...")


def test_projection_leaves_record_without_work_log_unchanged() -> None:
    body = "# Note\n\n## Context\n\nPlain content without a work log."
    assert project_record_content(body, "plain content") == body


def test_content_without_worklog_removes_history_section() -> None:
    durable = content_without_worklog(PROJECT_BODY)

    assert durable is not None
    assert "Active. The service is healthy." in durable
    assert "Work log" not in durable
    assert "Memory validation work" not in durable
    assert "UI styling" not in durable
    assert content_without_worklog("# Note\n\nPlain content.") is None


def test_project_context_records_copies_dicts() -> None:
    records = [
        {
            "id": "project-example",
            "content": PROJECT_BODY,
        }
    ]
    projected = project_context_records(records, "project status")
    assert records[0]["content"] == PROJECT_BODY
    assert "Work log omitted" in projected[0]["content"]


def test_get_relevant_context_projects_while_get_record_stays_full(
    tmp_path: Path,
) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "04-Projects" / "example.md",
        "project-example",
        title="Example Project Status",
        domain="04-Projects",
        record_type="project",
        body=PROJECT_BODY,
    )
    Indexer(vault, db).rebuild()
    runtime = McpRuntime(retriever=Retriever(db), db=db)
    server = build_mcp_server(LocalBackend(runtime))

    async def exercise() -> tuple[dict, dict, list, list]:
        async with Client(server) as client:
            context = await client.call_tool(
                "get_relevant_context",
                {"task": "What is the Example Project status?", "limit": 5},
            )
            project_context = await client.call_tool(
                "get_project_context",
                {"project": "Example Project Status", "limit": 5},
            )
            record = await client.call_tool(
                "get_knowledge_record",
                {"record_id": "project-example"},
            )
            search = await client.call_tool(
                "search_personal_knowledge",
                {"query": "Example Project Status", "limit": 5},
            )
        return (
            json.loads(context.content[0].text),
            json.loads(project_context.content[0].text),
            json.loads(record.content[0].text),
            json.loads(search.content[0].text),
        )

    package, project_records, full_record, search_records = anyio.run(exercise)
    context_record = package["records"][0]
    assert context_record["id"] == "project-example"
    assert "Work log omitted from projected context" in context_record["content"]
    assert "Memory validation work" not in context_record["content"]
    assert project_records[0]["id"] == "project-example"
    assert "Work log omitted from projected context" in project_records[0]["content"]
    assert "Memory validation work" in full_record["content"]
    assert "UI styling" in full_record["content"]
    assert search_records[0]["id"] == "project-example"
    assert "Memory validation work" in search_records[0]["content"]
