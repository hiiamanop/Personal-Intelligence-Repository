"""Project records, work log capture, and project dashboards."""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from .attribution import OWNER_WRITER, SERVICE_WRITER, normalize_writer, utc_now
from .db import Database
from .indexer import Indexer
from .vault import parse_frontmatter_text

logger = logging.getLogger(__name__)

ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SLUG_PATTERN = re.compile(r"[^a-z0-9]+")
WORKLOG_HEADING = "## Work log"
STATUS_HEADING = "## Status"
DASHBOARD_PATH = "09-Dashboards/project-register.md"
PLACEHOLDER_MARKERS = (
    "Define the important components",
    "List the technical",
    "Define the first milestone",
    "New project. No work started yet.",
    "Not documented yet.",
    "None recorded yet.",
    "No work has been logged yet.",
    "Not yet documented",
)


class ProjectError(Exception):
    """Raised when a project record cannot be created or updated."""


@dataclass(frozen=True)
class ProjectResult:
    record_id: str
    path: str
    subfolder: bool
    dashboard_link: str
    repo: str | None = None


@dataclass(frozen=True)
class ProjectWorkLogResult:
    record_id: str
    path: str
    entry_date: str
    title: str
    version: int
    dashboard_path: str | None = None


@dataclass(frozen=True)
class ProjectDashboardResult:
    path: str
    projects: int


@dataclass(frozen=True)
class ProjectAuditResult:
    root: str
    repositories: list[str]
    recorded: list[str]
    missing: list[str]
    created: list[str]
    incomplete: list[str]
    errors: list[str]


def slugify(text: str) -> str:
    slug = SLUG_PATTERN.sub("-", text.lower()).strip("-")
    return (slug or "project")[:60].strip("-")


def create_project(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    name: str,
    description: str = "",
    project_id: str | None = None,
    subfolder: bool = False,
    repo: str | None = None,
    actor: str = "owner",
    writer: str = OWNER_WRITER,
) -> ProjectResult:
    name = name.strip()
    writer = normalize_writer(writer, default=OWNER_WRITER)
    if not name:
        raise ProjectError("Project name is required.")

    slug = slugify(name)
    record_id = project_id or f"project-{slug}"
    if not ID_PATTERN.fullmatch(record_id):
        raise ProjectError("Project id must be lowercase kebab case.")

    if subfolder:
        path = vault_path / "04-Projects" / slug / "project.md"
    else:
        path = vault_path / "04-Projects" / f"{record_id}.md"

    if path.exists():
        raise ProjectError(f"Project file already exists: {path}")

    with db.connect() as connection:
        existing = connection.execute(
            "SELECT id FROM records WHERE id = ?", (record_id,)
        ).fetchone()
    if existing:
        raise ProjectError(f"Project record already exists: {record_id}")

    today = date.today().isoformat()
    now = utc_now()
    frontmatter = {
        "id": record_id,
        "title": name,
        "domain": "04-Projects",
        "record_type": "project",
        "confidence": "confirmed",
        "verification": "verified-by-owner",
        "created": today,
        "created_by": writer,
        "created_at": now,
        "updated": today,
        "updated_by": writer,
        "updated_at": now,
        "last_verified": today,
        "review_after": None,
        "sensitivity": "private",
        "sources": ["cli:project-new"],
        "repo": repo,
        "related": [],
        "tags": ["project"],
        "version": 1,
    }
    objective = description.strip() or "Not documented yet."
    body = "\n".join(
        [
            f"# {name}",
            "",
            "## Objective",
            "",
            objective,
            "",
            "## Status",
            "",
            "New project. No work has been logged yet.",
            "",
            "## Architecture",
            "",
            "Not documented yet.",
            "",
            "## Constraints",
            "",
            "Not documented yet.",
            "",
            "## Decisions",
            "",
            "None recorded yet.",
            "",
            "## Lessons",
            "",
            "None recorded yet.",
            "",
            "## Next milestone",
            "",
            "Not defined yet.",
            "",
            "## Work log",
            "",
            "No work has been logged yet.",
            "",
        ]
    )
    text = _compose(frontmatter, body)

    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(path, text)

    try:
        indexed = indexer.index_path(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    if not indexed:
        path.unlink(missing_ok=True)
        raise ProjectError("The project record failed validation and was not indexed.")

    db.log_event(
        "project_created",
        record_id,
        actor,
        json.dumps(
            {
                "name": name,
                "path": path.relative_to(vault_path).as_posix(),
                "writer": writer,
            },
            ensure_ascii=False,
        ),
    )

    try:
        refresh_project_dashboard(vault_path, db, indexer)
    except Exception:
        logger.exception("failed to refresh the project dashboard")

    return ProjectResult(
        record_id=record_id,
        path=path.relative_to(vault_path).as_posix(),
        subfolder=subfolder,
        dashboard_link=f"[[{path.relative_to(vault_path).with_suffix('').as_posix()}]]",
        repo=repo,
    )


def append_work_log(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    project: str,
    title: str,
    goal: str,
    actions: list[str],
    decisions: list[str] | None = None,
    evidence: list[str] | None = None,
    next_step: str | None = None,
    status: str | None = None,
    entry_date: str | None = None,
    actor: str = "owner",
    writer: str = OWNER_WRITER,
) -> ProjectWorkLogResult:
    writer = normalize_writer(writer, default=OWNER_WRITER)
    title = " ".join(title.split()).strip()
    goal = " ".join(goal.split()).strip()
    action_items = [_one_line(item) for item in actions if item.strip()]
    decision_items = [_one_line(item) for item in (decisions or []) if item.strip()]
    evidence_items = [_one_line(item) for item in (evidence or []) if item.strip()]
    next_item = _one_line(next_step) if next_step and next_step.strip() else None
    status_text = status.strip() if status and status.strip() else None

    if not title:
        raise ProjectError("Work log title is required.")
    if len(title) > 200:
        raise ProjectError("Work log title must be 200 characters or fewer.")
    if not goal:
        raise ProjectError("Work log goal is required.")
    if len(goal) > 2000:
        raise ProjectError("Work log goal must be 2000 characters or fewer.")
    if not action_items:
        raise ProjectError("At least one work log action is required.")
    if len(action_items) > 50 or len(decision_items) > 50 or len(evidence_items) > 50:
        raise ProjectError("Work log lists are limited to 50 items each.")
    for label, items in (
        ("action", action_items),
        ("decision", decision_items),
        ("evidence", evidence_items),
    ):
        if any(len(item) > 2000 for item in items):
            raise ProjectError(
                f"Each work log {label} must be 2000 characters or fewer."
            )
    if next_item and len(next_item) > 2000:
        raise ProjectError("Work log next step must be 2000 characters or fewer.")
    if status_text and len(status_text) > 2000:
        raise ProjectError("Work log status must be 2000 characters or fewer.")

    today = date.today().isoformat()
    now = utc_now()
    log_date = (entry_date or today).strip()
    try:
        date.fromisoformat(log_date)
    except ValueError as exc:
        raise ProjectError("Work log date must use YYYY-MM-DD.") from exc

    record = resolve_project(vault_path, project)
    path = vault_path / record["path"]
    original = path.read_text(encoding="utf-8")
    data, body = parse_frontmatter_text(original)
    if not isinstance(data, dict):
        raise ProjectError(f"Project record has no valid frontmatter: {record['path']}")

    version = int(data.get("version", 1)) + 1
    data["updated"] = today
    data["updated_by"] = writer
    data["updated_at"] = now
    data["last_verified"] = today
    data["version"] = version

    if status_text:
        body = _replace_section(body, STATUS_HEADING, status_text)
    entry = _render_entry(
        log_date,
        title,
        goal,
        action_items,
        decision_items,
        evidence_items,
        next_item,
        writer,
        now,
    )
    body = _insert_worklog(body, entry)
    updated_text = _compose(data, body)

    _atomic_write(path, updated_text)
    try:
        indexed = indexer.index_path(path)
    except Exception:
        _atomic_write(path, original)
        indexer.index_path(path)
        raise
    if not indexed:
        _atomic_write(path, original)
        indexer.index_path(path)
        raise ProjectError(
            "The updated project record failed validation and was not indexed."
        )

    db.log_event(
        "worklog_appended",
        record["id"],
        actor,
        json.dumps(
            {
                "title": title,
                "date": log_date,
                "version": version,
                "path": record["path"],
                "writer": writer,
            },
            ensure_ascii=False,
        ),
    )

    dashboard_path: str | None = None
    try:
        dashboard = refresh_project_dashboard(vault_path, db, indexer)
        dashboard_path = dashboard.path
    except Exception:
        logger.exception("failed to refresh the project dashboard")

    return ProjectWorkLogResult(
        record_id=str(record["id"]),
        path=str(record["path"]),
        entry_date=log_date,
        title=title,
        version=version,
        dashboard_path=dashboard_path,
    )


def refresh_project_dashboard(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
) -> ProjectDashboardResult:
    records = _project_records(vault_path)
    records.sort(key=lambda record: str(record.get("title") or ""))
    records.sort(key=lambda record: str(record.get("updated") or ""), reverse=True)

    rows: list[str] = []
    for record in records:
        body = str(record.get("body") or "")
        status = _one_line(_section_text(body, STATUS_HEADING)) or "-"
        latest = _latest_worklog_date(body) or "-"
        updated = str(record.get("updated") or "-")
        repo = str(record.get("repo") or "-")
        path = Path(str(record["path"])).with_suffix("").as_posix()
        link = f"[[{path}\\|{_cell(str(record['title']), 80)}]]"
        repository = f"`{repo}`" if repo != "-" else "-"
        rows.append(
            f"| {link} | {_cell(status, 120)} | {latest} | {updated} | {_cell(repository, 100)} |"
        )

    if rows:
        table = "\n".join(
            [
                "| Project | Status | Last work log | Updated | Repository |",
                "| --- | --- | --- | --- | --- |",
                *rows,
            ]
        )
    else:
        table = "No project records yet."

    path = vault_path / DASHBOARD_PATH
    existing: dict = {}
    if path.exists():
        try:
            parsed, _ = parse_frontmatter_text(path.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                existing = parsed
        except Exception:
            existing = {}

    today = date.today().isoformat()
    now = utc_now()
    version = int(existing.get("version", 0)) + 1
    frontmatter = {
        "id": "dashboard-project-register",
        "title": "Project Register",
        "domain": "09-Dashboards",
        "record_type": "dashboard",
        "confidence": "confirmed",
        "verification": "verified-by-owner",
        "created": existing.get("created") or today,
        "created_by": existing.get("created_by") or SERVICE_WRITER,
        "created_at": existing.get("created_at") or now,
        "updated": today,
        "updated_by": SERVICE_WRITER,
        "updated_at": now,
        "last_verified": today,
        "review_after": None,
        "sensitivity": "private",
        "sources": ["generated:project-register"],
        "related": ["dashboard-active-projects", "dashboard-personal-overview"],
        "tags": ["dashboard", "projects"],
        "version": version,
    }
    body = "\n".join(
        [
            "# Project Register",
            "",
            "Generated from the project records in `04-Projects`. Do not edit the table by hand. Run `pir project dashboard` to refresh it.",
            "",
            table,
            "",
            "## Add a work log entry",
            "",
            "Append a structured entry at the end of a work session.",
            "",
            "```sh",
            'uv run pir log add <project> --title "..." --goal "..." --action "..." --next "..."',
            "```",
            "",
            "The `append_work_log` MCP tool writes the same entry from an agent session. The entry goes into the project record, not into a separate chat transcript.",
            "",
        ]
    )
    text = _compose(frontmatter, body)

    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(path, text)
    indexed = indexer.index_path(path)
    if not indexed:
        raise ProjectError("The project dashboard failed validation and was not indexed.")

    return ProjectDashboardResult(
        path=DASHBOARD_PATH,
        projects=len(records),
    )


def project_summaries(vault_path: Path, directory: str | None = None) -> dict:
    records = _project_records(vault_path)
    summaries: list[dict] = []
    for record in records:
        body = str(record.get("body") or "")
        latest_date, latest_title = _latest_worklog_entry(body)
        summaries.append(
            {
                "id": record.get("id"),
                "title": record.get("title"),
                "path": record.get("path"),
                "status": _one_line(_section_text(body, STATUS_HEADING))
                or "No status recorded.",
                "latest_worklog": latest_date,
                "latest_worklog_title": latest_title,
                "repo": record.get("repo"),
                "issues": _record_issues(record),
            }
        )

    return {
        "current": _match_project_directory(summaries, directory),
        "attention": [summary for summary in summaries if summary["issues"]],
        "projects": len(summaries),
    }


def list_projects(db: Database, limit: int = 100) -> list[dict]:
    with db.connect() as connection:
        rows = connection.execute(
            """
            SELECT id, title, path, updated
            FROM records
            WHERE domain = '04-Projects' AND record_type = 'project'
            ORDER BY updated DESC, title ASC
            LIMIT ?
            """,
            (max(1, min(limit, 500)),),
        ).fetchall()
    return [dict(row) for row in rows]


def scan_repositories(root: Path) -> list[Path]:
    root = root.expanduser()
    if not root.is_dir():
        return []
    return sorted(
        child
        for child in root.iterdir()
        if child.is_dir() and not child.name.startswith(".") and (child / ".git").exists()
    )


def resolve_project(vault_path: Path, query: str) -> dict:
    normalized = _one_line(query).lower()
    if not normalized:
        raise ProjectError("Project name is required.")

    matches: list[dict] = []
    for record in _project_records(vault_path):
        record_id = str(record.get("id") or "")
        title = str(record.get("title") or "")
        path = Path(str(record.get("path") or ""))
        keys = {
            record_id.lower(),
            record_id.removeprefix("project-").lower(),
            title.lower(),
            slugify(title),
            path.stem.lower(),
            path.parent.name.lower(),
            f"project-{normalized}",
        }
        if normalized in keys:
            matches.append(record)

    if not matches:
        raise ProjectError(f"Project not found: {query}")
    if len(matches) > 1:
        names = ", ".join(str(match["id"]) for match in matches)
        raise ProjectError(f"Project name is ambiguous: {query}. Matches: {names}")
    return matches[0]


def audit_projects(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    root: Path,
    fix: bool = False,
    subfolder: bool = False,
) -> ProjectAuditResult:
    repositories = scan_repositories(root)
    records = _project_records(vault_path)
    recorded = _recorded_repos(records)
    missing = _missing_repos(repositories, recorded)

    created: list[str] = []
    errors: list[str] = []
    if fix:
        known = set(recorded)
        for repository in repositories:
            if str(repository.resolve()) in known:
                continue
            title = repository.name.replace("-", " ").replace("_", " ").title()
            try:
                result = create_project(
                    vault_path,
                    db,
                    indexer,
                    name=title,
                    description=f"Project record created by audit for {repository}.",
                    repo=str(repository),
                    subfolder=subfolder,
                )
                created.append(result.record_id)
            except ProjectError as exc:
                errors.append(f"{repository}: {exc}")

        records = _project_records(vault_path)
        recorded = _recorded_repos(records)
        missing = _missing_repos(repositories, recorded)

    return ProjectAuditResult(
        root=str(root.expanduser().resolve()),
        repositories=[str(repository.resolve()) for repository in repositories],
        recorded=sorted(set(recorded)),
        missing=missing,
        created=created,
        incomplete=_incomplete_projects(records),
        errors=errors,
    )


def _project_records(vault_path: Path) -> list[dict]:
    records: list[dict] = []
    projects = vault_path / "04-Projects"
    if not projects.is_dir():
        return records
    for path in sorted(projects.rglob("*.md")):
        if path.name == "README.md":
            continue
        try:
            text = path.read_text(encoding="utf-8")
            data, body = parse_frontmatter_text(text)
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        if data.get("domain") != "04-Projects" or data.get("record_type") != "project":
            continue
        records.append(
            {
                "id": data.get("id"),
                "title": data.get("title"),
                "path": path.relative_to(vault_path).as_posix(),
                "repo": data.get("repo"),
                "updated": _iso(data.get("updated")),
                "created": _iso(data.get("created")),
                "version": data.get("version", 1),
                "body": body,
            }
        )
    return records


def _recorded_repos(records: list[dict]) -> list[str]:
    return [
        str(Path(str(record["repo"])).expanduser().resolve())
        for record in records
        if record.get("repo")
    ]


def _missing_repos(repositories: list[Path], recorded: list[str]) -> list[str]:
    known = set(recorded)
    return [
        str(repository.resolve())
        for repository in repositories
        if str(repository.resolve()) not in known
    ]


def _incomplete_projects(records: list[dict]) -> list[str]:
    issues: list[str] = []
    for record in records:
        problems = _record_issues(record)
        if problems:
            issues.append(f"{record.get('id')}: {', '.join(problems)}")
    return issues


def _record_issues(record: dict) -> list[str]:
    body = str(record.get("body") or "")
    problems: list[str] = []
    if not _has_worklog_entry(body):
        problems.append("no work log entry")
    if any(marker in body for marker in PLACEHOLDER_MARKERS):
        problems.append("placeholder content remains")
    status = _section_text(body, STATUS_HEADING)
    if not status or "New project" in status:
        problems.append("status not updated")
    return problems


def _latest_worklog_entry(body: str) -> tuple[str | None, str | None]:
    section = _section_text(body, WORKLOG_HEADING)
    match = re.search(
        r"^### (\d{4}-\d{2}-\d{2}) [—-] (.+)$",
        section,
        re.MULTILINE,
    )
    if not match:
        return None, None
    return match.group(1), match.group(2).strip()


def _match_project_directory(
    summaries: list[dict],
    directory: str | None,
) -> dict | None:
    if not directory:
        return None
    try:
        target = Path(directory).expanduser().resolve()
    except (OSError, ValueError):
        return None

    matches: list[tuple[int, dict]] = []
    for summary in summaries:
        repo = summary.get("repo")
        if not repo:
            continue
        try:
            repo_path = Path(str(repo)).expanduser().resolve()
        except (OSError, ValueError):
            continue
        if target == repo_path or target.is_relative_to(repo_path):
            matches.append((len(str(repo_path)), summary))

    if not matches:
        return None
    return max(matches, key=lambda item: item[0])[1]


def _render_entry(
    log_date: str,
    title: str,
    goal: str,
    actions: list[str],
    decisions: list[str],
    evidence: list[str],
    next_step: str | None,
    writer: str,
    recorded_at: str,
) -> str:
    lines = [
        f"### {log_date} — {title}",
        "",
        f"Written by {writer} at {recorded_at}.",
        "",
        f"- Goal. {goal}",
        "- Actions.",
    ]
    lines.extend(f"  - {item}" for item in actions)
    if decisions:
        lines.append("- Decisions.")
        lines.extend(f"  - {item}" for item in decisions)
    if evidence:
        lines.append("- Evidence.")
        lines.extend(f"  - {item}" for item in evidence)
    if next_step:
        lines.append(f"- Next. {next_step}")
    return "\n".join(lines)


def _insert_worklog(body: str, entry: str) -> str:
    lines = body.splitlines()
    bounds = _section_bounds(lines, WORKLOG_HEADING)
    entry_lines = entry.strip().splitlines()

    if bounds is None:
        text = body.rstrip()
        if text:
            text += "\n\n"
        text += f"{WORKLOG_HEADING}\n\n" + "\n".join(entry_lines) + "\n"
        return text

    start, end = bounds
    existing = [line for line in lines[start:end] if line.strip() != "No work has been logged yet."]
    while existing and not existing[0].strip():
        existing.pop(0)
    while existing and not existing[-1].strip():
        existing.pop()

    new_lines = (
        lines[:start]
        + [""]
        + entry_lines
        + ([""] + existing if existing else [])
        + [""]
        + lines[end:]
    )
    return "\n".join(new_lines).strip("\n") + "\n"


def _replace_section(body: str, heading: str, content: str) -> str:
    lines = body.splitlines()
    bounds = _section_bounds(lines, heading)
    content_lines = content.strip().splitlines()

    if bounds is None:
        text = body.rstrip()
        if text:
            text += "\n\n"
        text += f"{heading}\n\n" + "\n".join(content_lines) + "\n"
        return text

    start, end = bounds
    new_lines = lines[:start] + [""] + content_lines + [""] + lines[end:]
    return "\n".join(new_lines).strip("\n") + "\n"


def _section_bounds(lines: list[str], heading: str) -> tuple[int, int] | None:
    for index, line in enumerate(lines):
        if line.strip() != heading:
            continue
        start = index + 1
        end = len(lines)
        for cursor in range(start, len(lines)):
            if lines[cursor].startswith("## "):
                end = cursor
                break
        return start, end
    return None


def _section_text(body: str, heading: str) -> str:
    lines = body.splitlines()
    bounds = _section_bounds(lines, heading)
    if bounds is None:
        return ""
    start, end = bounds
    return "\n".join(lines[start:end]).strip()


def _has_worklog_entry(body: str) -> bool:
    section = _section_text(body, WORKLOG_HEADING)
    return bool(re.search(r"^### \d{4}-\d{2}-\d{2}", section, re.MULTILINE))


def _latest_worklog_date(body: str) -> str | None:
    section = _section_text(body, WORKLOG_HEADING)
    dates = re.findall(r"^### (\d{4}-\d{2}-\d{2})", section, re.MULTILINE)
    return max(dates) if dates else None


def _one_line(text: str | None) -> str:
    return " ".join(str(text or "").split()).strip()


def _cell(text: str, limit: int) -> str:
    value = _one_line(text).replace("|", "\\|")
    if len(value) > limit:
        value = value[: limit - 3].rstrip() + "..."
    return value or "-"


def _iso(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _compose(frontmatter: dict, body: str) -> str:
    dumped = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True)
    return f"---\n{dumped}---\n\n{body.strip()}\n"


def _atomic_write(path: Path, text: str) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)
