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

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    sys.exit(main())
