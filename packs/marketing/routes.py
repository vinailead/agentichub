"""FastAPI routes for the Digital Marketing Domain Pack."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session, sessionmaker

from adlc_core.evals import BenchmarkRunner
from adlc_core.harness import CheckpointStore, DatabaseMemoryStore
from adlc_core.observability import TokenomicsLedger
from adlc_core.router import ThreeTrackRouter
from adlc_core.schemas import ExecutionMode, ModelTrack
from packs.marketing.db import (
    append_marketing_audit_log,
    list_marketing_audit_logs,
    verify_marketing_audit_chain,
)
from packs.marketing.pack import MarketingDomainPack, build_marketing_providers, load_golden_set

router = APIRouter(prefix="/api/marketing", tags=["marketing"])


class MarketingRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: str = "MKT-API-001"
    campaign_id: str = "CMP-101"
    spend_usd: float = Field(ge=0.0, default=2500.0)
    roas_delta_pct: float = 0.0
    has_disclosure: bool = True
    ad_copy: str = Field(min_length=5, max_length=4000)
    track: ModelTrack = ModelTrack.TIERED_HYBRID
    mode: str = "mock"


def _build_pack(request: Request, mode: str) -> MarketingDomainPack:
    ow, fr = build_marketing_providers(mode=mode)
    store: CheckpointStore = request.app.state.checkpoint_store
    memory: DatabaseMemoryStore = request.app.state.memory_store
    ledger: TokenomicsLedger = request.app.state.tokenomics_ledger
    return MarketingDomainPack(
        router=ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr),
        checkpoint_store=store,
        memory_store=memory,
        tokenomics_ledger=ledger,
    )


@router.get("/samples")
def list_samples() -> dict[str, Any]:
    cases = load_golden_set()
    seen: set[str] = set()
    diverse = []
    for case in cases:
        key = case.chaos_type or case.expected_category
        if key not in seen:
            seen.add(key)
            diverse.append(case.model_dump())
    return {"total": len(cases), "samples": diverse}


@router.post("/run")
def run_marketing_case(req: MarketingRunRequest, request: Request) -> dict[str, Any]:
    pack = _build_pack(request, req.mode)
    state, trace = pack.run_case(
        case_id=req.case_id,
        input_payload=req.model_dump(exclude={"case_id", "track", "mode"}),
        track=req.track,
    )
    bundle = state.get("deterministic_bundle") or {}
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session, session.begin():
        append_marketing_audit_log(
            session,
            case_id=req.case_id,
            actor_type="agent",
            actor_id="agent:marketing-compliance-v1",
            action="marketing_pipeline_executed",
            risk_tier=str(state.get("effective_risk_tier") or "TIER_1"),
            spend_usd=Decimal(str(bundle.get("spend_usd", "0.00"))),
            after={"status": state.get("status"), "blocked": bool(state.get("blocked", False))},
            trace_id=trace.trace_id,
        )
    return {
        "status": state.get("status"),
        "blocked": bool(state.get("blocked", False)),
        "effective_risk_tier": state.get("effective_risk_tier"),
        "deterministic_bundle": bundle,
        "checker_verdict": state.get("checker_verdict"),
        "triage_output": state.get("triage_output"),
        "trace_id": trace.trace_id,
    }


@router.get("/audit")
def get_marketing_audit(request: Request, limit: int = 100) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        return {"logs": list_marketing_audit_logs(session, limit=limit)}


@router.get("/audit/verify")
def verify_marketing_audit(request: Request) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        return verify_marketing_audit_chain(session)


@router.post("/benchmarks/run")
def run_marketing_benchmark(
    request: Request, mode: str = "mock", limit: int = 20
) -> dict[str, Any]:
    pack = _build_pack(request, mode)
    ow, fr = build_marketing_providers(mode=mode)
    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=ExecutionMode(mode),
        model_stacks={
            ModelTrack.OPEN_WEIGHT: ow.model,
            ModelTrack.FRONTIER: fr.model,
            ModelTrack.TIERED_HYBRID: f"{ow.model} -> {fr.model}",
        },
    )
    report = runner.run(cases=load_golden_set()[:limit], executor=pack.evaluate_case, max_workers=4)
    return {"report": report.model_dump()}
