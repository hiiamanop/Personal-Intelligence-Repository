"""FastAPI application factory and routes."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query

from . import __version__
from .config import Settings, get_settings
from .db import Database
from .indexer import Indexer
from .models import (
    HealthResponse,
    RecordResponse,
    ReindexResponse,
    RetrievalRequest,
    RetrievalResponse,
)
from .retrieval import Retriever
from .watcher import start_watcher


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        current: Settings = app.state.settings
        current.ensure_directories()
        db = Database(current.db_path)
        db.initialize()
        indexer = Indexer(current.vault_path, db)
        indexer.sync()

        observer = None
        if current.watcher_enabled:
            observer = start_watcher(indexer, current.vault_path)

        app.state.db = db
        app.state.indexer = indexer
        app.state.retriever = Retriever(db)
        app.state.observer = observer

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
    app.state.settings = settings or get_settings()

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
            last_indexed_at=last_indexed,
            version=__version__,
        )

    @app.post("/retrieve", response_model=RetrievalResponse)
    def retrieve(request: RetrievalRequest) -> RetrievalResponse:
        retriever: Retriever = app.state.retriever
        hits = retriever.search(
            query=request.query,
            domains=request.domains,
            limit=request.limit,
            include_restricted=request.include_restricted,
        )
        return RetrievalResponse(
            query=request.query,
            count=len(hits),
            records=hits,
            generated_at=datetime.now(timezone.utc),
        )

    @app.get("/records/{record_id}", response_model=RecordResponse)
    def get_record(
        record_id: str,
        include_restricted: bool = Query(default=False),
    ) -> RecordResponse:
        retriever: Retriever = app.state.retriever
        hit = retriever.get_record(record_id, include_restricted=include_restricted)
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
