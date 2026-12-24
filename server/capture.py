"""Capture free-form Obsidian notes into valid PIR records."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

import yaml

from .attribution import (
    OWNER_WRITER,
    SERVICE_WRITER,
    normalize_timestamp,
    normalize_writer,
    utc_now,
)
from .constants import (
    CONFIDENCE_LEVELS,
    DOMAINS,
    RECORD_TYPES,
    SENSITIVITY_LEVELS,
)
from .db import Database
from .indexer import Indexer
from .projects import ID_PATTERN, slugify
from .vault import VaultRecordError, parse_frontmatter_text

logger = logging.getLogger(__name__)

INBOX_DIR = "Inbox"
DASHBOARD_PATH = "09-Dashboards/inbox.md"
DEFAULT_DOMAIN = "03-Knowledge"
DEFAULT_RECORD_TYPE = "knowledge"
DEFAULT_CONFIDENCE = "unverified"
DEFAULT_VERIFICATION = "pending"
DEFAULT_SENSITIVITY = "private"
H1_PATTERN = re.compile(r"^#\s+(.+)$", re.MULTILINE)
TYPE_PREFIXES = {
    "knowledge": "knowledge",
    "feedback": "feedback",
    "preference": "preference",
    "project": "project",
    "memory": "memory",
    "evidence": "evidence",
    "reference": "reference",
    "decision": "decision",
    "standard": "standard",
}
CAPTURE_LOCK = threading.Lock()


class CaptureError(Exception):
    """Raised when an inbox note cannot be captured."""


@dataclass(frozen=True)
class CaptureResult:
    source: str
    record_id: str
    path: str
    title: str
    domain: str
    record_type: str
    sensitivity: str
    status: str
    warnings: list[str] = field(default_factory=list)
    error: str | None = None


@dataclass(frozen=True)
class CaptureBatchResult:
    captured: list[CaptureResult]
    failed: list[CaptureResult]
    skipped: list[CaptureResult]


@dataclass(frozen=True)
class InboxNote:
    path: str
    title: str
    modified: str
    suggested_domain: str
    suggested_record_type: str


@dataclass(frozen=True)
class CapturePlan:
    source: Path
    source_relative: str
    destination: Path
    destination_relative: str
    text: str
    record_id: str
    title: str
    domain: str
    record_type: str
    sensitivity: str
    warnings: list[str]


def capture_note(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    path: str | Path,
    domain: str | None = None,
    record_type: str | None = None,
    sensitivity: str | None = None,
    confidence: str | None = None,
    title: str | None = None,
    record_id: str | None = None,
    tags: list[str] | None = None,
    related: list[str] | None = None,
    dry_run: bool = False,
    actor: str = "owner",
    writer: str = OWNER_WRITER,
) -> CaptureResult:
    writer = normalize_writer(writer, default=OWNER_WRITER)
    try:
        source = resolve_inbox_path(vault_path, path)
    except CaptureError as exc:
        db.log_event(
            "capture_path_rejected",
            None,
            actor,
            json.dumps(
                {
                    "path": str(path)[:300],
                    "error": str(exc)[:300],
                },
                ensure_ascii=False,
            ),
        )
        raise
    plan = _build_plan(
        vault_path,
        source,
        domain=domain,
        record_type=record_type,
        sensitivity=sensitivity,
        confidence=confidence,
        title=title,
        record_id=record_id,
        tags=tags or [],
        related=related or [],
        writer=writer,
    )

    if dry_run:
        return _result(plan, "dry-run")

    if plan.destination.exists():
        raise CaptureError(f"Destination already exists: {plan.destination}")

    plan.destination.parent.mkdir(parents=True, exist_ok=True)
    if plan.sensitivity == "restricted":
        plan.destination.parent.chmod(0o700)
    _atomic_write(plan.destination, plan.text, restricted=plan.sensitivity == "restricted")

    try:
        indexed = indexer.index_path(plan.destination)
    except Exception:
        plan.destination.unlink(missing_ok=True)
        raise
    if not indexed:
        plan.destination.unlink(missing_ok=True)
        raise CaptureError("The captured note failed validation and was not indexed.")

    warning = None
    try:
        source.unlink()
    except OSError as exc:
        warning = f"Record indexed but the inbox source could not be removed: {exc}"
        plan.warnings.append(warning)

    db.log_event(
        "note_captured",
        plan.record_id,
        actor,
        json.dumps(
            {
                "source": plan.source_relative,
                "path": plan.destination_relative,
                "domain": plan.domain,
                "record_type": plan.record_type,
                "sensitivity": plan.sensitivity,
                "writer": writer,
            },
            ensure_ascii=False,
        ),
    )

    try:
        refresh_inbox_dashboard(vault_path, db, indexer)
    except Exception:
        logger.exception("failed to refresh the inbox dashboard")

    return _result(plan, "captured", error=warning)


def capture_inbox(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    domain: str | None = None,
    record_type: str | None = None,
    sensitivity: str | None = None,
    confidence: str | None = None,
    tags: list[str] | None = None,
    related: list[str] | None = None,
    min_age_seconds: int = 0,
    dry_run: bool = False,
    actor: str = "owner",
    writer: str = OWNER_WRITER,
) -> CaptureBatchResult:
    with CAPTURE_LOCK:
        return _capture_inbox_locked(
            vault_path,
            db,
            indexer,
            domain=domain,
            record_type=record_type,
            sensitivity=sensitivity,
            confidence=confidence,
            tags=tags,
            related=related,
            min_age_seconds=min_age_seconds,
            dry_run=dry_run,
            actor=actor,
            writer=writer,
        )


def _capture_inbox_locked(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    domain: str | None,
    record_type: str | None,
    sensitivity: str | None,
    confidence: str | None,
    tags: list[str] | None,
    related: list[str] | None,
    min_age_seconds: int,
    dry_run: bool,
    actor: str,
    writer: str,
) -> CaptureBatchResult:
    captured: list[CaptureResult] = []
    failed: list[CaptureResult] = []
    skipped: list[CaptureResult] = []
    today = date.today().isoformat()
    now = time.time()

    for source in iter_inbox_files(vault_path):
        if _is_active_daily_note(vault_path, source, today):
            skipped.append(
                _skipped(
                    vault_path,
                    source,
                    "today's daily note is still active",
                )
            )
            continue
        if min_age_seconds > 0:
            age = now - source.stat().st_mtime
            if age < min_age_seconds:
                skipped.append(
                    _skipped(
                        vault_path,
                        source,
                        f"modified less than {min_age_seconds} seconds ago",
                    )
                )
                continue
        try:
            result = capture_note(
                vault_path,
                db,
                indexer,
                source,
                domain=domain,
                record_type=record_type,
                sensitivity=sensitivity,
                confidence=confidence,
                tags=tags,
                related=related,
                dry_run=dry_run,
                actor=actor,
                writer=writer,
            )
            captured.append(result)
        except CaptureError as exc:
            failed.append(_failed(vault_path, source, str(exc)))
        except Exception as exc:
            logger.exception("failed to capture %s", source)
            failed.append(_failed(vault_path, source, str(exc)))

    if not dry_run:
        try:
            refresh_inbox_dashboard(vault_path, db, indexer)
        except Exception:
            logger.exception("failed to refresh the inbox dashboard")

    return CaptureBatchResult(captured=captured, failed=failed, skipped=skipped)


def capture_status(
    vault_path: Path,
    db: Database,
    indexer: Indexer | None = None,
    refresh: bool = False,
    force: bool = False,
) -> dict:
    inbox = inbox_notes(vault_path)
    errors = index_errors(db)
    if refresh and indexer is not None:
        try:
            refresh_inbox_dashboard(vault_path, db, indexer, force=force)
        except Exception:
            logger.exception("failed to refresh the inbox dashboard")
    return {
        "inbox_count": len(inbox),
        "inbox": [asdict(note) for note in inbox],
        "index_errors": errors,
        "last_sync_at": db.get_meta("last_sync_at"),
    }


def inbox_notes(vault_path: Path) -> list[InboxNote]:
    notes: list[InboxNote] = []
    for path in iter_inbox_files(vault_path):
        text = path.read_text(encoding="utf-8")
        data, body, _ = _parse_optional_frontmatter(text)
        title = _title(path, data, body)
        default_domain, default_type = _defaults_for_path(vault_path, path)
        domain = (
            data.get("domain")
            if data.get("domain") in DOMAINS
            else default_domain
        )
        record_type = (
            data.get("record_type")
            if data.get("record_type") in RECORD_TYPES
            else default_type
        )
        notes.append(
            InboxNote(
                path=_relative(vault_path, path),
                title=title,
                modified=datetime.fromtimestamp(path.stat().st_mtime).strftime(
                    "%Y-%m-%d %H:%M"
                ),
                suggested_domain=str(domain),
                suggested_record_type=str(record_type),
            )
        )
    return notes


def iter_inbox_files(vault_path: Path) -> list[Path]:
    root = (vault_path / INBOX_DIR).resolve()
    if not root.is_dir():
        return []
    files: list[Path] = []
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if path.name == "README.md":
            continue
        if path.name.endswith(".tmp"):
            continue
        if path.is_symlink():
            continue
        try:
            resolved = path.resolve(strict=True)
        except OSError:
            continue
        if not resolved.is_relative_to(root) or not resolved.is_file():
            continue
        files.append(path)
    return files


def resolve_inbox_path(vault_path: Path, path: str | Path) -> Path:
    root = (vault_path / INBOX_DIR).resolve()
    candidate = Path(path)
    if not candidate.is_absolute():
        if candidate.parts and candidate.parts[0] == INBOX_DIR:
            candidate = vault_path / candidate
        else:
            candidate = root / candidate
    if candidate.is_symlink():
        raise CaptureError("Symbolic links are not allowed in Inbox capture.")
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise CaptureError(f"Cannot resolve inbox path: {path}") from exc
    if not resolved.is_relative_to(root):
        raise CaptureError("Only files under vault/Inbox can be captured.")
    if resolved.suffix != ".md":
        raise CaptureError("Only Markdown files can be captured.")
    if not resolved.is_file():
        raise CaptureError(f"Inbox file not found: {path}")
    return resolved


def index_errors(db: Database) -> list[dict[str, str]]:
    raw = db.get_meta("last_sync_errors")
    if not raw:
        return []
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return [{"path": "unknown", "error": raw}]
    if not isinstance(value, list):
        return []
    errors: list[dict[str, str]] = []
    for item in value:
        if isinstance(item, dict):
            errors.append(
                {
                    "path": str(item.get("path", "unknown")),
                    "error": str(item.get("error", "unknown error")),
                }
            )
        elif isinstance(item, str):
            errors.append({"path": "unknown", "error": item})
    return errors


def refresh_inbox_dashboard(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    force: bool = False,
) -> Path | None:
    notes = inbox_notes(vault_path)
    errors = index_errors(db)
    last_sync_at = db.get_meta("last_sync_at") or "never"
    path = vault_path / DASHBOARD_PATH

    if not notes and not errors and not path.exists() and not force:
        return None

    note_rows = [
        "| Note | Title | Modified | Suggested destination |",
        "| --- | --- | --- | --- |",
    ]
    for note in notes:
        note_rows.append(
            f"| `{_cell(note.path)}` | {_cell(note.title)} | {note.modified} | "
            f"{note.suggested_domain} / {note.suggested_record_type} |"
        )
    if not notes:
        note_rows = ["The inbox is empty."]

    error_rows = ["| File | Error |", "| --- | --- |"]
    for item in errors:
        error_rows.append(f"| `{_cell(item['path'])}` | {_cell(item['error'])} |")
    if not errors:
        error_rows = ["No indexing errors."]

    body = "\n".join(
        [
            "# Inbox",
            "",
            "Generated from `vault/Inbox` and the last index sync. Do not edit by hand.",
            "",
            "## Notes waiting for capture",
            "",
            *note_rows,
            "",
            "## Indexing problems",
            "",
            *error_rows,
            "",
            "## Capture",
            "",
            "```sh",
            'uv run pir capture note "Inbox/my-note.md"',
            "uv run pir capture all",
            "uv run pir capture status",
            "```",
            "",
            "Capture writes the frontmatter, moves the note into its domain folder, indexes it, and removes the inbox source. The body is preserved.",
            "",
            f"Last sync: {last_sync_at}",
            "",
        ]
    )

    existing: dict = {}
    existing_body = ""
    if path.exists():
        try:
            parsed, existing_body = parse_frontmatter_text(
                path.read_text(encoding="utf-8")
            )
            if isinstance(parsed, dict):
                existing = parsed
        except Exception:
            existing = {}
            existing_body = ""

    if path.exists() and existing_body.strip() == body.strip():
        return None

    today = date.today().isoformat()
    now = utc_now()
    version = int(existing.get("version", 0)) + 1
    frontmatter = {
        "id": "dashboard-inbox",
        "title": "Inbox",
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
        "sources": ["generated:inbox"],
        "related": ["dashboard-personal-overview", "dashboard-project-register"],
        "tags": ["dashboard", "inbox", "capture"],
        "version": version,
    }
    text = _compose(frontmatter, body)

    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(path, text)
    if not indexer.index_path(path):
        raise CaptureError("The inbox dashboard failed validation and was not indexed.")
    return path


def _build_plan(
    vault_path: Path,
    source: Path,
    domain: str | None,
    record_type: str | None,
    sensitivity: str | None,
    confidence: str | None,
    title: str | None,
    record_id: str | None,
    tags: list[str],
    related: list[str],
    writer: str,
) -> CapturePlan:
    text = source.read_text(encoding="utf-8")
    data, body, warnings = _parse_optional_frontmatter(text)
    default_domain, default_type = _defaults_for_path(vault_path, source)

    final_domain = domain or data.get("domain")
    if final_domain not in DOMAINS:
        final_domain = default_domain

    final_type = record_type or data.get("record_type")
    if final_type not in RECORD_TYPES:
        final_type = default_type

    final_confidence = confidence or data.get("confidence")
    if final_confidence not in CONFIDENCE_LEVELS:
        final_confidence = DEFAULT_CONFIDENCE

    final_sensitivity = sensitivity or data.get("sensitivity")
    if final_sensitivity not in SENSITIVITY_LEVELS:
        final_sensitivity = DEFAULT_SENSITIVITY
    if final_sensitivity == "secret":
        raise CaptureError("Secret sensitivity is not allowed in the vault.")

    final_title = " ".join(
        str(title or data.get("title") or _title(source, data, body)).split()
    ).strip()
    if not final_title:
        raise CaptureError("The note needs a title or a filename.")

    existing_ids = _existing_ids(vault_path)
    final_id = record_id or data.get("id")
    if final_id is None:
        final_id = _new_id(final_type, final_title, existing_ids)
    else:
        final_id = str(final_id).strip()
        if not ID_PATTERN.fullmatch(final_id):
            raise CaptureError("Record id must be lowercase kebab case.")
        if final_id in existing_ids:
            raise CaptureError(f"Record id already exists: {final_id}")

    if final_sensitivity == "restricted":
        if final_domain != "07-Memory":
            raise CaptureError(
                "Restricted records must use the 07-Memory domain and the restricted folder."
            )
        destination = vault_path / "07-Memory" / "restricted" / f"{final_id}.md"
    else:
        destination = vault_path / str(final_domain) / f"{final_id}.md"

    if destination.exists():
        raise CaptureError(f"Destination already exists: {destination}")

    today = date.today().isoformat()
    now = utc_now()
    writer = normalize_writer(writer, default=OWNER_WRITER)
    created = _iso_date(data.get("created")) or today
    created_by = normalize_writer(data.get("created_by"), default=OWNER_WRITER)
    created_at = normalize_timestamp(data.get("created_at")) or now
    updated = today
    last_verified = today
    review_after = _iso_date(data.get("review_after"))

    source_relative = _relative(vault_path, source)
    sources = _string_list(data.get("sources"))
    source_label = f"obsidian:{source_relative}"
    if source_label not in sources:
        sources.append(source_label)
    related_values = _merge_lists(_string_list(data.get("related")), related)
    tag_values = _merge_lists(_string_list(data.get("tags")), tags)

    try:
        version = max(1, int(data.get("version", 1) or 1))
    except (TypeError, ValueError):
        version = 1

    frontmatter = dict(data)
    frontmatter.update(
        {
            "id": final_id,
            "title": final_title,
            "domain": final_domain,
            "record_type": final_type,
            "confidence": final_confidence,
            "verification": str(data.get("verification") or DEFAULT_VERIFICATION),
            "created": created,
            "created_by": created_by,
            "created_at": created_at,
            "updated": updated,
            "updated_by": writer,
            "updated_at": now,
            "last_verified": last_verified,
            "review_after": review_after,
            "sensitivity": final_sensitivity,
            "sources": sources,
            "related": related_values,
            "tags": tag_values,
            "version": version,
        }
    )

    destination_text = _compose(frontmatter, body)
    return CapturePlan(
        source=source,
        source_relative=source_relative,
        destination=destination,
        destination_relative=_relative(vault_path, destination),
        text=destination_text,
        record_id=final_id,
        title=final_title,
        domain=str(final_domain),
        record_type=str(final_type),
        sensitivity=str(final_sensitivity),
        warnings=warnings,
    )


def _parse_optional_frontmatter(text: str) -> tuple[dict, str, list[str]]:
    try:
        data, body = parse_frontmatter_text(text)
    except VaultRecordError as exc:
        return {}, text, [f"Frontmatter was not parsed and remains in the body: {exc}"]
    if data is None:
        return {}, text, []
    return data, body, []


def _title(path: Path, data: dict, body: str) -> str:
    title = data.get("title")
    if isinstance(title, str) and title.strip():
        return title.strip()
    match = H1_PATTERN.search(body)
    if match:
        return match.group(1).strip()
    return path.stem.replace("-", " ").replace("_", " ").strip() or path.stem


def _new_id(record_type: str, title: str, existing: set[str]) -> str:
    prefix = TYPE_PREFIXES.get(record_type, "note")
    base = f"{prefix}-{slugify(title)}"
    if base not in existing:
        return base
    digest = hashlib.sha256(title.encode("utf-8")).hexdigest()[:4]
    candidate = f"{base}-{digest}"
    index = 2
    while candidate in existing:
        candidate = f"{base}-{digest}-{index}"
        index += 1
    return candidate


def _existing_ids(vault_path: Path) -> set[str]:
    ids: set[str] = set()
    for path in vault_path.rglob("*.md"):
        relative = path.relative_to(vault_path)
        if relative.parts and (
            relative.parts[0] in {"Inbox", "Templates"}
            or any(part.startswith(".") for part in relative.parts)
        ):
            continue
        try:
            data, _ = parse_frontmatter_text(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict) and isinstance(data.get("id"), str):
            ids.add(data["id"])
    return ids


def _iso_date(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None
    return None


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if isinstance(item, str) and item.strip()]


def _merge_lists(left: list[str], right: list[str]) -> list[str]:
    return list(dict.fromkeys([*left, *right]))


def _relative(vault_path: Path, path: Path) -> str:
    return path.resolve().relative_to(vault_path.resolve()).as_posix()


def _result(plan: CapturePlan, status: str, error: str | None = None) -> CaptureResult:
    return CaptureResult(
        source=plan.source_relative,
        record_id=plan.record_id,
        path=plan.destination_relative,
        title=plan.title,
        domain=plan.domain,
        record_type=plan.record_type,
        sensitivity=plan.sensitivity,
        status=status,
        warnings=list(plan.warnings),
        error=error,
    )


def _failed(vault_path: Path, source: Path, error: str) -> CaptureResult:
    return CaptureResult(
        source=_relative(vault_path, source),
        record_id="",
        path="",
        title=source.stem,
        domain="",
        record_type="",
        sensitivity="",
        status="failed",
        error=error,
    )


def _skipped(vault_path: Path, source: Path, reason: str) -> CaptureResult:
    return CaptureResult(
        source=_relative(vault_path, source),
        record_id="",
        path="",
        title=source.stem,
        domain="",
        record_type="",
        sensitivity="",
        status="skipped",
        error=reason,
    )


def _is_active_daily_note(vault_path: Path, source: Path, today: str) -> bool:
    try:
        relative = source.relative_to(vault_path / INBOX_DIR).as_posix()
    except ValueError:
        return False
    if not relative.startswith("Daily/"):
        return False
    return source.stem == today


def _defaults_for_path(vault_path: Path, source: Path) -> tuple[str, str]:
    try:
        relative = source.relative_to(vault_path / INBOX_DIR).as_posix()
    except ValueError:
        return DEFAULT_DOMAIN, DEFAULT_RECORD_TYPE
    if relative.startswith("Daily/"):
        return "07-Memory", "memory"
    return DEFAULT_DOMAIN, DEFAULT_RECORD_TYPE


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _compose(frontmatter: dict, body: str) -> str:
    dumped = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True)
    return f"---\n{dumped}---\n\n{body.rstrip()}\n"


def _atomic_write(path: Path, text: str, restricted: bool = False) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    if restricted:
        temporary.chmod(0o600)
    os.replace(temporary, path)
    if restricted:
        path.chmod(0o600)
