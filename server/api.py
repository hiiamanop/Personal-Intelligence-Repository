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
from .evidence import (
    BingRssProvider,
    EvidenceError,
    EvidenceFetchError,
    EvidenceSearchError,
    EvidenceService,
    EvidenceValidationError,
    NullProvider,
)
from .indexer import Indexer
from .mcp_local import LocalBackend, McpRuntime
from .mcp_tools import build_mcp_server
from .memory import (
    MemoryError,
    MemoryNotFoundError,
    MemoryValidationError,
    MemoryService,
)
from .models import (
    EvidenceFetchRequest,
    EvidenceFetchResponse,
    EvidenceReferenceRequest,
    EvidenceReferenceResponse,
    EvidenceSearchRequest,
    EvidenceSearchResponse,
    FeedbackRequest,
    HealthResponse,
    MemoryCandidate,
    MemoryCandidatesResponse,
    MemoryHistoryResponse,
    MemoryProposal,
    ProjectAttentionResponse,
    ProjectCreateRequest,
    ProjectCreateResponse,
    RecordResponse,
    RecordsResponse,
    ReindexResponse,
    RetrievalRequest,
    RetrievalResponse,
    WorkLogRequest,
    WorkLogResponse,
)
from .projects import (
    ProjectError,
    append_work_log,
    create_project,
    project_summaries,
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
    token_info = load_or_create_token(current_settings)
    runtime = McpRuntime()
    mcp = build_mcp_server(
        LocalBackend(runtime),
        scopes=set(token_info.scopes),
        name="Personal Intelligence Repository",
    )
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
        memory = MemoryService(active.vault_path, db, indexer)
        provider = BingRssProvider() if active.search_provider == "bing" else NullProvider()
        evidence = EvidenceService(
            active.vault_path,
            db,
            indexer,
            retriever,
            provider=provider,
        )
        runtime.db = db
        runtime.retriever = retriever
        runtime.memory = memory
        runtime.evidence = evidence
        runtime.vault_path = active.vault_path
        runtime.indexer = indexer

        observer = None
        if active.watcher_enabled:
            observer = start_watcher(indexer, active.vault_path)

        app.state.db = db
        app.state.indexer = indexer
        app.state.retriever = retriever
        app.state.memory = memory
        app.state.evidence = evidence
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
    app.state.token_info = token_info
    app.state.mcp = mcp

    app.add_middleware(BearerAuthMiddleware, token=token_info.token)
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
            fallback=payload.fallback,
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

    @app.post("/memory/candidates", response_model=MemoryCandidate)
    def propose_memory(payload: MemoryProposal, request: Request) -> MemoryCandidate:
        memory: MemoryService = app.state.memory
        try:
            candidate = memory.propose(payload)
        except MemoryValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except MemoryError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {
                "candidate_id": candidate.id,
                "status": candidate.status,
                "duplicate": candidate.duplicate,
            },
        )
        return candidate

    @app.get("/memory/candidates", response_model=MemoryCandidatesResponse)
    def list_memory_candidates(
        request: Request,
        status: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=200),
    ) -> MemoryCandidatesResponse:
        memory: MemoryService = app.state.memory
        candidates = memory.list_candidates(status=status, limit=limit)
        _audit_request(
            request,
            app.state.db,
            {"status": status, "limit": limit, "count": len(candidates)},
        )
        return MemoryCandidatesResponse(count=len(candidates), candidates=candidates)

    @app.get("/memory/candidates/{candidate_id}", response_model=MemoryCandidate)
    def get_memory_candidate(
        candidate_id: str,
        request: Request,
    ) -> MemoryCandidate:
        memory: MemoryService = app.state.memory
        try:
            candidate = memory.get_candidate(candidate_id)
        except MemoryNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {"candidate_id": candidate_id, "status": candidate.status},
        )
        return candidate

    @app.post("/memory/feedback", response_model=MemoryCandidate)
    def submit_feedback(
        payload: FeedbackRequest,
        request: Request,
    ) -> MemoryCandidate:
        memory: MemoryService = app.state.memory
        try:
            candidate = memory.submit_feedback(payload)
        except MemoryValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except MemoryError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {"candidate_id": candidate.id, "status": candidate.status},
        )
        return candidate

    @app.get("/memory/history", response_model=MemoryHistoryResponse)
    def memory_history(
        request: Request,
        limit: int = Query(default=50, ge=1, le=200),
    ) -> MemoryHistoryResponse:
        memory: MemoryService = app.state.memory
        events = memory.history(limit=limit)
        _audit_request(
            request,
            app.state.db,
            {"limit": limit, "count": len(events)},
        )
        return MemoryHistoryResponse(count=len(events), events=events)

    @app.post("/evidence/search", response_model=EvidenceSearchResponse)
    def search_evidence(
        payload: EvidenceSearchRequest,
        request: Request,
    ) -> EvidenceSearchResponse:
        evidence: EvidenceService = app.state.evidence
        try:
            response = evidence.search(payload)
        except EvidenceValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EvidenceSearchError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except EvidenceError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {
                "query": payload.query,
                "max_results": payload.max_results,
                "include_local": payload.include_local,
                "count": response.count,
                "errors": response.errors,
            },
        )
        return response

    @app.post("/evidence/fetch", response_model=EvidenceFetchResponse)
    def fetch_evidence(
        payload: EvidenceFetchRequest,
        request: Request,
    ) -> EvidenceFetchResponse:
        evidence: EvidenceService = app.state.evidence
        try:
            response = evidence.fetch(payload.url)
        except EvidenceValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EvidenceFetchError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except EvidenceError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {
                "url": payload.url,
                "source_type": response.source_type,
                "truncated": response.truncated,
            },
        )
        return response

    @app.post("/evidence/references", response_model=EvidenceReferenceResponse)
    def save_evidence(
        payload: EvidenceReferenceRequest,
        request: Request,
    ) -> EvidenceReferenceResponse:
        evidence: EvidenceService = app.state.evidence
        try:
            response = evidence.save_reference(payload)
        except EvidenceValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EvidenceError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {
                "record_id": response.record_id,
                "source_type": response.source_type,
                "reliability": response.reliability,
            },
        )
        return response

    @app.get("/evidence", response_model=RecordsResponse)
    def list_evidence(
        request: Request,
        limit: int = Query(default=20, ge=1, le=100),
    ) -> RecordsResponse:
        evidence: EvidenceService = app.state.evidence
        records = evidence.list_recent(limit=limit)
        _audit_request(request, app.state.db, {"limit": limit, "count": len(records)})
        return RecordsResponse(count=len(records), records=records)

    @app.get("/evidence/{record_id}", response_model=RecordResponse)
    def get_evidence(record_id: str, request: Request) -> RecordResponse:
        evidence: EvidenceService = app.state.evidence
        record = evidence.get_record(record_id)
        _audit_request(
            request,
            app.state.db,
            {"record_id": record_id, "found": record is not None},
        )
        if record is None:
            raise HTTPException(status_code=404, detail="evidence record not found")
        return RecordResponse(record=record)

    @app.post("/projects", response_model=ProjectCreateResponse)
    def create_project_record(
        payload: ProjectCreateRequest,
        request: Request,
    ) -> ProjectCreateResponse:
        indexer: Indexer = app.state.indexer
        db: Database = app.state.db
        try:
            result = create_project(
                app.state.settings.vault_path,
                db,
                indexer,
                name=payload.name,
                description=payload.description,
                project_id=payload.project_id,
                subfolder=payload.subfolder,
                repo=payload.repo,
            )
        except ProjectError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit_request(
            request,
            db,
            {
                "record_id": result.record_id,
                "path": result.path,
                "subfolder": result.subfolder,
            },
        )
        return ProjectCreateResponse(
            record_id=result.record_id,
            path=result.path,
            subfolder=result.subfolder,
            dashboard_link=result.dashboard_link,
            repo=result.repo,
        )

    @app.get("/projects/attention", response_model=ProjectAttentionResponse)
    def project_attention(directory: str | None = None) -> ProjectAttentionResponse:
        return ProjectAttentionResponse(
            **project_summaries(app.state.settings.vault_path, directory)
        )

    @app.post("/projects/{project_id}/log", response_model=WorkLogResponse)
    def append_project_work_log(
        project_id: str,
        payload: WorkLogRequest,
        request: Request,
    ) -> WorkLogResponse:
        try:
            result = append_work_log(
                app.state.settings.vault_path,
                app.state.db,
                app.state.indexer,
                project=project_id,
                title=payload.title,
                goal=payload.goal,
                actions=payload.actions,
                decisions=payload.decisions,
                evidence=payload.evidence,
                next_step=payload.next_step,
                status=payload.status,
                entry_date=payload.entry_date.isoformat() if payload.entry_date else None,
                actor="owner",
            )
        except ProjectError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {
                "record_id": result.record_id,
                "entry_date": result.entry_date,
                "title": result.title,
                "version": result.version,
            },
        )
        return WorkLogResponse(
            record_id=result.record_id,
            path=result.path,
            entry_date=result.entry_date,
            title=result.title,
            version=result.version,
            dashboard_path=result.dashboard_path,
        )

    @app.post("/reindex", response_model=ReindexResponse)
    def reindex() -> ReindexResponse:
        indexer: Indexer = app.state.indexer
        stats = indexer.rebuild()
        last_indexed = app.state.db.get_meta("last_indexed_at")
        return ReindexResponse(**stats.__dict__, last_indexed_at=last_indexed)

    return app
