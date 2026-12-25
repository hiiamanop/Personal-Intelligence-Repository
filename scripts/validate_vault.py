#!/usr/bin/env python3
"""Validate PIR Markdown records."""

from __future__ import annotations

import argparse
import re
import stat
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml

from server.constants import (
    CONFIDENCE_LEVELS,
    DOMAINS,
    RECORD_TYPES,
    SENSITIVITY_LEVELS,
)
REQUIRED_FIELDS = {
    "id",
    "title",
    "domain",
    "record_type",
    "confidence",
    "verification",
    "created",
    "updated",
    "last_verified",
    "review_after",
    "sensitivity",
    "sources",
    "related",
    "tags",
    "version",
}
LIST_FIELDS = ("sources", "related", "tags")
DATE_FIELDS = ("created", "updated", "last_verified", "review_after")
WRITER_FIELDS = ("created_by", "updated_by")
TIMESTAMP_FIELDS = ("created_at", "updated_at")
WRITER_PAIRS = (("created_by", "created_at"), ("updated_by", "updated_at"))
RECORD_STATUSES = {"active", "deprecated"}
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def parse_frontmatter(path: Path) -> dict[str, Any] | None:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("unterminated YAML frontmatter") from exc
    raw = "\n".join(lines[1:end])
    data = yaml.safe_load(raw)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a mapping")
    return data


def as_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise ValueError("expected an ISO date or null")


def as_datetime(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    else:
        raise ValueError("expected an ISO 8601 timestamp or null")
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


def validate_record(path: Path, data: dict[str, Any], vault: Path) -> list[str]:
    errors: list[str] = []
    missing = sorted(REQUIRED_FIELDS - data.keys())
    if missing:
        errors.append(f"missing fields: {', '.join(missing)}")

    record_id = data.get("id")
    if not isinstance(record_id, str) or not ID_PATTERN.fullmatch(record_id):
        errors.append("id must be lowercase kebab case")

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("title must be a non-empty string")

    domain = data.get("domain")
    if domain not in DOMAINS:
        errors.append(f"unknown domain: {domain}")

    record_type = data.get("record_type")
    if record_type not in RECORD_TYPES:
        errors.append(f"unknown record_type: {record_type}")

    confidence = data.get("confidence")
    if confidence not in CONFIDENCE_LEVELS:
        errors.append(f"unknown confidence: {confidence}")

    verification = data.get("verification")
    if not isinstance(verification, str) or not verification.strip():
        errors.append("verification must be a non-empty string")

    sensitivity = data.get("sensitivity")
    if sensitivity not in SENSITIVITY_LEVELS:
        errors.append(f"unknown sensitivity: {sensitivity}")
    if sensitivity == "secret":
        errors.append("secret records are not allowed in the vault")

    for field in DATE_FIELDS:
        try:
            as_date(data.get(field))
        except (TypeError, ValueError):
            errors.append(f"{field} must be an ISO date or null")

    for field in WRITER_FIELDS:
        value = data.get(field)
        if value is not None and (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > 120
        ):
            errors.append(f"{field} must be a non-empty string up to 120 characters")

    for field in TIMESTAMP_FIELDS:
        try:
            as_datetime(data.get(field))
        except (TypeError, ValueError):
            errors.append(f"{field} must be an ISO 8601 timestamp with a timezone or null")

    for writer_field, timestamp_field in WRITER_PAIRS:
        if (data.get(writer_field) is None) != (data.get(timestamp_field) is None):
            errors.append(f"{writer_field} and {timestamp_field} must be provided together")

    status = data.get("status", "active")
    if status not in RECORD_STATUSES:
        errors.append(f"unknown status: {status}")

    for field in ("supersedes", "superseded_by"):
        target = data.get(field)
        if target is not None:
            if not isinstance(target, str) or not ID_PATTERN.fullmatch(target):
                errors.append(f"{field} must be a lowercase kebab record id")
            elif target == record_id:
                errors.append(f"{field} cannot reference the record itself")
    if status == "active" and data.get("superseded_by") is not None:
        errors.append("active record cannot have superseded_by")

    for field in LIST_FIELDS:
        value = data.get(field)
        if not isinstance(value, list):
            errors.append(f"{field} must be a list")
        elif not all(isinstance(item, str) for item in value):
            errors.append(f"{field} must contain only strings")

    version = data.get("version")
    if not isinstance(version, int) or version < 1:
        errors.append("version must be a positive integer")

    relative = path.relative_to(vault).as_posix()
    if isinstance(domain, str) and domain in DOMAINS:
        if not relative.startswith(domain + "/"):
            errors.append(f"path must be under {domain}/")

    restricted_path = relative.startswith("07-Memory/restricted/")
    if sensitivity == "restricted" and not restricted_path:
        errors.append("restricted records must live under 07-Memory/restricted/")
    if restricted_path and sensitivity != "restricted":
        errors.append("records under 07-Memory/restricted/ must have restricted sensitivity")

    return errors


def iter_records(vault: Path) -> list[Path]:
    records: list[Path] = []
    for path in sorted(vault.rglob("*.md")):
        relative = path.relative_to(vault)
        if relative.name == "README.md":
            continue
        if relative.parts and relative.parts[0] in {"Templates", "Inbox"}:
            continue
        if any(part.startswith(".") for part in relative.parts):
            continue
        records.append(path)
    return records


def validate_vault(vault: Path) -> tuple[list[str], int]:
    errors: list[str] = []
    records: dict[str, Path] = {}

    restricted = vault / "07-Memory" / "restricted"
    if restricted.exists():
        mode = stat.S_IMODE(restricted.stat().st_mode)
        if mode & 0o077:
            errors.append("07-Memory/restricted must not be group or world accessible")

    for path in iter_records(vault):
        try:
            data = parse_frontmatter(path)
        except (OSError, UnicodeError, ValueError, yaml.YAMLError) as exc:
            errors.append(f"{path.relative_to(vault)}: {exc}")
            continue
        if data is None:
            errors.append(f"{path.relative_to(vault)}: missing YAML frontmatter")
            continue

        for message in validate_record(path, data, vault):
            errors.append(f"{path.relative_to(vault)}: {message}")

        record_id = data.get("id")
        if isinstance(record_id, str):
            if record_id in records:
                errors.append(
                    f"{path.relative_to(vault)}: duplicate id {record_id} "
                    f"also used by {records[record_id].relative_to(vault)}"
                )
            else:
                records[record_id] = path

    for path in iter_records(vault):
        try:
            data = parse_frontmatter(path)
        except (OSError, UnicodeError, ValueError, yaml.YAMLError):
            continue
        if not isinstance(data, dict):
            continue
        related = data.get("related")
        if isinstance(related, list):
            for related_id in related:
                if isinstance(related_id, str) and related_id not in records:
                    errors.append(
                        f"{path.relative_to(vault)}: related id not found: {related_id}"
                    )

        for field in ("supersedes", "superseded_by"):
            target = data.get(field)
            if not isinstance(target, str):
                continue
            if target not in records:
                errors.append(
                    f"{path.relative_to(vault)}: {field} id not found: {target}"
                )
                continue
            try:
                target_data = parse_frontmatter(records[target]) or {}
            except (OSError, UnicodeError, ValueError, yaml.YAMLError):
                target_data = {}
            record_id = str(data.get("id") or "")
            if field == "supersedes":
                if (
                    target_data.get("status") != "deprecated"
                    or target_data.get("superseded_by") != record_id
                ):
                    errors.append(
                        f"{path.relative_to(vault)}: supersedes target {target} "
                        "must be deprecated and point back with superseded_by"
                    )
            elif target_data.get("supersedes") != record_id:
                errors.append(
                    f"{path.relative_to(vault)}: superseded_by target {target} "
                    "must point back with supersedes"
                )

    return errors, len(records)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate PIR vault records")
    parser.add_argument("--vault", default="vault", help="Path to the vault directory")
    args = parser.parse_args()

    vault = Path(args.vault).resolve()
    if not vault.is_dir():
        print(f"vault not found: {vault}", file=sys.stderr)
        return 2

    errors, count = validate_vault(vault)
    if errors:
        for error in errors:
            print(f"ERROR {error}", file=sys.stderr)
        print(f"\n{count} records checked, {len(errors)} errors", file=sys.stderr)
        return 1

    print(f"{count} records checked, no errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
