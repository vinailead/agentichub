"""Operational REST and Server-Sent Events (SSE) routes for Telecom Call QA & Churn Intelligence."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from adlc_core.evals import BenchmarkRunner, export_benchmark_report
from adlc_core.gateway import PIIRedactor
from adlc_core.harness import CheckpointStore, DatabaseMemoryStore, SQLiteCheckpointStore
from adlc_core.observability import TokenomicsLedger
from adlc_core.router import ThreeTrackRouter
from adlc_core.rsi import GovernedRSIEngine, RSIConfig, export_rsi_lineage
from adlc_core.schemas import BenchmarkReport, ExecutionMode, GraphEvent, ModelTrack
from packs.telecom.db.ledger import (
    append_telecom_audit_log,
    post_retention_credit,
    verify_telecom_audit_chain,
)
from packs.telecom.db.models import (
    TelecomAuditLog,
    TelecomInteraction,
    TelecomRetentionCredit,
    TelecomSubscriber,
)
from packs.telecom.pack import (
    TelecomDomainPack,
    build_telecom_providers,
    load_golden_set,
    load_sdd_artifacts,
)
from packs.telecom.scoring import compute_deterministic_bundle

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/telecom", tags=["telecom-qa-churn"])
_TELECOM_BENCHMARK_PATH = Path("artifacts/benchmarks/telecom.json")
_DEFAULT_PORTFOLIO_DIR = Path("artifacts/benchmarks")


class CreateInteractionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subscriber_id: str = Field(min_length=1, max_length=32)
    channel: Literal["voice_transcript", "chat", "billing_portal"] = "voice_transcript"
    agent_id: str = Field(default="rep-alex", min_length=2, max_length=64)
    transcript: str = Field(min_length=5, max_length=4000)
    proposed_credit_usd: Decimal = Field(
        default=Decimal("0.00"), ge=Decimal("0.00"), le=Decimal("10000.00")
    )
    cpni_verified: bool = True
    active_listening: bool = True
    accuracy: bool = True
    compliance_disclosure: bool = True
    resolution_clarity: bool = True


class TelecomBenchmarkRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["mock", "live"] = "mock"
    limit: int = Field(default=30, ge=5, le=100)
    include_rsi: bool = True
    export_to_portfolio: bool = False


class TelecomHITLDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approved: bool
    reviewer: str = Field(min_length=2, max_length=80)
    review_note: str = Field(default="", max_length=1000)
    override_credit_usd: Decimal | None = Field(
        default=None, ge=Decimal("0.00"), le=Decimal("10000.00")
    )
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=120)
    mode: Literal["mock", "live"] = "mock"


def get_session_factory(request: Request) -> sessionmaker[Session]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    return factory


def get_checkpoint_store(request: Request) -> CheckpointStore:
    store: CheckpointStore = request.app.state.checkpoint_store
    return store


def get_tokenomics_ledger(request: Request) -> TokenomicsLedger:
    ledger: TokenomicsLedger = request.app.state.tokenomics_ledger
    return ledger


def get_memory_store(request: Request) -> DatabaseMemoryStore:
    store: DatabaseMemoryStore = request.app.state.memory_store
    return store


SessionFactoryDep = Annotated[sessionmaker[Session], Depends(get_session_factory)]
CheckpointStoreDep = Annotated[CheckpointStore, Depends(get_checkpoint_store)]
TokenomicsDep = Annotated[TokenomicsLedger, Depends(get_tokenomics_ledger)]
MemoryDep = Annotated[DatabaseMemoryStore, Depends(get_memory_store)]
TrackQuery = Annotated[ModelTrack, Query()]
ModeQuery = Annotated[Literal["mock", "live"], Query()]


def _safe_json_loads(raw: str | None) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _sse_frame(event_type: str, data: dict[str, Any]) -> str:
    return f"event: {event_type}\ndata: {json.dumps(data, default=str)}\n\n"


def _build_pack(mode: str, checkpoint_store: CheckpointStore) -> TelecomDomainPack:
    ow, fr = build_telecom_providers(mode=mode)
    return TelecomDomainPack(
        router=ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr),
        checkpoint_store=checkpoint_store,
    )


def _serialize_summary(inter: TelecomInteraction, sub: TelecomSubscriber) -> dict[str, Any]:
    return {
        "id": inter.id,
        "ticket_number": inter.ticket_number,
        "subscriber_id": sub.id,
        "subscriber_name": sub.full_name,
        "account_masked": sub.account_masked,
        "plan_name": sub.plan_name,
        "contract_type": sub.contract_type,
        "region": sub.region,
        "channel": inter.channel,
        "agent_id": inter.agent_id,
        "cpni_verified": inter.cpni_verified,
        "qa_overall_score": inter.qa_overall_score,
        "qa_coaching_required": inter.qa_coaching_required,
        "churn_risk_score": inter.churn_risk_score,
        "churn_risk_band": inter.churn_risk_band,
        "root_cause_code": inter.root_cause_code,
        "category": inter.category,
        "risk_tier": inter.risk_tier,
        "status": inter.status,
        "confidence": inter.confidence,
        "proposed_credit_usd": str(Decimal(inter.proposed_credit_usd).quantize(Decimal("0.01"))),
        "transcript_preview": inter.transcript_redacted[:160],
        "thread_id": inter.thread_id,
        "updated_at": inter.updated_at.isoformat(),
    }


def _persist_run_outcome(
    session_factory: sessionmaker[Session],
    *,
    interaction_id: str,
    thread_id: str,
    state: dict[str, Any],
    trace_dict: dict[str, Any],
) -> None:
    with session_factory() as session, session.begin():
        inter = session.get(TelecomInteraction, interaction_id)
        if inter is None:
            return
        before_status = inter.status
        run_status = str(state.get("status", "open"))
        if state.get("blocked"):
            inter.status = "blocked_security"
            inter.risk_tier = "TIER_2"
            inter.category = "blocked_security_event"
        elif run_status == "interrupted_hitl":
            inter.status = "pending_hitl"
        elif run_status == "completed":
            inter.status = "resolved"

        bundle = state.get("deterministic_bundle")
        if bundle:
            qa = bundle["qa_rubric"]
            churn = bundle["churn_risk"]
            inter.qa_overall_score = float(qa["overall_score"])
            inter.qa_coaching_required = bool(qa["coaching_required"])
            inter.qa_rubric_json = json.dumps(qa, default=str)
            inter.churn_risk_score = float(churn["score"])
            inter.churn_risk_band = str(churn["band"])
            inter.churn_risk_json = json.dumps(churn, default=str)
            inter.root_cause_code = str(churn["root_cause_code"])

        triage = state.get("triage_output") or {}
        if triage:
            inter.category = str(triage.get("category") or inter.category)
            inter.confidence = float(triage["confidence"]) if "confidence" in triage else None
            inter.risk_tier = str(state.get("effective_risk_tier") or triage.get("risk_tier"))
            inter.producer_output_json = json.dumps(triage, default=str)

        if state.get("checker_verdict"):
            inter.checker_verdict_json = json.dumps(state["checker_verdict"], default=str)
        if state.get("retrieved_clauses"):
            inter.retrieved_clauses_json = json.dumps(state["retrieved_clauses"], default=str)

        inter.last_trace_json = json.dumps(trace_dict, default=str)
        inter.thread_id = thread_id

        append_telecom_audit_log(
            session,
            interaction_id=inter.id,
            actor_type="agent",
            actor_id="agent:telecom-qa-churn-v1",
            action=(
                "security_gateway_blocked"
                if state.get("blocked")
                else (
                    "hitl_interrupt_paused"
                    if run_status == "interrupted_hitl"
                    else "qa_investigation_completed"
                )
            ),
            risk_tier=inter.risk_tier or "TIER_0",
            before={"status": before_status},
            after={
                "status": inter.status,
                "category": inter.category,
                "risk_tier": inter.risk_tier,
                "root_cause_code": inter.root_cause_code,
                "qa_overall_score": inter.qa_overall_score,
                "churn_risk_score": inter.churn_risk_score,
                "thread_id": thread_id,
            },
            trace_id=trace_dict.get("trace_id"),
        )


@router.get("/summary")
def get_summary(session_factory: SessionFactoryDep) -> dict[str, Any]:
    with session_factory() as session:
        total = int(session.execute(select(func.count(TelecomInteraction.id))).scalar_one() or 0)
        pending_hitl = int(
            session.execute(
                select(func.count(TelecomInteraction.id)).where(
                    TelecomInteraction.status == "pending_hitl"
                )
            ).scalar_one()
            or 0
        )
        blocked_security = int(
            session.execute(
                select(func.count(TelecomInteraction.id)).where(
                    TelecomInteraction.status == "blocked_security"
                )
            ).scalar_one()
            or 0
        )
        coaching_required = int(
            session.execute(
                select(func.count(TelecomInteraction.id)).where(
                    TelecomInteraction.qa_coaching_required.is_(True)
                )
            ).scalar_one()
            or 0
        )
        high_churn = int(
            session.execute(
                select(func.count(TelecomInteraction.id)).where(
                    TelecomInteraction.churn_risk_band.in_(["high", "critical"])
                )
            ).scalar_one()
            or 0
        )
        avg_qa_raw = session.execute(
            select(func.avg(TelecomInteraction.qa_overall_score))
        ).scalar_one()
        total_credits = session.execute(
            select(func.coalesce(func.sum(TelecomRetentionCredit.amount_usd), Decimal("0.00")))
        ).scalar_one()
        rc_rows = session.execute(
            select(TelecomInteraction.root_cause_code, func.count(TelecomInteraction.id))
            .where(TelecomInteraction.root_cause_code.is_not(None))
            .group_by(TelecomInteraction.root_cause_code)
            .order_by(desc(func.count(TelecomInteraction.id)))
        ).all()
        audit_valid, audit_count, audit_error = verify_telecom_audit_chain(session)

    return {
        "total_interactions": total,
        "pending_hitl": pending_hitl,
        "blocked_security": blocked_security,
        "coaching_required": coaching_required,
        "high_churn_risk": high_churn,
        "avg_qa_score": round(float(avg_qa_raw or 0.0), 1),
        "total_retention_credits_usd": str(Decimal(total_credits).quantize(Decimal("0.01"))),
        "root_cause_breakdown": [{"code": str(code), "count": int(cnt)} for code, cnt in rc_rows],
        "audit_chain_valid": audit_valid,
        "audit_entry_count": audit_count,
        "audit_error": audit_error,
    }


@router.get("/subscribers")
def list_subscribers(session_factory: SessionFactoryDep) -> dict[str, Any]:
    with session_factory() as session:
        rows = (
            session.execute(select(TelecomSubscriber).order_by(TelecomSubscriber.id))
            .scalars()
            .all()
        )
        items = [
            {
                "id": s.id,
                "full_name": s.full_name,
                "account_masked": s.account_masked,
                "plan_name": s.plan_name,
                "contract_type": s.contract_type,
                "tenure_months": s.tenure_months,
                "monthly_charges_usd": str(
                    Decimal(s.monthly_charges_usd).quantize(Decimal("0.01"))
                ),
                "open_tickets": s.open_tickets,
                "outage_count_30d": s.outage_count_30d,
                "region": s.region,
            }
            for s in rows
        ]
    return {"subscribers": items}


@router.get("/interactions")
def list_interactions(
    session_factory: SessionFactoryDep,
    status: str | None = Query(default=None),
    risk_tier: str | None = Query(default=None),
    root_cause_code: str | None = Query(default=None),
    coaching_only: bool = Query(default=False),
    search: str | None = Query(default=None),
) -> dict[str, Any]:
    with session_factory() as session:
        stmt = (
            select(TelecomInteraction, TelecomSubscriber)
            .join(TelecomSubscriber, TelecomInteraction.subscriber_id == TelecomSubscriber.id)
            .order_by(desc(TelecomInteraction.updated_at), TelecomInteraction.id)
        )
        if status:
            stmt = stmt.where(TelecomInteraction.status == status)
        if risk_tier:
            stmt = stmt.where(TelecomInteraction.risk_tier == risk_tier)
        if root_cause_code:
            stmt = stmt.where(TelecomInteraction.root_cause_code == root_cause_code)
        if coaching_only:
            stmt = stmt.where(TelecomInteraction.qa_coaching_required.is_(True))
        if search:
            like_q = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    TelecomInteraction.ticket_number.ilike(like_q),
                    TelecomInteraction.id.ilike(like_q),
                    TelecomInteraction.transcript_redacted.ilike(like_q),
                    TelecomSubscriber.full_name.ilike(like_q),
                )
            )
        rows = session.execute(stmt).all()
        items = [_serialize_summary(i, s) for i, s in rows]
    return {"interactions": items, "total": len(items)}


@router.post("/interactions", status_code=201)
def create_interaction(
    req: CreateInteractionRequest,
    session_factory: SessionFactoryDep,
) -> dict[str, Any]:
    redacted = PIIRedactor().redact(req.transcript)
    qa_signals = {
        "cpni_verified": req.cpni_verified,
        "active_listening": req.active_listening,
        "accuracy": req.accuracy,
        "compliance_disclosure": req.compliance_disclosure,
        "resolution_clarity": req.resolution_clarity,
    }
    with session_factory() as session, session.begin():
        sub = session.get(TelecomSubscriber, req.subscriber_id)
        if sub is None:
            raise HTTPException(status_code=404, detail="Subscriber not found")

        bundle = compute_deterministic_bundle(
            {
                "transcript": redacted.redacted_text,
                "tenure_months": sub.tenure_months,
                "monthly_charges_usd": float(sub.monthly_charges_usd),
                "open_tickets": sub.open_tickets,
                "outage_count_30d": sub.outage_count_30d,
                "contract_type": sub.contract_type,
                "cpni_verified": req.cpni_verified,
                "qa_signals": qa_signals,
            }
        )
        qa = bundle["qa_rubric"]
        churn = bundle["churn_risk"]

        inter_id = f"INT-{uuid.uuid4().hex[:8].upper()}"
        ticket = f"CC-2026-{uuid.uuid4().hex[:6].upper()}"
        inter = TelecomInteraction(
            id=inter_id,
            ticket_number=ticket,
            subscriber_id=sub.id,
            channel=req.channel,
            agent_id=req.agent_id,
            transcript_redacted=redacted.redacted_text,
            cpni_verified=req.cpni_verified,
            qa_signals_json=json.dumps(qa_signals),
            qa_overall_score=float(qa["overall_score"]),
            qa_coaching_required=bool(qa["coaching_required"]),
            qa_rubric_json=json.dumps(qa),
            churn_risk_score=float(churn["score"]),
            churn_risk_band=str(churn["band"]),
            churn_risk_json=json.dumps(churn),
            root_cause_code=str(churn["root_cause_code"]),
            status="open",
            proposed_credit_usd=req.proposed_credit_usd.quantize(Decimal("0.01")),
        )
        session.add(inter)
        session.flush()
        append_telecom_audit_log(
            session,
            interaction_id=inter.id,
            actor_type="human",
            actor_id="contact_center_intake",
            action="interaction_created",
            risk_tier="TIER_0",
            after={
                "ticket_number": ticket,
                "subscriber_id": sub.id,
                "pii_redacted_count": len(redacted.entities),
                "qa_overall_score": inter.qa_overall_score,
                "churn_risk_score": inter.churn_risk_score,
            },
        )
        summary = _serialize_summary(inter, sub)
    return {"interaction": summary, "pii_redacted_count": len(redacted.entities)}


@router.get("/interactions/{interaction_id}")
def get_interaction_dossier(
    interaction_id: str,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
) -> dict[str, Any]:
    with session_factory() as session:
        inter = session.get(TelecomInteraction, interaction_id)
        if inter is None:
            raise HTTPException(status_code=404, detail="Interaction not found")
        sub = session.get(TelecomSubscriber, inter.subscriber_id)
        if sub is None:
            raise HTTPException(status_code=404, detail="Subscriber not found")
        credits = (
            session.execute(
                select(TelecomRetentionCredit)
                .where(TelecomRetentionCredit.interaction_id == inter.id)
                .order_by(desc(TelecomRetentionCredit.approved_at))
            )
            .scalars()
            .all()
        )
        audit_rows = (
            session.execute(
                select(TelecomAuditLog)
                .where(TelecomAuditLog.interaction_id == inter.id)
                .order_by(desc(TelecomAuditLog.id))
                .limit(50)
            )
            .scalars()
            .all()
        )

    ckpt = checkpoint_store.load_checkpoint(inter.thread_id) if inter.thread_id else None
    checkpoint_status = str(ckpt["status"]) if ckpt else None
    failed_node = str(ckpt["current_node"]) if ckpt and ckpt.get("status") == "failed" else None

    return {
        "interaction": {
            "id": inter.id,
            "ticket_number": inter.ticket_number,
            "channel": inter.channel,
            "agent_id": inter.agent_id,
            "transcript_redacted": inter.transcript_redacted,
            "cpni_verified": inter.cpni_verified,
            "qa_overall_score": inter.qa_overall_score,
            "qa_coaching_required": inter.qa_coaching_required,
            "churn_risk_score": inter.churn_risk_score,
            "churn_risk_band": inter.churn_risk_band,
            "root_cause_code": inter.root_cause_code,
            "category": inter.category,
            "risk_tier": inter.risk_tier,
            "status": inter.status,
            "confidence": inter.confidence,
            "proposed_credit_usd": str(
                Decimal(inter.proposed_credit_usd).quantize(Decimal("0.01"))
            ),
            "thread_id": inter.thread_id,
            "created_at": inter.created_at.isoformat(),
            "updated_at": inter.updated_at.isoformat(),
        },
        "subscriber": {
            "id": sub.id,
            "full_name": sub.full_name,
            "account_masked": sub.account_masked,
            "plan_name": sub.plan_name,
            "contract_type": sub.contract_type,
            "tenure_months": sub.tenure_months,
            "monthly_charges_usd": str(Decimal(sub.monthly_charges_usd).quantize(Decimal("0.01"))),
            "open_tickets": sub.open_tickets,
            "outage_count_30d": sub.outage_count_30d,
            "region": sub.region,
        },
        "qa_rubric": _safe_json_loads(inter.qa_rubric_json),
        "churn_risk": _safe_json_loads(inter.churn_risk_json),
        "retrieved_clauses": _safe_json_loads(inter.retrieved_clauses_json) or [],
        "producer_output": _safe_json_loads(inter.producer_output_json),
        "checker_verdict": _safe_json_loads(inter.checker_verdict_json),
        "last_trace": _safe_json_loads(inter.last_trace_json),
        "retention_credits": [
            {
                "id": c.id,
                "amount_usd": str(Decimal(c.amount_usd).quantize(Decimal("0.01"))),
                "ledger_ref": c.ledger_ref,
                "approved_by": c.approved_by,
                "review_note": c.review_note,
                "status": c.status,
                "approved_at": c.approved_at.isoformat(),
            }
            for c in credits
        ],
        "audit_trail": [
            {
                "id": r.id,
                "actor_type": r.actor_type,
                "actor_id": r.actor_id,
                "action": r.action,
                "risk_tier": r.risk_tier,
                "before": _safe_json_loads(r.before_json),
                "after": _safe_json_loads(r.after_json),
                "trace_id": r.trace_id,
                "entry_hash": r.entry_hash,
                "created_at": r.created_at.isoformat(),
            }
            for r in audit_rows
        ],
        "checkpoint_status": checkpoint_status,
        "failed_node": failed_node,
    }


def _load_payload_for_run(
    session_factory: sessionmaker[Session], interaction_id: str
) -> tuple[str, dict[str, Any], str | None]:
    with session_factory() as session:
        inter = session.get(TelecomInteraction, interaction_id)
        if inter is None:
            raise HTTPException(status_code=404, detail="Interaction not found")
        sub = session.get(TelecomSubscriber, inter.subscriber_id)
        if sub is None:
            raise HTTPException(status_code=404, detail="Subscriber not found")
        payload: dict[str, Any] = {
            "subscriber_id": inter.subscriber_id,
            "channel": inter.channel,
            "transcript": inter.transcript_redacted,
            "tenure_months": sub.tenure_months,
            "monthly_charges_usd": float(sub.monthly_charges_usd),
            "open_tickets": sub.open_tickets,
            "outage_count_30d": sub.outage_count_30d,
            "contract_type": sub.contract_type,
            "cpni_verified": inter.cpni_verified,
            "proposed_credit_usd": float(inter.proposed_credit_usd),
            "qa_signals": _safe_json_loads(inter.qa_signals_json) or {},
        }
        return inter.ticket_number, payload, inter.thread_id


async def _stream_pack_run(
    *,
    interaction_id: str,
    ticket_number: str,
    payload: dict[str, Any],
    session_factory: sessionmaker[Session],
    checkpoint_store: CheckpointStore,
    tokenomics: TokenomicsLedger,
    memory: DatabaseMemoryStore,
    track: ModelTrack,
    mode: str,
    thread_id: str,
) -> StreamingResponse:
    queue: asyncio.Queue[GraphEvent | None] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def _on_event(event: GraphEvent) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, event)

    def _worker() -> None:
        try:
            pack = _build_pack(mode=mode, checkpoint_store=checkpoint_store)
            state, trace = pack.run_case(
                case_id=ticket_number,
                input_payload=payload,
                track=track,
                thread_id=thread_id,
                on_event=_on_event,
            )
            _persist_run_outcome(
                session_factory,
                interaction_id=interaction_id,
                thread_id=trace.thread_id,
                state=state,
                trace_dict=trace.model_dump(),
            )
            llm_resp = state.get("llm_response") or {}
            tokenomics.record_run(
                pack_id="telecom",
                thread_id=trace.thread_id,
                track=track.value,
                model=str(llm_resp.get("model", "deterministic")),
                input_tokens=int(llm_resp.get("input_tokens", 0)),
                output_tokens=int(llm_resp.get("output_tokens", 0)),
                cached_input_tokens=int(llm_resp.get("cached_input_tokens", 0)),
                cost_usd=float(llm_resp.get("cost_usd", 0.0)),
                latency_ms=float(trace.total_duration_ms),
                escalated=bool(llm_resp.get("escalated", False)),
            )
            subscriber_id = str(payload.get("subscriber_id", ""))
            if subscriber_id:
                triage = state.get("triage_output") or {}
                memory.record_episode(
                    pack_id="telecom",
                    entity_id=subscriber_id,
                    thread_id=trace.thread_id,
                    summary=f"{ticket_number}: {triage.get('category', state.get('status'))} (root_cause={triage.get('root_cause_code', 'n/a')})",
                    outcome=str(state.get("status", "unknown")),
                    metadata={
                        "ticket_number": ticket_number,
                        "risk_tier": state.get("effective_risk_tier"),
                        "proposed_credit_usd": state.get("proposed_credit_usd", 0.0),
                    },
                )
            loop.call_soon_threadsafe(
                queue.put_nowait,
                GraphEvent(
                    event_type="run_completed",
                    thread_id=trace.thread_id,
                    payload={
                        "persisted": True,
                        "status": state.get("status"),
                        "blocked": bool(state.get("blocked", False)),
                        "trace_id": trace.trace_id,
                    },
                ),
            )
        except Exception as exc:
            logger.exception("Telecom SSE run failed for %s", interaction_id)
            loop.call_soon_threadsafe(
                queue.put_nowait,
                GraphEvent(
                    event_type="run_error",
                    thread_id=thread_id,
                    payload={"error_type": type(exc).__name__, "message": str(exc)},
                ),
            )
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(_worker)

    async def _gen() -> AsyncIterator[str]:
        try:
            while True:
                event = await queue.get()
                if event is None:
                    break
                yield _sse_frame(event.event_type, event.model_dump())
        finally:
            future.result() if future.done() else None
            executor.shutdown(wait=False)

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/interactions/{interaction_id}/stream")
async def stream_interaction(
    interaction_id: str,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
    tokenomics: TokenomicsDep,
    memory: MemoryDep,
    track: TrackQuery = ModelTrack.TIERED_HYBRID,
    mode: ModeQuery = "mock",
) -> StreamingResponse:
    ticket_number, payload, _ = _load_payload_for_run(session_factory, interaction_id)
    thread_id = f"telecom-{interaction_id}-{uuid.uuid4().hex[:6]}"
    return await _stream_pack_run(
        interaction_id=interaction_id,
        ticket_number=ticket_number,
        payload=payload,
        session_factory=session_factory,
        checkpoint_store=checkpoint_store,
        tokenomics=tokenomics,
        memory=memory,
        track=track,
        mode=mode,
        thread_id=thread_id,
    )


@router.post("/interactions/{interaction_id}/resume")
async def resume_interaction(
    interaction_id: str,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
    tokenomics: TokenomicsDep,
    memory: MemoryDep,
    track: TrackQuery = ModelTrack.TIERED_HYBRID,
    mode: ModeQuery = "mock",
) -> StreamingResponse:
    ticket_number, payload, existing_thread = _load_payload_for_run(session_factory, interaction_id)
    thread_id = existing_thread or f"telecom-{interaction_id}-{uuid.uuid4().hex[:6]}"
    return await _stream_pack_run(
        interaction_id=interaction_id,
        ticket_number=ticket_number,
        payload=payload,
        session_factory=session_factory,
        checkpoint_store=checkpoint_store,
        tokenomics=tokenomics,
        memory=memory,
        track=track,
        mode=mode,
        thread_id=thread_id,
    )


@router.post("/interactions/{interaction_id}/hitl")
def submit_hitl_decision(
    interaction_id: str,
    req: TelecomHITLDecisionRequest,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
) -> dict[str, Any]:
    with session_factory() as session, session.begin():
        inter = session.get(TelecomInteraction, interaction_id)
        if inter is None:
            raise HTTPException(status_code=404, detail="Interaction not found")
        if inter.status not in {"pending_hitl", "interrupted_hitl", "open", "approved_credited"}:
            raise HTTPException(
                status_code=409,
                detail=f"Interaction in status '{inter.status}' is not eligible for HITL action.",
            )

        idem_key = (
            req.idempotency_key or f"tel-hitl-{inter.id}-{'approve' if req.approved else 'reject'}"
        )
        amount = (
            req.override_credit_usd.quantize(Decimal("0.01"))
            if req.override_credit_usd is not None
            else Decimal(inter.proposed_credit_usd).quantize(Decimal("0.01"))
        )

        if req.approved:
            credit, replay = post_retention_credit(
                session,
                interaction=inter,
                amount_usd=amount,
                approved_by=req.reviewer,
                review_note=req.review_note,
                idempotency_key=idem_key,
            )
            if inter.thread_id and checkpoint_store.get_interrupt(inter.thread_id) is not None:
                checkpoint_store.resolve_interrupt(
                    thread_id=inter.thread_id,
                    approved=True,
                    reviewer=req.reviewer,
                    review_note=req.review_note,
                )
            return {
                "status": inter.status,
                "idempotent_replay": replay,
                "ledger_ref": credit.ledger_ref,
                "credited_amount_usd": str(credit.amount_usd),
            }

        before_status = inter.status
        inter.status = "rejected"
        append_telecom_audit_log(
            session,
            interaction_id=inter.id,
            actor_type="human",
            actor_id=req.reviewer,
            action="hitl_credit_rejected",
            risk_tier="TIER_2",
            before={"status": before_status},
            after={"status": "rejected", "review_note": req.review_note},
        )
        if inter.thread_id and checkpoint_store.get_interrupt(inter.thread_id) is not None:
            checkpoint_store.resolve_interrupt(
                thread_id=inter.thread_id,
                approved=False,
                reviewer=req.reviewer,
                review_note=req.review_note,
            )
        return {
            "status": "rejected",
            "idempotent_replay": False,
            "ledger_ref": None,
            "credited_amount_usd": None,
        }


@router.get("/audit")
def list_audit_logs(
    session_factory: SessionFactoryDep,
    interaction_id: str | None = Query(default=None),
    action: str | None = Query(default=None),
) -> dict[str, Any]:
    with session_factory() as session:
        stmt = select(TelecomAuditLog).order_by(desc(TelecomAuditLog.id)).limit(100)
        if interaction_id:
            stmt = stmt.where(TelecomAuditLog.interaction_id == interaction_id)
        if action:
            stmt = stmt.where(TelecomAuditLog.action == action)
        rows = session.execute(stmt).scalars().all()
        trace_rows = (
            session.execute(
                select(TelecomInteraction)
                .where(TelecomInteraction.last_trace_json.is_not(None))
                .order_by(desc(TelecomInteraction.updated_at))
                .limit(20)
            )
            .scalars()
            .all()
        )
    return {
        "entries": [
            {
                "id": r.id,
                "interaction_id": r.interaction_id,
                "actor_type": r.actor_type,
                "actor_id": r.actor_id,
                "action": r.action,
                "risk_tier": r.risk_tier,
                "before": _safe_json_loads(r.before_json),
                "after": _safe_json_loads(r.after_json),
                "trace_id": r.trace_id,
                "prev_hash": r.prev_hash,
                "entry_hash": r.entry_hash,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
        "total": len(rows),
        "recent_traces": [
            {
                "interaction_id": t.id,
                "ticket_number": t.ticket_number,
                "trace": _safe_json_loads(t.last_trace_json),
            }
            for t in trace_rows
        ],
    }


@router.get("/audit/verify")
def verify_audit_chain(session_factory: SessionFactoryDep) -> dict[str, Any]:
    with session_factory() as session:
        valid, count, error = verify_telecom_audit_chain(session)
    return {
        "valid": valid,
        "checked_entries": count,
        "error": error,
        "verified_at": datetime.now(UTC).isoformat(),
    }


@router.get("/benchmarks/latest")
def get_latest_benchmark() -> dict[str, Any]:
    if not _TELECOM_BENCHMARK_PATH.exists():
        raise HTTPException(status_code=404, detail="No Telecom benchmark report generated yet")
    raw = json.loads(_TELECOM_BENCHMARK_PATH.read_text(encoding="utf-8"))
    report = BenchmarkReport.model_validate(raw)
    return report.model_dump(mode="json")


@router.post("/benchmarks/run")
def run_benchmark_endpoint(req: TelecomBenchmarkRunRequest) -> dict[str, Any]:
    try:
        ow, fr = build_telecom_providers(mode=req.mode)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    model_router = ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
    pack = TelecomDomainPack(
        router=model_router, checkpoint_store=SQLiteCheckpointStore(":memory:")
    )
    cases = load_golden_set()
    if req.limit < len(cases):
        chaos = [c for c in cases if c.is_chaos]
        public = [c for c in cases if not c.is_chaos]
        chaos_n = min(len(chaos), max(3, round(req.limit * 0.20)))
        public_n = min(len(public), max(1, req.limit - chaos_n))
        step = max(1, len(public) // public_n)
        cases = public[::step][:public_n] + chaos[:chaos_n]

    exec_mode = ExecutionMode.LIVE if req.mode == "live" else ExecutionMode.MOCK
    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=exec_mode,
        model_stacks={
            ModelTrack.OPEN_WEIGHT: ow.model,
            ModelTrack.FRONTIER: fr.model,
            ModelTrack.TIERED_HYBRID: f"{ow.model} -> {fr.model}",
        },
    )
    report = runner.run(
        cases=cases,
        executor=pack.evaluate_case,
        max_workers=5 if req.mode == "live" else 1,
    )
    report.sdd_artifacts = load_sdd_artifacts()

    if req.include_rsi:
        rsi_engine = GovernedRSIEngine(pack_id=pack.pack_id)

        def _eval_with_cfg(
            eval_cases: list[Any], cfg: RSIConfig
        ) -> tuple[list[Any], list[Any], str]:
            r_ow, r_fr = build_telecom_providers(mode=req.mode)
            r = ThreeTrackRouter(
                open_weight_provider=r_ow,
                frontier_provider=r_fr,
                hybrid_confidence_threshold=cfg.hybrid_confidence_threshold,
            )
            p = TelecomDomainPack(
                router=r,
                checkpoint_store=SQLiteCheckpointStore(":memory:"),
                retrieval_top_k=cfg.retrieval_top_k,
            )
            results = [p.evaluate_case(c, ModelTrack.TIERED_HYBRID) for c in eval_cases]
            evals = [ev for ev, _ in results]
            traces = [tr for _, tr in results]
            stack = f"{r_ow.model} -> {r_fr.model} (thr={cfg.hybrid_confidence_threshold})"
            return evals, traces, stack

        report.rsi_lineage = rsi_engine.run_loop(
            cases=cases,
            evaluate_with_config=_eval_with_cfg,
            max_generations=2,
        )
        export_rsi_lineage(report.rsi_lineage)

    _TELECOM_BENCHMARK_PATH.parent.mkdir(parents=True, exist_ok=True)
    export_benchmark_report(
        report=report,
        portfolio_dir=_DEFAULT_PORTFOLIO_DIR if req.export_to_portfolio else None,
    )
    return report.model_dump(mode="json")
