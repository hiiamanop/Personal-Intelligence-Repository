"""Command-line interface for PIR."""

from __future__ import annotations

import argparse
import json
import logging
import stat
import sys
from dataclasses import asdict
from pathlib import Path

import uvicorn

from . import __version__
from .config import Settings, get_settings
from .db import Database
from .indexer import Indexer
from .capture import (
    CaptureError,
    capture_inbox,
    capture_note,
    capture_status,
)
from .evidence import EvidenceError, EvidenceService
from .memory import MemoryError, MemoryService
from .projects import (
    ProjectError,
    append_work_log,
    audit_projects,
    create_project,
    list_projects,
    project_summaries,
    refresh_project_dashboard,
)
from .retrieval import Retriever


def configure_logging(settings: Settings) -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def command_index(settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    stats = Indexer(settings.vault_path, db).rebuild()
    print(json.dumps(asdict(stats), indent=2))
    return 0 if not stats.errors else 1


def command_doctor(settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()

    checks: list[tuple[str, bool, str]] = []
    checks.append(("vault exists", settings.vault_path.is_dir(), str(settings.vault_path)))
    checks.append(("database parent exists", settings.db_path.parent.is_dir(), str(settings.db_path.parent)))
    checks.append(("FTS5 available", db.fts5_available(), "sqlite compile option"))
    record_count = db.record_count()
    checks.append(("records indexed", record_count > 0, f"{record_count} records"))
    last_indexed = db.get_meta("last_indexed_at")
    checks.append(("index timestamp", last_indexed is not None, last_indexed or "never"))

    restricted = settings.vault_path / "07-Memory" / "restricted"
    if restricted.exists():
        mode = stat.S_IMODE(restricted.stat().st_mode)
        checks.append(
            ("restricted directory permissions", not mode & 0o077, oct(mode))
        )
    else:
        checks.append(("restricted directory", False, "missing"))

    for name, ok, detail in checks:
        print(f"{'OK' if ok else 'ERROR'} {name} {detail}")

    return 0 if all(ok for _, ok, _ in checks) else 1


def command_retrieve(args: argparse.Namespace, settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    retriever = Retriever(db)
    hits = retriever.search(
        query=" ".join(args.query),
        domains=args.domain,
        limit=args.limit,
        include_restricted=args.include_restricted,
    )
    print(json.dumps([hit.model_dump(mode="json") for hit in hits], indent=2))
    return 0


def command_memory_review(settings: Settings, limit: int) -> int:
    if not sys.stdin.isatty():
        print("memory review requires an interactive terminal", file=sys.stderr)
        return 1

    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    indexer = Indexer(settings.vault_path, db)
    memory = MemoryService(settings.vault_path, db, indexer)
    retriever = Retriever(db)
    candidates = memory.list_candidates("pending", limit=limit)

    if not candidates:
        print("No pending memory candidates.")
        return 0

    for candidate in candidates:
        conflict_hit = None
        if candidate.conflict_with:
            hit = retriever.get_record(
                candidate.conflict_with,
                include_restricted=True,
            )
            if hit is not None and hit.status == "active":
                conflict_hit = hit

        print()
        if conflict_hit is not None:
            print(f"Current approved record in conflict | {conflict_hit.id}")
            print(f"title {conflict_hit.title}")
            print(
                f"domain {conflict_hit.domain} | type {conflict_hit.record_type} | "
                f"confidence {conflict_hit.confidence} | updated {conflict_hit.updated}"
            )
            print(conflict_hit.content[:800])
            print()
            print("-" * 72)
            print()
        print(f"Candidate | {candidate.id}")
        print(candidate.title)
        print(
            f"domain {candidate.domain} | type {candidate.record_type} | "
            f"confidence {candidate.confidence} | sensitivity {candidate.sensitivity}"
        )
        if candidate.conflict_with:
            if conflict_hit is not None:
                print(f"conflict with {candidate.conflict_with}")
            else:
                print(f"conflict reference {candidate.conflict_with} is no longer active")
        if candidate.source:
            print(f"source {candidate.source}")
        print(candidate.content[:800])
        try:
            choice = input("Action [a]pprove [r]eject [s]kip [q]uit: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == "q":
            break
        if choice == "s" or not choice:
            continue
        if choice == "r":
            note = input("Rejection note (optional): ").strip()
            try:
                rejected = memory.reject(candidate.id, reviewer_note=note)
                print(f"rejected {rejected.id}")
            except MemoryError as exc:
                print(f"ERROR {exc}", file=sys.stderr)
            continue
        if choice == "a":
            confidence = input("Confidence [confirmed/observed] (confirmed): ").strip() or "confirmed"
            record_id = input("Record id (blank for auto): ").strip() or None
            note = input("Review note (optional): ").strip()
            supersede = False
            if conflict_hit is not None:
                answer = input(
                    f"Retire {conflict_hit.id} and supersede it with the new record? [y/N]: "
                ).strip().lower()
                supersede = answer in {"y", "yes"}
            try:
                result = memory.approve(
                    candidate.id,
                    confidence=confidence,
                    record_id=record_id,
                    reviewer_note=note,
                    supersede=supersede,
                )
                print(f"approved {result.record_id} -> {result.path}")
                if result.superseded:
                    print(f"superseded {result.superseded}")
            except MemoryError as exc:
                print(f"ERROR {exc}", file=sys.stderr)
            continue
        print("Unknown action. Skipping.")

    return 0


def command_memory(args: argparse.Namespace, settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    indexer = Indexer(settings.vault_path, db)
    memory = MemoryService(settings.vault_path, db, indexer)

    try:
        if args.memory_command == "list":
            candidates = memory.list_candidates(
                status=args.status, limit=args.limit
            )
            print(json.dumps([item.model_dump(mode="json") for item in candidates], indent=2))
            return 0
        if args.memory_command == "show":
            candidate = memory.get_candidate(args.candidate_id)
            print(json.dumps(candidate.model_dump(mode="json"), indent=2))
            return 0
        if args.memory_command == "approve":
            result = memory.approve(
                args.candidate_id,
                confidence=args.confidence,
                record_id=args.record_id,
                reviewer_note=args.note,
                supersede=args.supersede,
            )
            print(json.dumps(asdict(result), indent=2))
            return 0
        if args.memory_command == "reject":
            candidate = memory.reject(args.candidate_id, reviewer_note=args.note)
            print(json.dumps(candidate.model_dump(mode="json"), indent=2))
            return 0
        if args.memory_command == "retire":
            hit = memory.retire(args.record_id, note=args.note)
            print(json.dumps(hit.model_dump(mode="json"), indent=2))
            return 0
        if args.memory_command == "history":
            events = memory.history(limit=args.limit)
            print(json.dumps([event.model_dump(mode="json") for event in events], indent=2))
            return 0
        if args.memory_command == "review":
            return command_memory_review(settings, args.limit)
    except MemoryError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1

    print("unknown memory command", file=sys.stderr)
    return 2


def command_log(args: argparse.Namespace, settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    indexer = Indexer(settings.vault_path, db)

    if args.log_command != "add":
        print("unknown log command", file=sys.stderr)
        return 2

    try:
        result = append_work_log(
            settings.vault_path,
            db,
            indexer,
            project=args.project,
            title=args.title,
            goal=args.goal,
            actions=args.actions,
            decisions=args.decisions,
            evidence=args.evidence,
            next_step=args.next_step,
            status=args.status,
            entry_date=args.entry_date,
            actor="owner",
        )
    except ProjectError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1

    print(json.dumps(asdict(result), indent=2))
    return 0


def command_capture(args: argparse.Namespace, settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    indexer = Indexer(settings.vault_path, db)

    if args.capture_command == "note":
        try:
            result = capture_note(
                settings.vault_path,
                db,
                indexer,
                path=args.path,
                domain=args.domain,
                record_type=args.record_type,
                sensitivity=args.sensitivity,
                confidence=args.confidence,
                title=args.title,
                record_id=args.record_id,
                tags=args.tags,
                related=args.related,
                dry_run=args.dry_run,
                actor="owner",
            )
        except CaptureError as exc:
            print(f"ERROR {exc}", file=sys.stderr)
            return 1
        print(json.dumps(asdict(result), indent=2))
        return 0

    if args.capture_command == "all":
        result = capture_inbox(
            settings.vault_path,
            db,
            indexer,
            domain=args.domain,
            record_type=args.record_type,
            sensitivity=args.sensitivity,
            confidence=args.confidence,
            tags=args.tags,
            related=args.related,
            min_age_seconds=args.min_age_seconds,
            dry_run=args.dry_run,
            actor="owner",
        )
        print(json.dumps(asdict(result), indent=2))
        return 1 if result.failed else 0

    if args.capture_command == "status":
        indexer.sync()
        result = capture_status(
            settings.vault_path,
            db,
            indexer,
            refresh=True,
            force=True,
        )
        print(json.dumps(result, indent=2))
        return 0

    print("unknown capture command", file=sys.stderr)
    return 2


def command_project(args: argparse.Namespace, settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    indexer = Indexer(settings.vault_path, db)

    if args.project_command == "new":
        try:
            result = create_project(
                settings.vault_path,
                db,
                indexer,
                name=args.name,
                description=args.description,
                project_id=args.project_id,
                subfolder=args.subfolder,
                repo=args.repo,
            )
        except ProjectError as exc:
            print(f"ERROR {exc}", file=sys.stderr)
            return 1
        print(json.dumps(asdict(result), indent=2))
        return 0

    if args.project_command == "list":
        print(json.dumps(list_projects(db, limit=args.limit), indent=2))
        return 0

    if args.project_command == "audit":
        result = audit_projects(
            settings.vault_path,
            db,
            indexer,
            root=Path(args.root).expanduser(),
            fix=args.fix,
            subfolder=args.subfolder,
        )
        print(json.dumps(asdict(result), indent=2))
        return 0

    if args.project_command == "dashboard":
        result = refresh_project_dashboard(settings.vault_path, db, indexer)
        print(json.dumps(asdict(result), indent=2))
        return 0

    if args.project_command == "attention":
        result = project_summaries(settings.vault_path, directory=args.directory)
        print(json.dumps(result, indent=2))
        return 0

    print("unknown project command", file=sys.stderr)
    return 2


def command_evidence(args: argparse.Namespace, settings: Settings) -> int:
    settings.ensure_directories()
    db = Database(settings.db_path)
    db.initialize()
    indexer = Indexer(settings.vault_path, db)
    retriever = Retriever(db)
    service = EvidenceService(settings.vault_path, db, indexer, retriever)
    try:
        if args.evidence_command == "pending":
            hits = service.list_pending_verification(limit=args.limit)
            print(
                json.dumps(
                    [hit.model_dump(mode="json") for hit in hits],
                    indent=2,
                )
            )
            return 0
        if args.evidence_command == "verify":
            hit = service.verify_reference(args.record_id, note=args.note)
            print(json.dumps(hit.model_dump(mode="json"), indent=2))
            return 0
    except EvidenceError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1
    print("unknown evidence command", file=sys.stderr)
    return 2


def command_serve(settings: Settings) -> int:
    uvicorn.run(
        "server.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pir", description="Personal Intelligence Repository")
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("serve", help="Run the FastAPI service")
    subparsers.add_parser("index", help="Rebuild the vault index")
    subparsers.add_parser("doctor", help="Check configuration and index health")

    retrieve = subparsers.add_parser("retrieve", help="Search indexed records")
    retrieve.add_argument("query", nargs="+")
    retrieve.add_argument("--domain", action="append", default=[])
    retrieve.add_argument("--limit", type=int, default=10)
    retrieve.add_argument("--include-restricted", action="store_true")

    memory = subparsers.add_parser("memory", help="Review memory candidates")
    memory_sub = memory.add_subparsers(dest="memory_command", required=True)

    memory_list = memory_sub.add_parser("list")
    memory_list.add_argument("--status", default="pending")
    memory_list.add_argument("--limit", type=int, default=50)

    memory_show = memory_sub.add_parser("show")
    memory_show.add_argument("candidate_id")

    memory_approve = memory_sub.add_parser("approve")
    memory_approve.add_argument("candidate_id")
    memory_approve.add_argument("--confidence", default="confirmed")
    memory_approve.add_argument("--id", dest="record_id", default=None)
    memory_approve.add_argument("--note", default="")
    memory_approve.add_argument(
        "--supersede",
        action="store_true",
        help="Approve and retire the conflicting active record",
    )

    memory_reject = memory_sub.add_parser("reject")
    memory_reject.add_argument("candidate_id")
    memory_reject.add_argument("--note", default="")

    memory_retire = memory_sub.add_parser("retire")
    memory_retire.add_argument("record_id")
    memory_retire.add_argument("--note", default="")

    memory_history = memory_sub.add_parser("history")
    memory_history.add_argument("--limit", type=int, default=50)

    memory_review = memory_sub.add_parser("review")
    memory_review.add_argument("--limit", type=int, default=20)

    evidence = subparsers.add_parser(
        "evidence", help="Review external evidence waiting for verification"
    )
    evidence_sub = evidence.add_subparsers(dest="evidence_command", required=True)

    evidence_pending = evidence_sub.add_parser("pending")
    evidence_pending.add_argument("--limit", type=int, default=50)

    evidence_verify = evidence_sub.add_parser("verify")
    evidence_verify.add_argument("record_id")
    evidence_verify.add_argument("--note", default="")

    project = subparsers.add_parser("project", help="Manage project records")
    project_sub = project.add_subparsers(dest="project_command", required=True)

    project_new = project_sub.add_parser("new")
    project_new.add_argument("name")
    project_new.add_argument("--description", default="")
    project_new.add_argument("--id", dest="project_id", default=None)
    project_new.add_argument("--subfolder", action="store_true")
    project_new.add_argument("--repo", default=None)

    project_list = project_sub.add_parser("list")
    project_list.add_argument("--limit", type=int, default=100)

    project_audit = project_sub.add_parser("audit")
    project_audit.add_argument("--root", default="~/Projects")
    project_audit.add_argument("--fix", action="store_true")
    project_audit.add_argument("--subfolder", action="store_true")

    project_sub.add_parser("dashboard")

    project_attention = project_sub.add_parser("attention")
    project_attention.add_argument("--directory", default=None)

    capture = subparsers.add_parser("capture", help="Capture Obsidian inbox notes")
    capture_sub = capture.add_subparsers(dest="capture_command", required=True)

    capture_note_command = capture_sub.add_parser("note")
    capture_note_command.add_argument("path")
    capture_note_command.add_argument("--domain", default=None)
    capture_note_command.add_argument("--type", dest="record_type", default=None)
    capture_note_command.add_argument("--sensitivity", default=None)
    capture_note_command.add_argument("--confidence", default=None)
    capture_note_command.add_argument("--title", default=None)
    capture_note_command.add_argument("--id", dest="record_id", default=None)
    capture_note_command.add_argument("--tag", dest="tags", action="append", default=[])
    capture_note_command.add_argument("--related", action="append", default=[])
    capture_note_command.add_argument("--dry-run", action="store_true")

    capture_all = capture_sub.add_parser("all")
    capture_all.add_argument("--domain", default=None)
    capture_all.add_argument("--type", dest="record_type", default=None)
    capture_all.add_argument("--sensitivity", default=None)
    capture_all.add_argument("--confidence", default=None)
    capture_all.add_argument("--tag", dest="tags", action="append", default=[])
    capture_all.add_argument("--related", action="append", default=[])
    capture_all.add_argument("--min-age-seconds", type=int, default=0)
    capture_all.add_argument("--dry-run", action="store_true")

    capture_sub.add_parser("status")

    log = subparsers.add_parser("log", help="Append a work log entry to a project")
    log_sub = log.add_subparsers(dest="log_command", required=True)

    log_add = log_sub.add_parser("add")
    log_add.add_argument("project")
    log_add.add_argument("--title", required=True)
    log_add.add_argument("--goal", required=True)
    log_add.add_argument("--action", dest="actions", action="append", required=True)
    log_add.add_argument("--decision", dest="decisions", action="append", default=[])
    log_add.add_argument("--evidence", dest="evidence", action="append", default=[])
    log_add.add_argument("--next", dest="next_step", default=None)
    log_add.add_argument("--status", default=None)
    log_add.add_argument("--date", dest="entry_date", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = get_settings()
    configure_logging(settings)

    if args.command == "serve":
        return command_serve(settings)
    if args.command == "index":
        return command_index(settings)
    if args.command == "doctor":
        return command_doctor(settings)
    if args.command == "retrieve":
        return command_retrieve(args, settings)
    if args.command == "memory":
        return command_memory(args, settings)
    if args.command == "evidence":
        return command_evidence(args, settings)
    if args.command == "project":
        return command_project(args, settings)
    if args.command == "log":
        return command_log(args, settings)
    if args.command == "capture":
        return command_capture(args, settings)

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    sys.exit(main())
