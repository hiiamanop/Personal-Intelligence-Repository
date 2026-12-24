"""FastAPI application factory and routes."""

from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager, suppress
from dataclasses import asdict
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse

from . import __version__
from .attribution import (
    SERVICE_WRITER,
    request_actor,
    request_writer,
)
from .auth import BearerAuthMiddleware, load_or_create_token
from .capture import (
    CaptureError,
    capture_inbox,
    capture_note,
    capture_status,
    refresh_inbox_dashboard,
)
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
    CaptureBatchResponse,
    CaptureInboxRequest,
    CaptureNoteRequest,
    CaptureNoteResponse,
    CaptureStatusResponse,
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
from .proxy import create_proxy_client, is_loopback_host, register_proxy_routes
from .retrieval import Retriever
from .review_ui import EVIDENCE_REVIEW_UI
from .watcher import start_watcher

logger = logging.getLogger(__name__)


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
    proxy_enabled = current_settings.proxy_enabled and is_loopback_host(
        current_settings.host
    )
    if current_settings.proxy_enabled and not proxy_enabled:
        logger.warning("model proxy disabled because PIR_HOST is not a loopback address")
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
        stats = indexer.sync()
        if stats.errors:
            logger.warning("index sync reported %d errors", len(stats.errors))
        try:
            refresh_inbox_dashboard(active.vault_path, db, indexer)
        except Exception:
            logger.exception("failed to refresh the inbox dashboard")
        if active.auto_capture_inbox:
            try:
                auto_result = await asyncio.to_thread(
                    capture_inbox,
                    active.vault_path,
                    db,
                    indexer,
                    min_age_seconds=active.auto_capture_min_age_seconds,
                    actor="service",
                    writer=SERVICE_WRITER,
                )
                if auto_result.captured:
                    logger.info(
                        "auto-captured %d inbox notes",
                        len(auto_result.captured),
                    )
                if auto_result.failed:
                    logger.warning(
                        "inbox auto-capture failed for %d notes",
                        len(auto_result.failed),
                    )
            except Exception:
                logger.exception("inbox auto-capture failed")
        retriever = Retriever(db)
        memory = MemoryService(active.vault_path, db, indexer)
        provider = BingRssProvider() if active.search_provider == "bing" else NullProvider()
        evidence = EvidenceService(
            active.vault_path,
            db,
            indexer,
            retriever,
            provider=provider,
            auto_verify=active.evidence_auto_verify,
        )
        if active.evidence_auto_verify:
            try:
                auto_verified = evidence.auto_verify_pending()
                if auto_verified:
                    logger.info(
                        "auto-verified %d pending evidence records",
                        len(auto_verified),
                    )
            except Exception:
                logger.exception("evidence auto-verification failed")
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

        reconcile_task: asyncio.Task | None = None
        if active.reconcile_interval_seconds > 0:

            async def reconcile_loop() -> None:
                while True:
                    await asyncio.sleep(active.reconcile_interval_seconds)
                    try:
                        sync_stats = await asyncio.to_thread(indexer.sync)
                        if sync_stats.errors or sync_stats.indexed or sync_stats.deleted:
                            await asyncio.to_thread(
                                refresh_inbox_dashboard,
                                active.vault_path,
                                db,
                                indexer,
                            )
                    except asyncio.CancelledError:
                        raise
                    except Exception:
                        logger.exception("periodic reconciliation failed")

            reconcile_task = asyncio.create_task(reconcile_loop())

        proxy_client = None
        if getattr(app.state, "proxy_enabled", False):
            proxy_client = create_proxy_client(active.proxy_timeout_seconds)
            app.state.proxy_client = proxy_client

        async with mcp.session_manager.run():
            try:
                yield
            finally:
                if reconcile_task is not None:
                    reconcile_task.cancel()
                    with suppress(asyncio.CancelledError):
                        await reconcile_task
                if observer is not None:
                    observer.stop()
                    observer.join(timeout=5)
                if proxy_client is not None:
                    await proxy_client.aclose()
                    app.state.proxy_client = None

    app = FastAPI(
        title="Personal Intelligence Repository",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = current_settings
    app.state.token_info = token_info
    app.state.mcp = mcp
    app.state.proxy_enabled = proxy_enabled
    app.state.proxy_client = None

    if proxy_enabled:
        register_proxy_routes(app)

    app.add_middleware(
        BearerAuthMiddleware,
        token=token_info.token,
        scopes=token_info.scopes,
        db=Database(current_settings.db_path),
    )
    app.mount("/mcp", mcp_app)

    def is_admin(request: Request) -> bool:
        return "admin" in set(getattr(request.state, "pir_scopes", ()))

    def deny_restricted(request: Request, resource: str | None = None) -> None:
        app.state.db.log_event(
            "restricted_access_denied",
            resource[:200] if resource else None,
            "agent" if request.headers.get("x-pir-tool") else "authenticated-client",
            json.dumps({"path": request.url.path, "method": request.method}),
        )
        raise HTTPException(
            status_code=403,
            detail="Admin scope required for restricted records.",
        )

    @app.get("/")
    def root() -> dict[str, str]:
        return {"name": "Personal Intelligence Repository", "version": __version__}

    @app.get("/review/evidence", include_in_schema=False)
    def evidence_review_page() -> HTMLResponse:
        return HTMLResponse(
            EVIDENCE_REVIEW_UI,
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": (
                    "default-src 'self'; script-src 'unsafe-inline'; "
                    "style-src 'unsafe-inline'; img-src 'self' data:; "
                    "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'"
                ),
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
            },
        )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        db: Database = app.state.db
        observer = app.state.observer
        record_count = db.record_count()
        last_indexed = db.get_meta("last_indexed_at")
        last_sync_at = db.get_meta("last_sync_at")
        raw_errors = db.get_meta("last_sync_errors")
        try:
            index_errors = len(json.loads(raw_errors)) if raw_errors else 0
        except (TypeError, ValueError):
            index_errors = 1 if raw_errors else 0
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
            last_sync_at=last_sync_at,
            index_errors=index_errors,
            proxy_enabled=bool(getattr(app.state, "proxy_enabled", False)),
            version=__version__,
        )

    @app.post("/retrieve", response_model=RetrievalResponse)
    def retrieve(payload: RetrievalRequest, request: Request) -> RetrievalResponse:
        if payload.include_restricted and not is_admin(request):
            deny_restricted(request)
        retriever: Retriever = app.state.retriever
        hits = retriever.search(
            query=payload.query,
            domains=payload.domains,
            limit=payload.limit,
            include_restricted=payload.include_restricted,
            fallback=payload.fallback,
            strict=payload.strict,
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
        if include_restricted and not is_admin(request):
            deny_restricted(request, record_id)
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
            candidate = memory.propose(
                payload,
                actor=request_actor(request),
                writer=request_writer(request),
            )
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
        if not is_admin(request):
            candidates = [
                candidate
                for candidate in candidates
                if candidate.sensitivity != "restricted"
            ]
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
        if candidate.sensitivity == "restricted" and not is_admin(request):
            deny_restricted(request, candidate_id)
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
            candidate = memory.submit_feedback(
                payload,
                actor=request_actor(request),
                writer=request_writer(request),
            )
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
        events = memory.history(
            limit=limit,
            include_restricted=is_admin(request),
        )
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
            response = evidence.save_reference(
                payload,
                writer=request_writer(request),
            )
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

    @app.get("/evidence/pending", response_model=RecordsResponse)
    def pending_evidence(
        request: Request,
        limit: int = Query(default=100, ge=1, le=200),
    ) -> RecordsResponse:
        evidence: EvidenceService = app.state.evidence
        records = evidence.list_pending_verification(limit=limit)
        _audit_request(request, app.state.db, {"limit": limit, "count": len(records)})
        return RecordsResponse(count=len(records), records=records)

    @app.post("/evidence/{record_id}/verify", response_model=RecordResponse)
    def verify_evidence(record_id: str, request: Request) -> RecordResponse:
        evidence: EvidenceService = app.state.evidence
        try:
            record = evidence.verify_reference(
                record_id,
                note="Approved via local evidence review page",
                writer=request_writer(request),
            )
        except EvidenceValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EvidenceError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit_request(
            request,
            app.state.db,
            {"record_id": record_id, "verified": True},
        )
        return RecordResponse(record=record)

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
                actor=request_actor(request),
                writer=request_writer(request),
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
                actor=request_actor(request),
                writer=request_writer(request),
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

    @app.post("/capture/note", response_model=CaptureNoteResponse)
    def capture_note_route(
        payload: CaptureNoteRequest,
        request: Request,
    ) -> CaptureNoteResponse:
        actor = request_actor(request)
        writer = request_writer(request)
        try:
            result = capture_note(
                app.state.settings.vault_path,
                app.state.db,
                app.state.indexer,
                path=payload.path,
                domain=payload.domain,
                record_type=payload.record_type,
                sensitivity=payload.sensitivity,
                confidence=payload.confidence,
                title=payload.title,
                record_id=payload.record_id,
                tags=payload.tags,
                related=payload.related,
                dry_run=payload.dry_run,
                actor=actor,
                writer=writer,
            )
        except CaptureError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _audit_request(request, app.state.db, {"source": result.source, "record_id": result.record_id})
        return CaptureNoteResponse(**asdict(result))

    @app.post("/capture/inbox", response_model=CaptureBatchResponse)
    def capture_inbox_route(
        payload: CaptureInboxRequest,
        request: Request,
    ) -> CaptureBatchResponse:
        actor = request_actor(request)
        writer = request_writer(request)
        result = capture_inbox(
            app.state.settings.vault_path,
            app.state.db,
            app.state.indexer,
            domain=payload.domain,
            record_type=payload.record_type,
            sensitivity=payload.sensitivity,
            confidence=payload.confidence,
            tags=payload.tags,
            related=payload.related,
            min_age_seconds=payload.min_age_seconds,
            dry_run=payload.dry_run,
            actor=actor,
            writer=writer,
        )
        _audit_request(
            request,
            app.state.db,
            {
                "captured": len(result.captured),
                "failed": len(result.failed),
                "skipped": len(result.skipped),
            },
        )
        return CaptureBatchResponse(
            captured=[CaptureNoteResponse(**asdict(item)) for item in result.captured],
            failed=[CaptureNoteResponse(**asdict(item)) for item in result.failed],
            skipped=[CaptureNoteResponse(**asdict(item)) for item in result.skipped],
        )

    @app.get("/capture/status", response_model=CaptureStatusResponse)
    def capture_status_route(
        refresh: bool = False,
        force: bool = False,
    ) -> CaptureStatusResponse:
        return CaptureStatusResponse(
            **capture_status(
                app.state.settings.vault_path,
                app.state.db,
                app.state.indexer,
                refresh=refresh,
                force=force,
            )
        )

    @app.post("/reindex", response_model=ReindexResponse)
    def reindex() -> ReindexResponse:
        indexer: Indexer = app.state.indexer
        stats = indexer.rebuild()
        last_indexed = app.state.db.get_meta("last_indexed_at")
        return ReindexResponse(**stats.__dict__, last_indexed_at=last_indexed)

    return app
