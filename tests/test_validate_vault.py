from __future__ import annotations

from pathlib import Path

from scripts.validate_vault import validate_vault


def write_record(path: Path, frontmatter: str, body: str = "# Record\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{frontmatter}\n---\n\n{body}", encoding="utf-8")


def base_frontmatter(record_id: str = "example-record", domain: str = "03-Knowledge") -> str:
    return "\n".join(
        [
            f"id: {record_id}",
            "title: Example Record",
            f"domain: {domain}",
            "record_type: knowledge",
            "confidence: confirmed",
            "verification: verified-by-owner",
            "created: 2026-12-08",
            "updated: 2026-12-08",
            "last_verified: 2026-12-08",
            "review_after: null",
            "sensitivity: private",
            "sources: []",
            "related: []",
            "tags: []",
            "version: 1",
        ]
    )


def test_valid_record_passes(tmp_path: Path) -> None:
    write_record(tmp_path / "03-Knowledge" / "example.md", base_frontmatter())
    errors, count = validate_vault(tmp_path)
    assert errors == []
    assert count == 1


def test_attribution_fields_validate(tmp_path: Path) -> None:
    frontmatter = "\n".join(
        [
            base_frontmatter(),
            "created_by: agent:opencode/1.2.3",
            "created_at: 2026-12-24T09:00:00Z",
            "updated_by: owner",
            "updated_at: 2026-12-24T09:05:00Z",
        ]
    )
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert errors == []


def test_timestamp_without_timezone_fails(tmp_path: Path) -> None:
    frontmatter = "\n".join(
        [
            base_frontmatter(),
            "created_by: agent:opencode/1.2.3",
            "created_at: 2026-12-24T09:00:00",
        ]
    )
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert any("created_at must be an ISO 8601 timestamp" in error for error in errors)


def test_writer_and_timestamp_must_be_paired(tmp_path: Path) -> None:
    frontmatter = "\n".join(
        [
            base_frontmatter(),
            "created_by: agent:opencode/1.2.3",
        ]
    )
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert any(
        "created_by and created_at must be provided together" in error
        for error in errors
    )


def test_empty_writer_fails(tmp_path: Path) -> None:
    frontmatter = "\n".join(
        [
            base_frontmatter(),
            'updated_by: ""',
            "updated_at: 2026-12-24T09:05:00Z",
        ]
    )
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert any("updated_by must be a non-empty string" in error for error in errors)


def test_supersede_pair_validates(tmp_path: Path) -> None:
    old = "\n".join(
        [
            base_frontmatter("knowledge-old"),
            "status: deprecated",
            "superseded_by: knowledge-new",
        ]
    )
    new = "\n".join(
        [
            base_frontmatter("knowledge-new"),
            "supersedes: knowledge-old",
        ]
    )
    write_record(tmp_path / "03-Knowledge" / "old.md", old)
    write_record(tmp_path / "03-Knowledge" / "new.md", new)
    errors, count = validate_vault(tmp_path)
    assert errors == []
    assert count == 2


def test_dangling_supersedes_reference_fails(tmp_path: Path) -> None:
    new = "\n".join(
        [
            base_frontmatter("knowledge-new"),
            "supersedes: knowledge-missing",
        ]
    )
    write_record(tmp_path / "03-Knowledge" / "new.md", new)
    errors, _ = validate_vault(tmp_path)
    assert any("supersedes id not found: knowledge-missing" in error for error in errors)


def test_invalid_record_status_fails(tmp_path: Path) -> None:
    frontmatter = "\n".join([base_frontmatter(), "status: archived"])
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert any("unknown status: archived" in error for error in errors)


def test_missing_field_fails(tmp_path: Path) -> None:
    frontmatter = base_frontmatter().replace("confidence: confirmed\n", "")
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert any("missing fields" in error for error in errors)


def test_duplicate_id_fails(tmp_path: Path) -> None:
    write_record(tmp_path / "03-Knowledge" / "one.md", base_frontmatter())
    write_record(tmp_path / "03-Knowledge" / "two.md", base_frontmatter())
    errors, _ = validate_vault(tmp_path)
    assert any("duplicate id" in error for error in errors)


def test_secret_is_rejected(tmp_path: Path) -> None:
    frontmatter = base_frontmatter().replace("sensitivity: private", "sensitivity: secret")
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert any("secret records" in error for error in errors)


def test_restricted_record_must_live_in_restricted_folder(tmp_path: Path) -> None:
    frontmatter = base_frontmatter().replace("sensitivity: private", "sensitivity: restricted")
    write_record(tmp_path / "03-Knowledge" / "example.md", frontmatter)
    errors, _ = validate_vault(tmp_path)
    assert any("restricted records must live" in error for error in errors)
