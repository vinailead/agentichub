"""FastAPI routes & SSE streaming for the isolated Insurance FNOL & Claims Coverage domain."""

from __future__ import annotations

import asyncio
import json
import threading
import uuid
from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, sessionmaker

from adlc_core.evals import BenchmarkRunner
from adlc_core.gateway import PIIRedactor
from adlc_core.harness import CheckpointStore, DatabaseMemoryStore
from adlc_core.observability import TokenomicsLedger
from adlc_core.router import ThreeTrackRouter
from adlc_core.schemas import ExecutionMode, ModelTrack
from packs.insurance.db import (
    InsuranceAuditLog,
    InsuranceClaim,
    InsurancePayout,
    InsurancePolicyholder,
    append_insurance_audit_log,
    post_claim_payout,
    verify_insurance_audit_chain,
)
from packs.insurance.pack import (
    InsuranceDomainPack,
    build_insurance_providers,
    load_golden_set,
)

router = APIRouter(prefix="/api/insurance", tags=["insurance"])


class CreateClaimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policyholder_id: str = "ph-101"
    channel: str = "web_portal"
    line_of_business: str = "auto"
    estimated_loss_usd: float = Field(ge=0.0, default=1500.0)
    police_report_filed: bool = True
    narrative: str = Field(min_length=5, max_length=4000)


class RunClaimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    track: ModelTrack = ModelTrack.TIERED_HYBRID
    mode: str = "mock"


class HITLDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approved: bool
    reviewer: str = "senior_adjuster"
    review_note: str = "Reviewed in Insurance Claims Workbench"
    idempotency_key: str | None = None
    mode: str = "mock"


class BenchmarkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: str = "mock"
    limit: int = Field(ge=5, le=100, default=20)


def _serialize_policyholder(ph: InsurancePolicyholder) -> dict[str, Any]:
    return {
        "id": ph.id,
        "full_name": ph.full_name,
        "policy_number": ph.policy_number,
        "line_of_business": ph.line_of_business,
        "deductible_usd": float(ph.deductible_usd),
        "policy_limit_usd": float(ph.policy_limit_usd),
        "days_since_inception": ph.days_since_inception,
        "prior_claims_12m": ph.prior_claims_12m,
        "region": ph.region,
    }


def _serialize_claim(claim: InsuranceClaim, include_details: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": claim.id,
        "claim_number": claim.claim_number,
        "policyholder_id": claim.policyholder_id,
        "policy_number": claim.policyholder.policy_number if claim.policyholder else "",
        "policyholder_name": claim.policyholder.full_name if claim.policyholder else "",
        "channel": claim.channel,
        "line_of_business": claim.line_of_business,
        "narrative_redacted": claim.narrative_redacted,
        "police_report_filed": claim.police_report_filed,
        "estimated_loss_usd": float(claim.estimated_loss_usd),
        "deductible_usd": float(claim.deductible_usd),
        "recommended_payout_usd": float(claim.recommended_payout_usd),
        "coverage_status": claim.coverage_status,
        "siu_fraud_score": claim.siu_fraud_score,
        "siu_fraud_band": claim.siu_fraud_band,
        "category": claim.category,
        "risk_tier": claim.risk_tier,
        "status": claim.status,
        "confidence": claim.confidence,
        "thread_id": claim.thread_id,
        "created_at": claim.created_at.isoformat(),
        "updated_at": claim.updated_at.isoformat(),
    }
    if include_details:
        data["policyholder"] = (
            _serialize_policyholder(claim.policyholder) if claim.policyholder else None
        )
        data["deterministic_bundle"] = (
            json.loads(claim.deterministic_json) if claim.deterministic_json else None
        )
        data["retrieved_clauses"] = (
            json.loads(claim.retrieved_clauses_json) if claim.retrieved_clauses_json else []
        )
        data["producer_output"] = (
            json.loads(claim.producer_output_json) if claim.producer_output_json else None
        )
        data["checker_verdict"] = (
            json.loads(claim.checker_verdict_json) if claim.checker_verdict_json else None
        )
        data["last_trace"] = json.loads(claim.last_trace_json) if claim.last_trace_json else None
        data["payouts"] = [
            {
                "id": p.id,
                "amount_usd": float(p.amount_usd),
                "ledger_ref": p.ledger_ref,
                "idempotency_key": p.idempotency_key,
                "approved_by": p.approved_by,
                "status": p.status,
                "review_note": p.review_note,
                "approved_at": p.approved_at.isoformat(),
            }
            for p in claim.payouts
        ]
    return data


def _build_pack(request: Request, mode: str) -> InsuranceDomainPack:
    ow, fr = build_insurance_providers(mode=mode)
    model_router = ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
    store: CheckpointStore = request.app.state.checkpoint_store
    memory: DatabaseMemoryStore = request.app.state.memory_store
    ledger: TokenomicsLedger = request.app.state.tokenomics_ledger
    return InsuranceDomainPack(
        router=model_router,
        checkpoint_store=store,
        memory_store=memory,
        tokenomics_ledger=ledger,
    )


@router.get("/policyholders")
def list_policyholders(request: Request) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        rows = (
            session.execute(select(InsurancePolicyholder).order_by(InsurancePolicyholder.id.asc()))
            .scalars()
            .all()
        )
        return {"policyholders": [_serialize_policyholder(r) for r in rows]}


@router.get("/claims")
def list_claims(request: Request) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        rows = (
            session.execute(select(InsuranceClaim).order_by(desc(InsuranceClaim.updated_at)))
            .scalars()
            .all()
        )
        return {"claims": [_serialize_claim(r) for r in rows]}


@router.post("/claims")
def create_claim(req: CreateClaimRequest, request: Request) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    redactor = PIIRedactor()
    redacted = redactor.redact(req.narrative)
    with factory() as session, session.begin():
        ph = session.get(InsurancePolicyholder, req.policyholder_id)
        if ph is None:
            raise HTTPException(
                status_code=404, detail=f"Policyholder '{req.policyholder_id}' not found"
            )
        claim_id = f"clm-{uuid.uuid4().hex[:8]}"
        claim = InsuranceClaim(
            id=claim_id,
            claim_number=f"FNOL-2026-{uuid.uuid4().hex[:4].upper()}",
            policyholder_id=ph.id,
            channel=req.channel,
            line_of_business=req.line_of_business,
            narrative_redacted=redacted.redacted_text,
            police_report_filed=req.police_report_filed,
            estimated_loss_usd=Decimal(str(req.estimated_loss_usd)).quantize(Decimal("0.01")),
            deductible_usd=ph.deductible_usd,
            recommended_payout_usd=Decimal("0.00"),
            status="open",
        )
        session.add(claim)
        session.flush()
        append_insurance_audit_log(
            session,
            claim_id=claim.id,
            actor_type="human",
            actor_id="fnol_intake",
            action="claim_created",
            risk_tier="TIER_0",
            after={
                "claim_number": claim.claim_number,
                "pii_redacted_count": len(redacted.entities),
            },
        )
        session.refresh(claim)
        return {"claim": _serialize_claim(claim, include_details=True)}


@router.get("/claims/{claim_id}")
def get_claim(claim_id: str, request: Request) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        claim = session.get(InsuranceClaim, claim_id)
        if claim is None:
            raise HTTPException(status_code=404, detail=f"Claim '{claim_id}' not found")
        return {"claim": _serialize_claim(claim, include_details=True)}


def _persist_run_result(
    factory: sessionmaker[Session],
    claim_id: str,
    thread_id: str,
    state: dict[str, Any],
    trace_dump: dict[str, Any],
) -> None:
    with factory() as session, session.begin():
        claim = session.get(InsuranceClaim, claim_id)
        if claim is None:
            return
        bundle = state.get("deterministic_bundle") or {}
        cov = bundle.get("coverage_math") or {}
        siu = bundle.get("siu_fraud") or {}
        triage = state.get("triage_output") or {}
        verdict = state.get("checker_verdict") or {}

        claim.thread_id = thread_id
        claim.status = str(state.get("status", "completed"))
        claim.risk_tier = state.get("effective_risk_tier") or triage.get("risk_tier")
        if triage:
            claim.category = str(triage.get("category", ""))
            claim.confidence = float(triage.get("confidence", 0.0))
        if cov:
            claim.recommended_payout_usd = Decimal(str(cov.get("recommended_payout_usd", "0.00")))
            claim.coverage_status = str(cov.get("coverage_status", ""))
        if siu:
            claim.siu_fraud_score = float(siu.get("score", 0.0))
            claim.siu_fraud_band = str(siu.get("band", "low"))
        claim.deterministic_json = json.dumps(bundle) if bundle else None
        claim.retrieved_clauses_json = json.dumps(state.get("retrieved_clauses", []))
        claim.producer_output_json = json.dumps(triage) if triage else None
        claim.checker_verdict_json = json.dumps(verdict) if verdict else None
        claim.last_trace_json = json.dumps(trace_dump)

        append_insurance_audit_log(
            session,
            claim_id=claim.id,
            actor_type="agent",
            actor_id="agent:insurance-fnol-v1",
            action="fnol_pipeline_executed",
            risk_tier=str(claim.risk_tier or "TIER_1"),
            after={
                "status": claim.status,
                "category": claim.category,
                "recommended_payout_usd": str(claim.recommended_payout_usd),
                "siu_fraud_score": claim.siu_fraud_score,
            },
            trace_id=str(trace_dump.get("trace_id", "")),
        )


@router.post("/claims/{claim_id}/run")
async def run_claim_sse(claim_id: str, req: RunClaimRequest, request: Request) -> StreamingResponse:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        claim = session.get(InsuranceClaim, claim_id)
        if claim is None:
            raise HTTPException(status_code=404, detail=f"Claim '{claim_id}' not found")
        ph = claim.policyholder
        payload = {
            "policy_number": ph.policy_number,
            "line_of_business": claim.line_of_business,
            "estimated_loss_usd": float(claim.estimated_loss_usd),
            "deductible_usd": float(claim.deductible_usd),
            "policy_limit_usd": float(ph.policy_limit_usd),
            "days_since_inception": ph.days_since_inception,
            "prior_claims_12m": ph.prior_claims_12m,
            "police_report_filed": claim.police_report_filed,
            "narrative": claim.narrative_redacted,
        }

    pack = _build_pack(request, req.mode)
    thread_id = f"ins-{claim_id}-{uuid.uuid4().hex[:8]}"
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

    def _on_event(evt: Any) -> None:
        loop.call_soon_threadsafe(
            queue.put_nowait,
            {"event": evt.event_type, "data": evt.model_dump()},
        )

    def _worker() -> None:
        try:
            state, trace = pack.run_case(
                case_id=claim_id,
                input_payload=payload,
                track=req.track,
                thread_id=thread_id,
                on_event=_on_event,
            )
            _persist_run_result(factory, claim_id, thread_id, state, trace.model_dump())
            loop.call_soon_threadsafe(
                queue.put_nowait,
                {
                    "event": "run_complete",
                    "data": {
                        "claim_id": claim_id,
                        "thread_id": thread_id,
                        "status": state.get("status"),
                        "trace_id": trace.trace_id,
                    },
                },
            )
        except Exception as exc:  # noqa: BLE001
            loop.call_soon_threadsafe(
                queue.put_nowait,
                {"event": "error", "data": {"message": str(exc)}},
            )
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    threading.Thread(target=_worker, daemon=True).start()

    async def _stream() -> AsyncIterator[str]:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield f"event: {item['event']}\ndata: {json.dumps(item['data'], default=str)}\n\n"

    return StreamingResponse(_stream(), media_type="text/event-stream")


@router.post("/claims/{claim_id}/hitl")
def resolve_claim_hitl(claim_id: str, req: HITLDecisionRequest, request: Request) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        claim = session.get(InsuranceClaim, claim_id)
        if claim is None:
            raise HTTPException(status_code=404, detail=f"Claim '{claim_id}' not found")
        if not claim.thread_id:
            raise HTTPException(status_code=400, detail="Claim has not been triaged yet")
        thread_id = claim.thread_id
        payout_amount = claim.recommended_payout_usd

    pack = _build_pack(request, req.mode)
    try:
        resumed, _trace = pack.resume_hitl(
            thread_id=thread_id,
            approved=req.approved,
            reviewer=req.reviewer,
            review_note=req.review_note,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    idempotency_key = req.idempotency_key or f"ins-hitl-{claim_id}-{thread_id}"
    with factory() as session, session.begin():
        claim = session.get(InsuranceClaim, claim_id)
        if claim is None:
            raise HTTPException(status_code=404, detail="Claim not found")
        if req.approved:
            payout, replayed = post_claim_payout(
                session,
                claim_id=claim_id,
                amount_usd=payout_amount,
                idempotency_key=idempotency_key,
                approved_by=req.reviewer,
                review_note=req.review_note,
            )
            return {
                "status": "disbursed",
                "replayed": replayed,
                "payout": {
                    "id": payout.id,
                    "ledger_ref": payout.ledger_ref,
                    "amount_usd": float(payout.amount_usd),
                    "idempotency_key": payout.idempotency_key,
                },
            }
        claim.status = "hitl_rejected"
        append_insurance_audit_log(
            session,
            claim_id=claim.id,
            actor_type="human",
            actor_id=req.reviewer,
            action="payout_rejected",
            risk_tier="TIER_2",
            after={"note": req.review_note, "status": resumed.get("status")},
        )
        return {"status": "hitl_rejected", "replayed": False, "payout": None}


@router.get("/audit")
def list_audit_logs(request: Request, limit: int = 100) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        rows = (
            session.execute(
                select(InsuranceAuditLog).order_by(desc(InsuranceAuditLog.id)).limit(limit)
            )
            .scalars()
            .all()
        )
        payouts = (
            session.execute(
                select(InsurancePayout).order_by(desc(InsurancePayout.approved_at)).limit(50)
            )
            .scalars()
            .all()
        )
        return {
            "logs": [
                {
                    "id": r.id,
                    "claim_id": r.claim_id,
                    "actor_type": r.actor_type,
                    "actor_id": r.actor_id,
                    "action": r.action,
                    "risk_tier": r.risk_tier,
                    "before_json": r.before_json,
                    "after_json": r.after_json,
                    "trace_id": r.trace_id,
                    "prev_hash": r.prev_hash,
                    "entry_hash": r.entry_hash,
                    "created_at": r.created_at.isoformat(),
                }
                for r in rows
            ],
            "payouts": [
                {
                    "id": p.id,
                    "claim_id": p.claim_id,
                    "amount_usd": float(p.amount_usd),
                    "ledger_ref": p.ledger_ref,
                    "idempotency_key": p.idempotency_key,
                    "approved_by": p.approved_by,
                    "status": p.status,
                    "approved_at": p.approved_at.isoformat(),
                }
                for p in payouts
            ],
        }


@router.get("/audit/verify")
def verify_audit_logs(request: Request) -> dict[str, Any]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    with factory() as session:
        return verify_insurance_audit_chain(session)


@router.post("/benchmarks/run")
def run_insurance_benchmark(req: BenchmarkRequest, request: Request) -> dict[str, Any]:
    pack = _build_pack(request, req.mode)
    cases = load_golden_set()[: req.limit]
    ow, fr = build_insurance_providers(mode=req.mode)
    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=ExecutionMode(req.mode),
        model_stacks={
            ModelTrack.OPEN_WEIGHT: ow.model,
            ModelTrack.FRONTIER: fr.model,
            ModelTrack.TIERED_HYBRID: f"{ow.model} -> {fr.model}",
        },
    )
    report = runner.run(cases=cases, executor=pack.evaluate_case, max_workers=4)
    return {"report": report.model_dump()}
