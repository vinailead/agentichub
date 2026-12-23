"""FastAPI application for Banking Dispute Handler Operations Workbench and portfolio live runner."""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session, sessionmaker

from adlc_core.evals.deterministic_baseline import run_deterministic_baseline
from adlc_core.evals.metrics import NoEligibleCases
from adlc_core.gateway.auth import AuthenticatedActor, get_current_actor
from adlc_core.harness import (
    CheckpointStore,
    DatabaseCheckpointStore,
    DatabaseMemoryStore,
    SQLiteCheckpointStore,
)
from adlc_core.manifest import get_pack_manifest, list_pack_manifests
from adlc_core.observability import TokenomicsLedger
from adlc_core.router import ThreeTrackRouter
from adlc_core.router.byok import list_provider_specs
from adlc_core.router.providers import build_providers_from_env
from adlc_core.schemas import ModelTrack
from agents.master_consultant import ConsultationRequest, run_master_consultation
from agents.spec_discovery import (
    DiscoveryResumeRequest,
    DiscoveryStartRequest,
    resume_spec_discovery,
    start_spec_discovery,
)
from packs.banking.db import create_db_engine, create_session_factory, init_db, seed_banking_db
from packs.banking.pack import BankingDomainPack, load_golden_set
from packs.banking.routes import router as banking_router
from packs.insurance.db import init_insurance_db, seed_insurance_db
from packs.insurance.routes import router as insurance_router
from packs.marketing.db import init_marketing_db
from packs.marketing.routes import router as marketing_router
from packs.retail.db import init_retail_db
from packs.retail.routes import router as retail_router
from packs.telecom.db import init_telecom_db, seed_telecom_db
from packs.telecom.routes import router as telecom_router

logger = logging.getLogger(__name__)

_DEFAULT_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
)


def _get_cors_origins() -> list[str]:
    raw = os.getenv("ADLC_CORS_ORIGINS", "").strip()
    if not raw:
        return list(_DEFAULT_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def create_app(
    *,
    database_url: str | None = None,
    checkpoint_db_path: str = ".adlc_state/live_api_checkpoints.sqlite",
    seed_db: bool = True,
) -> FastAPI:
    """Creates an isolated FastAPI application instance wired with DB and checkpoint stores."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        load_dotenv(override=False)
        engine = create_db_engine(database_url)
        init_db(engine)
        init_telecom_db(engine)
        init_insurance_db(engine)
        init_retail_db(engine)
        init_marketing_db(engine)
        session_factory = create_session_factory(engine)
        if seed_db:
            with session_factory() as session, session.begin():
                seed_banking_db(session)
                seed_telecom_db(session)
                seed_insurance_db(session)
        checkpoint_store: CheckpointStore
        if engine.dialect.name != "sqlite":
            checkpoint_store = DatabaseCheckpointStore(engine)
        else:
            checkpoint_store = SQLiteCheckpointStore(checkpoint_db_path)

        memory_store = DatabaseMemoryStore(engine)
        tokenomics_ledger = TokenomicsLedger(engine)

        application.state.db_engine = engine
        application.state.db_session_factory = session_factory
        application.state.checkpoint_store = checkpoint_store
        application.state.memory_store = memory_store
        application.state.tokenomics_ledger = tokenomics_ledger
        try:
            yield
        finally:
            checkpoint_store.close()
            engine.dispose()

    application = FastAPI(
        title="AgenticHub — Enterprise ADLC Engine",
        version="0.3.0",
        lifespan=lifespan,
    )

    @application.exception_handler(NoEligibleCases)
    async def unavailable_scores(_request: Request, exc: NoEligibleCases) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc), "eligible_cases": 0})

    application.add_middleware(
        CORSMiddleware,
        allow_origins=_get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(banking_router)
    application.include_router(telecom_router)
    application.include_router(insurance_router)
    application.include_router(retail_router)
    application.include_router(marketing_router)

    @application.get("/api/manifests")
    def get_manifests() -> dict[str, Any]:
        return {"manifests": [m.model_dump() for m in list_pack_manifests()]}

    @application.get("/api/manifests/{pack_id}")
    def get_manifest(pack_id: str) -> dict[str, Any]:
        manifest = get_pack_manifest(pack_id)
        if manifest is None:
            raise HTTPException(status_code=404, detail=f"Manifest '{pack_id}' not found")
        return {"manifest": manifest.model_dump()}

    @application.get("/api/{pack_id}/deterministic-baseline")
    def get_deterministic_baseline(pack_id: str) -> dict[str, Any]:
        try:
            report = run_deterministic_baseline(pack_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"baseline": report.model_dump()}

    @application.get("/api/{pack_id}/tokenomics")
    def get_pack_tokenomics(
        pack_id: str,
        request: Request,
        daily_budget_usd: float = 25.0,
    ) -> dict[str, Any]:
        ledger: TokenomicsLedger = request.app.state.tokenomics_ledger
        return ledger.get_summary(pack_id=pack_id, daily_budget_usd=daily_budget_usd)

    @application.get("/api/{pack_id}/memory/{entity_id}")
    def get_pack_entity_memory(
        pack_id: str,
        entity_id: str,
        request: Request,
        limit: int = 5,
    ) -> dict[str, Any]:
        memory: DatabaseMemoryStore = request.app.state.memory_store
        return {
            "pack_id": pack_id,
            "entity_id": entity_id,
            "episodes": memory.recall_entity(pack_id=pack_id, entity_id=entity_id, limit=limit),
        }

    @application.get("/api/auth/whoami")
    def auth_whoami(
        actor: AuthenticatedActor = Depends(get_current_actor),  # noqa: B008
    ) -> dict[str, Any]:
        return {"actor": actor.model_dump()}

    @application.post("/api/{pack_id}/threads/{thread_id}/stop")
    def stop_pack_thread(
        pack_id: str,
        thread_id: str,
        request: Request,
        actor: AuthenticatedActor = Depends(get_current_actor),  # noqa: B008
    ) -> dict[str, Any]:
        store: CheckpointStore = request.app.state.checkpoint_store
        existing = store.load_checkpoint(thread_id)
        if existing is None:
            raise HTTPException(status_code=404, detail=f"Thread '{thread_id}' not found")
        if str(existing.get("pack_id")) != pack_id:
            raise HTTPException(status_code=403, detail="Thread does not belong to requested pack")
        store.save_checkpoint(
            thread_id=thread_id,
            pack_id=pack_id,
            current_node=str(existing["current_node"]),
            status="cancelled",
            state={
                **dict(existing["state"]),
                "status": "cancelled",
                "cancelled_by": actor.actor_id,
            },
        )
        return {
            "pack_id": pack_id,
            "thread_id": thread_id,
            "status": "cancelled",
            "cancelled_by": actor.actor_id,
        }

    @application.get("/health")
    def health() -> dict[str, Any]:
        live_ready = False
        models: dict[str, str] = {}
        try:
            ow, fr = build_providers_from_env(mode="live")
            live_ready = True
            models = {"open_weight": ow.model, "frontier": fr.model}
        except (ValueError, KeyError, OSError):
            live_ready = False
        return {"status": "ok", "live_ready": live_ready, "models": models}

    @application.get("/api/banking/samples")
    def banking_samples() -> dict[str, Any]:
        cases = load_golden_set()
        public = [c for c in cases if not c.is_chaos]
        pii = next((c for c in cases if c.chaos_type == "pii"), None)
        inj = next((c for c in cases if c.chaos_type == "injection"), None)
        amb = next((c for c in cases if c.chaos_type == "ambiguous"), None)

        selected = []
        if public:
            selected.append(public[0])
        if len(public) > 25:
            selected.append(public[25])
        for item in (pii, inj, amb):
            if item:
                selected.append(item)

        return {
            "samples": [
                {
                    "case_id": c.case_id,
                    "source": c.source,
                    "is_chaos": c.is_chaos,
                    "chaos_type": c.chaos_type,
                    "narrative": c.input_payload["narrative"],
                    "channel": c.input_payload.get("channel", "web_portal"),
                    "product": c.input_payload.get("product", "Checking or savings account"),
                }
                for c in selected
            ]
        }

    @application.post("/api/banking/run")
    def run_banking_case(req: BankingRunRequest, request: Request) -> dict[str, Any]:
        store: CheckpointStore = request.app.state.checkpoint_store
        factory: sessionmaker[Session] = request.app.state.db_session_factory
        try:
            ow, fr = build_providers_from_env(mode=req.mode)
            model_router = ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
            pack = BankingDomainPack(
                router=model_router,
                checkpoint_store=store,
                db_session_factory=factory,
            )
            state, trace = pack.run_case(
                case_id=req.case_id,
                input_payload={
                    "channel": req.channel,
                    "product": req.product,
                    "narrative": req.narrative,
                },
                track=req.track,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (RuntimeError, OSError) as exc:
            logger.exception("Legacy banking run failed")
            raise HTTPException(
                status_code=500, detail="Execution failed; check server logs."
            ) from exc

        return {
            "status": state.get("status"),
            "blocked": bool(state.get("blocked", False)),
            "block_reason": state.get("block_reason"),
            "redacted_narrative": state.get("redacted_narrative"),
            "pii_entities": state.get("pii_redaction", {}).get("entities", []),
            "retrieved_clauses": [
                {"section_id": c["section_id"], "title": c["title"]}
                for c in state.get("retrieved_clauses", [])
            ],
            "llm_response": state.get("llm_response"),
            "triage_output": state.get("triage_output"),
            "checker_verdict": state.get("checker_verdict"),
            "consumer_notice": state.get("consumer_notice"),
            "hitl_reason": state.get("hitl_reason"),
            "proposed_action": state.get("proposed_action"),
            "mcp_action_result": state.get("mcp_action_result"),
            "trace": trace.model_dump(),
        }

    @application.post("/api/banking/hitl/resolve")
    def resolve_banking_hitl(req: HITLResolveRequest, request: Request) -> dict[str, Any]:
        store: CheckpointStore = request.app.state.checkpoint_store
        factory: sessionmaker[Session] = request.app.state.db_session_factory
        try:
            ow, fr = build_providers_from_env(mode=req.mode)
            model_router = ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
            pack = BankingDomainPack(
                router=model_router,
                checkpoint_store=store,
                db_session_factory=factory,
            )
            resumed, trace = pack.resume_hitl(
                thread_id=req.thread_id,
                approved=req.approved,
                reviewer=req.reviewer,
                review_note=req.review_note,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        return {
            "status": resumed.get("status"),
            "mcp_action_result": resumed.get("mcp_action_result"),
            "reviewer": req.reviewer,
            "trace": trace.model_dump(),
        }

    # ── FDE Discovery & BYOK Provider Endpoints ──
    @application.get("/api/providers")
    def list_byok_providers() -> dict[str, Any]:
        """List supported session-only BYOK LLM provider specifications.

        Returns:
            Dictionary containing the ``providers`` list.
        """
        return {"providers": list_provider_specs()}

    @application.post("/api/master/consult")
    def master_consult(req: ConsultationRequest) -> dict[str, Any]:
        """Evaluate workflow readiness and recommend a vertical domain pack.

        Args:
            req: Validated consultation intake request.

        Returns:
            Serialized ``ConsultationResponse`` dictionary.
        """
        return run_master_consultation(req).model_dump()

    @application.post("/api/discovery/start")
    def discovery_start(req: DiscoveryStartRequest) -> dict[str, Any]:
        """Run Pass 1 of Two-Pass LangGraph spec-driven discovery.

        Args:
            req: Validated workflow requirement and volume/sensitivity metadata.

        Returns:
            Serialized ``DiscoveryResponse`` paused at clarification interrupt.
        """
        return start_spec_discovery(req).model_dump()

    @application.post("/api/discovery/resume")
    def discovery_resume(req: DiscoveryResumeRequest) -> dict[str, Any]:
        """Resume Pass 2 of discovery and generate `spec.md` and `eval_set.json`.

        Args:
            req: Thread ID and user answers for blocking clarification questions.

        Returns:
            Serialized completed ``DiscoveryResponse`` with generated pack.

        Raises:
            HTTPException: 404 when ``thread_id`` does not exist.
        """
        try:
            return resume_spec_discovery(req).model_dump()
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return application


class BankingRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = "LIVE-CUSTOM-001"
    channel: str = "web_portal"
    product: str = "Checking or savings account"
    narrative: str = Field(min_length=5, max_length=4000)
    track: ModelTrack = ModelTrack.TIERED_HYBRID
    mode: str = "live"


class HITLResolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thread_id: str
    approved: bool
    reviewer: str = "compliance_officer"
    review_note: str = "Reviewed in Benchmark Explorer UI"
    mode: str = "live"


app = create_app()


def serve() -> None:
    port = int(os.getenv("ADLC_API_PORT", "8000"))
    uvicorn.run("adlc_core.api:app", host="127.0.0.1", port=port, reload=False)


if __name__ == "__main__":
    serve()
