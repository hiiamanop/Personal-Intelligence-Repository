"""FastAPI application factory and routes."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query, Request

from . import __version__
from .auth import BearerAuthMiddleware, load_or_create_token
from .config import Settings, get_settings
from .db import Database
from .indexer import Indexer
from .mcp_local import LocalBackend, McpRuntime
from .mcp_tools import build_mcp_server
from .models import (
    HealthResponse,
    RecordResponse,
    RecordsResponse,
    ReindexResponse,
    RetrievalRequest,
    RetrievalResponse,
)
from .retrieval import Retriever
from .watcher import start_watcher


def _audit_request(request: Request, db: Database, details: dict) -> None:
    tool = request.headers.get("x-pir-tool")
    if not tool:
        return
    db.log_event(
        "mcp_tool",
        None,
        "agent",
        json.dumps({"tool": tool, **details}, ensure_ascii=False),
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    current_settings = settings or get_settings()
    api_token = load_or_create_token(current_settings)
    runtime = McpRuntime()
    mcp = build_mcp_server(LocalBackend(runtime), name="Personal Intelligence Repository")
    mcp_app = mcp.streamable_http_app(streamable_http_path="/")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        active: Settings = app.state.settings
        active.ensure_directories()
        db = Database(active.db_path)
        db.initialize()
        indexer = Indexer(active.vault_path, db)
        indexer.sync()
        retriever = Retriever(db)
        runtime.db = db
        runtime.retriever = retriever

        observer = None
        if active.watcher_enabled:
            observer = start_watcher(indexer, active.vault_path)

        app.state.db = db
        app.state.indexer = indexer
        app.state.retriever = retriever
        app.state.observer = observer

        async with mcp.session_manager.run():
            try:
                yield
            finally:
                if observer is not None:
                    observer.stop()
                    observer.join(timeout=5)

    app = FastAPI(
        title="Personal Intelligence Repository",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = current_settings
    app.state.api_token = api_token
    app.state.mcp = mcp

    app.add_middleware(BearerAuthMiddleware, token=api_token)
    app.mount("/mcp", mcp_app)

    @app.get("/")
    def root() -> dict[str, str]:
        return {"name": "Personal Intelligence Repository", "version": __version__}

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        db: Database = app.state.db
        observer = app.state.observer
        record_count = db.record_count()
        last_indexed = db.get_meta("last_indexed_at")
        watcher_running = bool(observer is not None and observer.is_alive())
        status = "ok" if app.state.settings.vault_path.is_dir() else "degraded"
        return HealthResponse(
            status=status,
            vault_path=str(app.state.settings.vault_path),
            db_path=str(app.state.settings.db_path),
            record_count=record_count,
            watcher_running=watcher_running,
            mcp_ready=app.state.mcp is not None,
            last_indexed_at=last_indexed,
            version=__version__,
        )

    @app.post("/retrieve", response_model=RetrievalResponse)
    def retrieve(payload: RetrievalRequest, request: Request) -> RetrievalResponse:
        retriever: Retriever = app.state.retriever
        hits = retriever.search(
            query=payload.query,
            domains=payload.domains,
            limit=payload.limit,
            include_restricted=payload.include_restricted,
        )
        _audit_request(
            request,
            app.state.db,
            {
                "query": payload.query,
                "domains": payload.domains,
                "limit": payload.limit,
                "include_restricted": payload.include_restricted,
                "count": len(hits),
            },
        )
        return RetrievalResponse(
            query=payload.query,
            count=len(hits),
            records=hits,
            generated_at=datetime.now(timezone.utc),
        )

    @app.get("/records", response_model=RecordsResponse)
    def list_records(
        request: Request,
        domain: str | None = Query(default=None),
        limit: int = Query(default=20, ge=1, le=100),
        include_restricted: bool = Query(default=False),
    ) -> RecordsResponse:
        retriever: Retriever = app.state.retriever
        hits = retriever.recent(
            domains=[domain] if domain else [],
            limit=limit,
            include_restricted=include_restricted,
        )
        _audit_request(
            request,
            app.state.db,
            {"domain": domain, "limit": limit, "count": len(hits)},
        )
        return RecordsResponse(count=len(hits), records=hits)

    @app.get("/records/{record_id}", response_model=RecordResponse)
    def get_record(
        record_id: str,
        request: Request,
        include_restricted: bool = Query(default=False),
    ) -> RecordResponse:
        retriever: Retriever = app.state.retriever
        hit = retriever.get_record(record_id, include_restricted=include_restricted)
        _audit_request(
            request,
            app.state.db,
            {
                "record_id": record_id,
                "include_restricted": include_restricted,
                "found": hit is not None,
            },
        )
        if hit is None:
            raise HTTPException(status_code=404, detail="record not found")
        return RecordResponse(record=hit)

    @app.post("/reindex", response_model=ReindexResponse)
    def reindex() -> ReindexResponse:
        indexer: Indexer = app.state.indexer
        stats = indexer.rebuild()
        last_indexed = app.state.db.get_meta("last_indexed_at")
        return ReindexResponse(**stats.__dict__, last_indexed_at=last_indexed)

    return app
