"""Operational REST and Server-Sent Events (SSE) routes for Banking Dispute Handler."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import uuid
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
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
from adlc_core.harness import CheckpointStore, SQLiteCheckpointStore
from adlc_core.router import ThreeTrackRouter
from adlc_core.router.providers import build_providers_from_env
from adlc_core.rsi import GovernedRSIEngine, RSIConfig
from adlc_core.schemas import BenchmarkReport, ExecutionMode, GraphEvent, ModelTrack
from packs.banking.db.ledger import (
    append_audit_log,
    record_hitl_rejection,
    verify_audit_chain,
)
from packs.banking.db.models import (
    Account,
    AuditLog,
    Customer,
    DisputeCase,
    ProvisionalCredit,
    Transaction,
)
from packs.banking.pack import BankingDomainPack, load_golden_set, load_sdd_artifacts

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/banking", tags=["banking-dispute-handler"])

_BENCHMARK_OUTPUT_PATH = Path("outputs/benchmarks/banking.json")
_ACTIONABLE_HITL_STATUSES = frozenset({"pending_hitl", "interrupted_hitl", "open", "investigating"})


class CreateDisputeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(min_length=1, max_length=32)
    transaction_id: str | None = Field(default=None, max_length=32)
    channel: Literal["web_portal", "phone_transcript", "cfpb_portal"] = "web_portal"
    narrative: str = Field(min_length=5, max_length=4000)
    disputed_amount_usd: Decimal = Field(
        default=Decimal("0.00"), ge=Decimal("0.00"), le=Decimal("1000000.00")
    )
    access_device_stolen: bool = False
    discovered_at: date | None = None
    statement_transmitted_at: date | None = None


class HITLDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approved: bool
    reviewer: str = Field(min_length=2, max_length=80)
    review_note: str = Field(default="", max_length=1000)
    override_amount_usd: Decimal | None = Field(
        default=None, gt=Decimal("0.00"), le=Decimal("1000000.00")
    )
    idempotency_key: str | None = Field(default=None, min_length=4, max_length=120)
    mode: Literal["mock", "live"] = "mock"


class BenchmarkRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["mock", "live"] = "mock"
    limit: int = Field(default=25, ge=5, le=100)
    include_rsi: bool = True
    export_to_portfolio: bool = False


def get_session_factory(request: Request) -> sessionmaker[Session]:
    factory: sessionmaker[Session] = request.app.state.db_session_factory
    return factory


def get_checkpoint_store(request: Request) -> CheckpointStore:
    store: CheckpointStore = request.app.state.checkpoint_store
    return store


SessionFactoryDep = Annotated[sessionmaker[Session], Depends(get_session_factory)]
CheckpointStoreDep = Annotated[CheckpointStore, Depends(get_checkpoint_store)]
TrackQuery = Annotated[ModelTrack, Query()]
ModeQuery = Annotated[Literal["mock", "live"], Query()]


def _build_banking_pack(
    *,
    mode: str,
    checkpoint_store: CheckpointStore,
    db_session_factory: sessionmaker[Session],
    enable_llm_checker: bool = False,
) -> BankingDomainPack:
    ow, fr = build_providers_from_env(mode=mode)
    model_router = ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
    return BankingDomainPack(
        router=model_router,
        checkpoint_store=checkpoint_store,
        db_session_factory=db_session_factory,
        enable_llm_checker=enable_llm_checker,
    )


def _safe_json_loads(raw: str | None) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _sla_days_remaining(due_date: date | None) -> int | None:
    if due_date is None:
        return None
    return (due_date - datetime.now(UTC).date()).days


def _serialize_dispute_summary(
    dispute: DisputeCase, account: Account, customer: Customer
) -> dict[str, Any]:
    return {
        "id": dispute.id,
        "case_number": dispute.case_number,
        "account_id": account.id,
        "account_last4": account.account_number_last4,
        "account_balance_usd": str(Decimal(account.balance_usd).quantize(Decimal("0.01"))),
        "account_status": account.status,
        "customer_id": customer.id,
        "customer_name": customer.full_name,
        "customer_segment": customer.segment,
        "channel": dispute.channel,
        "category": dispute.category,
        "risk_tier": dispute.risk_tier,
        "status": dispute.status,
        "confidence": dispute.confidence,
        "disputed_amount_usd": str(Decimal(dispute.disputed_amount_usd).quantize(Decimal("0.01"))),
        "provisional_credit_due_at": (
            dispute.provisional_credit_due_at.isoformat()
            if dispute.provisional_credit_due_at
            else None
        ),
        "final_resolution_due_at": (
            dispute.final_resolution_due_at.isoformat() if dispute.final_resolution_due_at else None
        ),
        "sla_days_remaining": _sla_days_remaining(dispute.provisional_credit_due_at),
        "narrative_preview": dispute.raw_narrative_redacted[:160],
        "thread_id": dispute.thread_id,
        "updated_at": dispute.updated_at.isoformat(),
    }


def _sse_frame(event_type: str, data: dict[str, Any]) -> str:
    return f"event: {event_type}\ndata: {json.dumps(data, default=str)}\n\n"


def _persist_run_outcome(
    session_factory: sessionmaker[Session],
    *,
    dispute_id: str,
    thread_id: str,
    state: dict[str, Any],
    trace_dict: dict[str, Any],
) -> None:
    """Persists the result of a 6-stage agent execution onto DisputeCase + hash-chained AuditLog."""
    with session_factory() as session, session.begin():
        dispute = session.get(DisputeCase, dispute_id)
        if dispute is None:
            return
        before_status = dispute.status
        run_status = str(state.get("status", "open"))
        if state.get("blocked"):
            dispute.status = "blocked_security"
            dispute.risk_tier = "TIER_2"
            dispute.category = "blocked_security_event"
        elif run_status == "interrupted_hitl":
            dispute.status = "pending_hitl"
        elif run_status == "completed":
            dispute.status = "resolved"

        triage = state.get("triage_output") or {}
        if triage:
            dispute.category = triage.get("category") or dispute.category
            dispute.confidence = float(triage["confidence"]) if "confidence" in triage else None
            dispute.risk_tier = state.get("effective_risk_tier") or triage.get("risk_tier")
            dispute.producer_output_json = json.dumps(triage, default=str)

        if state.get("checker_verdict"):
            dispute.checker_verdict_json = json.dumps(state["checker_verdict"], default=str)
        if state.get("consumer_notice"):
            dispute.consumer_notice_text = str(state["consumer_notice"])
        if state.get("retrieved_clauses"):
            dispute.retrieved_clauses_json = json.dumps(state["retrieved_clauses"], default=str)

        stat = state.get("statutory_calc")
        if stat:
            dispute.statutory_calc_json = json.dumps(stat, default=str)
            deadlines = stat.get("deadlines") or {}
            liability = stat.get("liability") or {}
            if deadlines.get("provisional_credit_due_date"):
                dispute.provisional_credit_due_at = date.fromisoformat(
                    deadlines["provisional_credit_due_date"]
                )
            if deadlines.get("final_resolution_due_date"):
                dispute.final_resolution_due_at = date.fromisoformat(
                    deadlines["final_resolution_due_date"]
                )
            if liability.get("consumer_liability_cap_usd") is not None:
                dispute.statutory_liability_cap_usd = Decimal(
                    str(liability["consumer_liability_cap_usd"])
                ).quantize(Decimal("0.01"))

        dispute.last_trace_json = json.dumps(trace_dict, default=str)
        dispute.thread_id = thread_id

        append_audit_log(
            session,
            dispute_id=dispute.id,
            actor_type="agent",
            actor_id="agent:banking-dispute-triage-v2",
            action=(
                "security_gateway_blocked"
                if state.get("blocked")
                else (
                    "hitl_interrupt_paused"
                    if run_status == "interrupted_hitl"
                    else "agent_investigation_completed"
                )
            ),
            risk_tier=dispute.risk_tier or "TIER_0",
            before={"status": before_status},
            after={
                "status": dispute.status,
                "category": dispute.category,
                "risk_tier": dispute.risk_tier,
                "thread_id": thread_id,
                "pii_entity_count": len(state.get("pii_redaction", {}).get("entities", [])),
                "checker_approved": (state.get("checker_verdict") or {}).get("approved"),
            },
            trace_id=trace_dict.get("trace_id"),
        )


@router.get("/summary")
def get_summary(
    session_factory: SessionFactoryDep,
) -> dict[str, Any]:
    with session_factory() as session:
        total_disputes = int(session.execute(select(func.count(DisputeCase.id))).scalar_one() or 0)
        open_disputes = int(
            session.execute(
                select(func.count(DisputeCase.id)).where(
                    DisputeCase.status.in_(["open", "investigating", "pending_hitl"])
                )
            ).scalar_one()
            or 0
        )
        pending_hitl = int(
            session.execute(
                select(func.count(DisputeCase.id)).where(DisputeCase.status == "pending_hitl")
            ).scalar_one()
            or 0
        )
        blocked_security = int(
            session.execute(
                select(func.count(DisputeCase.id)).where(DisputeCase.status == "blocked_security")
            ).scalar_one()
            or 0
        )
        today = datetime.now(UTC).date()
        due_soon_cutoff = date.fromordinal(today.toordinal() + 5)
        sla_at_risk = int(
            session.execute(
                select(func.count(DisputeCase.id)).where(
                    DisputeCase.status.in_(["open", "investigating", "pending_hitl"]),
                    DisputeCase.provisional_credit_due_at.is_not(None),
                    DisputeCase.provisional_credit_due_at <= due_soon_cutoff,
                )
            ).scalar_one()
            or 0
        )
        total_credits = session.execute(
            select(func.coalesce(func.sum(ProvisionalCredit.amount_usd), Decimal("0.00")))
        ).scalar_one()
        audit_valid, audit_count, audit_error = verify_audit_chain(session)

    return {
        "total_disputes": total_disputes,
        "open_disputes": open_disputes,
        "pending_hitl": pending_hitl,
        "blocked_security": blocked_security,
        "sla_at_risk": sla_at_risk,
        "total_provisional_credits_usd": str(Decimal(total_credits).quantize(Decimal("0.01"))),
        "audit_chain_valid": audit_valid,
        "audit_entry_count": audit_count,
        "audit_error": audit_error,
        "pii_leakage_rate_pct": 0.0,
    }


@router.get("/accounts")
def list_accounts(
    session_factory: SessionFactoryDep,
) -> dict[str, Any]:
    with session_factory() as session:
        rows = session.execute(
            select(Account, Customer)
            .join(Customer, Account.customer_id == Customer.id)
            .order_by(Account.id)
        ).all()
        account_ids = [account.id for account, _ in rows]
        txns_by_account: dict[str, list[Transaction]] = {aid: [] for aid in account_ids}
        if account_ids:
            all_txns = (
                session.execute(
                    select(Transaction)
                    .where(Transaction.account_id.in_(account_ids))
                    .order_by(Transaction.account_id, desc(Transaction.posted_at))
                )
                .scalars()
                .all()
            )
            for txn in all_txns:
                bucket = txns_by_account[txn.account_id]
                if len(bucket) < 10:
                    bucket.append(txn)

        accounts = []
        for account, customer in rows:
            txns = txns_by_account[account.id]
            accounts.append(
                {
                    "id": account.id,
                    "customer_id": customer.id,
                    "customer_name": customer.full_name,
                    "account_number_last4": account.account_number_last4,
                    "product_type": account.product_type,
                    "opened_at": account.opened_at.isoformat(),
                    "balance_usd": str(Decimal(account.balance_usd).quantize(Decimal("0.01"))),
                    "status": account.status,
                    "recent_transactions": [
                        {
                            "id": t.id,
                            "posted_at": t.posted_at.isoformat(),
                            "amount_usd": str(Decimal(t.amount_usd).quantize(Decimal("0.01"))),
                            "merchant_name": t.merchant_name,
                            "channel": t.channel,
                            "status": t.status,
                        }
                        for t in txns
                    ],
                }
            )
    return {"accounts": accounts}


@router.get("/accounts/{account_id}/ledger")
def get_account_ledger(
    account_id: str,
    session_factory: SessionFactoryDep,
) -> dict[str, Any]:
    with session_factory() as session:
        account = session.get(Account, account_id)
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        customer = session.get(Customer, account.customer_id)
        txns = (
            session.execute(
                select(Transaction)
                .where(Transaction.account_id == account.id)
                .order_by(desc(Transaction.posted_at))
            )
            .scalars()
            .all()
        )
        credits = (
            session.execute(
                select(ProvisionalCredit)
                .where(ProvisionalCredit.account_id == account.id)
                .order_by(desc(ProvisionalCredit.approved_at))
            )
            .scalars()
            .all()
        )

    return {
        "account": {
            "id": account.id,
            "customer_id": account.customer_id,
            "customer_name": customer.full_name if customer else "Unknown",
            "account_number_last4": account.account_number_last4,
            "product_type": account.product_type,
            "opened_at": account.opened_at.isoformat(),
            "balance_usd": str(Decimal(account.balance_usd).quantize(Decimal("0.01"))),
            "status": account.status,
        },
        "transactions": [
            {
                "id": t.id,
                "posted_at": t.posted_at.isoformat(),
                "amount_usd": str(Decimal(t.amount_usd).quantize(Decimal("0.01"))),
                "merchant_name": t.merchant_name,
                "channel": t.channel,
                "card_present": t.card_present,
                "is_foreign": t.is_foreign,
                "is_recurring": t.is_recurring,
                "status": t.status,
            }
            for t in txns
        ],
        "provisional_credits": [
            {
                "id": c.id,
                "dispute_id": c.dispute_id,
                "amount_usd": str(Decimal(c.amount_usd).quantize(Decimal("0.01"))),
                "ledger_entry_ref": c.ledger_entry_ref,
                "approved_by": c.approved_by,
                "approved_at": c.approved_at.isoformat(),
                "status": c.status,
            }
            for c in credits
        ],
    }


@router.get("/disputes")
def list_disputes(
    session_factory: SessionFactoryDep,
    status: str | None = Query(default=None),
    risk_tier: str | None = Query(default=None),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
) -> dict[str, Any]:
    with session_factory() as session:
        stmt = (
            select(DisputeCase, Account, Customer)
            .join(Account, DisputeCase.account_id == Account.id)
            .join(Customer, Account.customer_id == Customer.id)
            .order_by(desc(DisputeCase.updated_at), DisputeCase.id)
        )
        if status:
            stmt = stmt.where(DisputeCase.status == status)
        if risk_tier:
            stmt = stmt.where(DisputeCase.risk_tier == risk_tier)
        if category:
            stmt = stmt.where(DisputeCase.category == category)
        if search:
            like_q = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    DisputeCase.case_number.ilike(like_q),
                    DisputeCase.id.ilike(like_q),
                    DisputeCase.raw_narrative_redacted.ilike(like_q),
                    Customer.full_name.ilike(like_q),
                )
            )
        rows = session.execute(stmt).all()
        items = [_serialize_dispute_summary(d, a, c) for d, a, c in rows]
    return {"disputes": items, "total": len(items)}


@router.post("/disputes", status_code=201)
def create_dispute(
    req: CreateDisputeRequest,
    session_factory: SessionFactoryDep,
) -> dict[str, Any]:
    redactor = PIIRedactor()
    redacted = redactor.redact(req.narrative)

    with session_factory() as session, session.begin():
        account = session.get(Account, req.account_id)
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        if req.transaction_id is not None:
            txn = session.get(Transaction, req.transaction_id)
            if txn is None or txn.account_id != account.id:
                raise HTTPException(
                    status_code=400, detail="Transaction does not belong to account"
                )

        dispute_id = f"DSP-{uuid.uuid4().hex[:8].upper()}"
        case_number = f"CFPB-2026-{uuid.uuid4().hex[:6].upper()}"
        amount = req.disputed_amount_usd.quantize(Decimal("0.01"))
        if amount == Decimal("0.00") and req.transaction_id is not None:
            txn_obj = session.get(Transaction, req.transaction_id)
            if txn_obj is not None:
                amount = Decimal(txn_obj.amount_usd).quantize(Decimal("0.01"))

        dispute = DisputeCase(
            id=dispute_id,
            case_number=case_number,
            account_id=account.id,
            transaction_id=req.transaction_id,
            channel=req.channel,
            raw_narrative_redacted=redacted.redacted_text,
            status="open",
            disputed_amount_usd=amount,
            access_device_stolen=req.access_device_stolen,
            discovered_at=req.discovered_at,
            statement_transmitted_at=req.statement_transmitted_at,
        )
        session.add(dispute)
        session.flush()
        customer = session.get(Customer, account.customer_id)
        append_audit_log(
            session,
            dispute_id=dispute.id,
            actor_type="human",
            actor_id="intake_portal",
            action="dispute_created",
            risk_tier="TIER_0",
            after={
                "case_number": case_number,
                "account_id": account.id,
                "disputed_amount_usd": str(amount),
                "pii_redacted_count": len(redacted.entities),
            },
        )
        summary = _serialize_dispute_summary(
            dispute,
            account,
            customer
            or Customer(id="unknown", full_name="Unknown", email_masked="***", segment="retail"),
        )
    return {"dispute": summary, "pii_redacted_count": len(redacted.entities)}


@router.get("/disputes/{dispute_id}")
def get_dispute_dossier(
    dispute_id: str,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
) -> dict[str, Any]:
    with session_factory() as session:
        dispute = session.get(DisputeCase, dispute_id)
        if dispute is None:
            raise HTTPException(status_code=404, detail="Dispute not found")
        account = session.get(Account, dispute.account_id)
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        customer = session.get(Customer, account.customer_id)
        txns = (
            session.execute(
                select(Transaction)
                .where(Transaction.account_id == account.id)
                .order_by(desc(Transaction.posted_at))
                .limit(15)
            )
            .scalars()
            .all()
        )
        credits = (
            session.execute(
                select(ProvisionalCredit)
                .where(ProvisionalCredit.dispute_id == dispute.id)
                .order_by(desc(ProvisionalCredit.approved_at))
            )
            .scalars()
            .all()
        )
        audit_rows = (
            session.execute(
                select(AuditLog)
                .where(AuditLog.dispute_id == dispute.id)
                .order_by(desc(AuditLog.id))
                .limit(50)
            )
            .scalars()
            .all()
        )

    ckpt = checkpoint_store.load_checkpoint(dispute.thread_id) if dispute.thread_id else None
    checkpoint_status = str(ckpt["status"]) if ckpt else None
    failed_node = str(ckpt["current_node"]) if ckpt and ckpt.get("status") == "failed" else None

    return {
        "dispute": {
            "id": dispute.id,
            "case_number": dispute.case_number,
            "channel": dispute.channel,
            "raw_narrative_redacted": dispute.raw_narrative_redacted,
            "category": dispute.category,
            "risk_tier": dispute.risk_tier,
            "status": dispute.status,
            "confidence": dispute.confidence,
            "disputed_amount_usd": str(
                Decimal(dispute.disputed_amount_usd).quantize(Decimal("0.01"))
            ),
            "access_device_stolen": dispute.access_device_stolen,
            "discovered_at": dispute.discovered_at.isoformat() if dispute.discovered_at else None,
            "statement_transmitted_at": (
                dispute.statement_transmitted_at.isoformat()
                if dispute.statement_transmitted_at
                else None
            ),
            "statutory_liability_cap_usd": (
                str(Decimal(dispute.statutory_liability_cap_usd).quantize(Decimal("0.01")))
                if dispute.statutory_liability_cap_usd is not None
                else None
            ),
            "provisional_credit_due_at": (
                dispute.provisional_credit_due_at.isoformat()
                if dispute.provisional_credit_due_at
                else None
            ),
            "final_resolution_due_at": (
                dispute.final_resolution_due_at.isoformat()
                if dispute.final_resolution_due_at
                else None
            ),
            "sla_days_remaining": _sla_days_remaining(dispute.provisional_credit_due_at),
            "thread_id": dispute.thread_id,
            "created_at": dispute.created_at.isoformat(),
            "updated_at": dispute.updated_at.isoformat(),
        },
        "customer": {
            "id": customer.id if customer else "unknown",
            "full_name": customer.full_name if customer else "Unknown",
            "email_masked": customer.email_masked if customer else "***",
            "segment": customer.segment if customer else "retail",
            "kyc_verified": bool(customer.kyc_verified) if customer else False,
        },
        "account": {
            "id": account.id,
            "account_number_last4": account.account_number_last4,
            "product_type": account.product_type,
            "opened_at": account.opened_at.isoformat(),
            "balance_usd": str(Decimal(account.balance_usd).quantize(Decimal("0.01"))),
            "status": account.status,
        },
        "matched_transaction_id": dispute.transaction_id,
        "ledger_transactions": [
            {
                "id": t.id,
                "posted_at": t.posted_at.isoformat(),
                "amount_usd": str(Decimal(t.amount_usd).quantize(Decimal("0.01"))),
                "merchant_name": t.merchant_name,
                "channel": t.channel,
                "card_present": t.card_present,
                "is_foreign": t.is_foreign,
                "is_recurring": t.is_recurring,
                "status": t.status,
            }
            for t in txns
        ],
        "provisional_credits": [
            {
                "id": c.id,
                "amount_usd": str(Decimal(c.amount_usd).quantize(Decimal("0.01"))),
                "ledger_entry_ref": c.ledger_entry_ref,
                "approved_by": c.approved_by,
                "review_note": c.review_note,
                "approved_at": c.approved_at.isoformat(),
                "status": c.status,
            }
            for c in credits
        ],
        "retrieved_clauses": _safe_json_loads(dispute.retrieved_clauses_json) or [],
        "statutory_calc": _safe_json_loads(dispute.statutory_calc_json),
        "producer_output": _safe_json_loads(dispute.producer_output_json),
        "checker_verdict": _safe_json_loads(dispute.checker_verdict_json),
        "consumer_notice_text": dispute.consumer_notice_text,
        "last_trace": _safe_json_loads(dispute.last_trace_json),
        "audit_trail": [
            {
                "id": row.id,
                "actor_type": row.actor_type,
                "actor_id": row.actor_id,
                "action": row.action,
                "risk_tier": row.risk_tier,
                "before": _safe_json_loads(row.before_json),
                "after": _safe_json_loads(row.after_json),
                "trace_id": row.trace_id,
                "entry_hash": row.entry_hash,
                "created_at": row.created_at.isoformat(),
            }
            for row in audit_rows
        ],
        "checkpoint_status": checkpoint_status,
        "failed_node": failed_node,
    }


@router.get("/disputes/{dispute_id}/stream")
async def stream_dispute_investigation(
    dispute_id: str,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
    track: TrackQuery = ModelTrack.TIERED_HYBRID,
    mode: ModeQuery = "mock",
) -> StreamingResponse:
    """Streams live 6-stage agent execution events over Server-Sent Events (SSE)."""
    with session_factory() as session:
        dispute = session.get(DisputeCase, dispute_id)
        if dispute is None:
            raise HTTPException(status_code=404, detail="Dispute not found")
        payload = {
            "dispute_id": dispute.id,
            "account_id": dispute.account_id,
            "transaction_id": dispute.transaction_id,
            "channel": dispute.channel,
            "product": "Checking or savings account",
            "narrative": dispute.raw_narrative_redacted,
            "disputed_amount_usd": str(
                Decimal(dispute.disputed_amount_usd).quantize(Decimal("0.01"))
            ),
            "access_device_stolen": dispute.access_device_stolen,
            "discovered_at": dispute.discovered_at.isoformat() if dispute.discovered_at else None,
            "statement_transmitted_at": (
                dispute.statement_transmitted_at.isoformat()
                if dispute.statement_transmitted_at
                else None
            ),
        }
        case_number = dispute.case_number

    queue: asyncio.Queue[GraphEvent | None] = asyncio.Queue()
    loop = asyncio.get_running_loop()
    thread_id = f"banking-{dispute_id}-{uuid.uuid4().hex[:6]}"

    def _on_event(event: GraphEvent) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, event)

    def _worker() -> None:
        try:
            pack = _build_banking_pack(
                mode=mode,
                checkpoint_store=checkpoint_store,
                db_session_factory=session_factory,
                enable_llm_checker=(mode == "live"),
            )
            state, trace = pack.run_case(
                case_id=case_number,
                input_payload=payload,
                track=track,
                thread_id=thread_id,
                on_event=_on_event,
            )
            _persist_run_outcome(
                session_factory,
                dispute_id=dispute_id,
                thread_id=trace.thread_id,
                state=state,
                trace_dict=trace.model_dump(),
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
            logger.exception("SSE investigation failed for dispute %s", dispute_id)
            failed_ckpt = checkpoint_store.load_checkpoint(thread_id)
            failed_node_name = (
                str(failed_ckpt["current_node"])
                if failed_ckpt and failed_ckpt.get("status") == "failed"
                else None
            )
            if failed_node_name:
                with session_factory() as session, session.begin():
                    dispute_row = session.get(DisputeCase, dispute_id)
                    if dispute_row is not None:
                        dispute_row.thread_id = thread_id
            loop.call_soon_threadsafe(
                queue.put_nowait,
                GraphEvent(
                    event_type="run_error",
                    thread_id=thread_id,
                    node_name=failed_node_name,
                    payload={
                        "error_type": type(exc).__name__,
                        "message": "Investigation failed; you can resume from the last checkpoint.",
                        "failed_node": failed_node_name,
                    },
                ),
            )
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    worker = threading.Thread(target=_worker, name=f"sse-{dispute_id}", daemon=True)
    worker.start()

    async def _event_gen() -> AsyncIterator[str]:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield _sse_frame(item.event_type, item.model_dump(mode="json"))

    return StreamingResponse(
        _event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/disputes/{dispute_id}/resume")
async def resume_dispute_investigation(
    dispute_id: str,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
    track: TrackQuery = ModelTrack.TIERED_HYBRID,
    mode: ModeQuery = "mock",
) -> StreamingResponse:
    """Resumes a failed dispute investigation from its last saved checkpoint node over SSE."""
    with session_factory() as session:
        dispute = session.get(DisputeCase, dispute_id)
        if dispute is None:
            raise HTTPException(status_code=404, detail="Dispute not found")
        thread_id = dispute.thread_id

    if not thread_id:
        raise HTTPException(status_code=409, detail="No checkpoint exists for this dispute")

    ckpt = checkpoint_store.load_checkpoint(thread_id)
    if not ckpt:
        raise HTTPException(status_code=409, detail="Checkpoint not found for this dispute thread")
    if ckpt.get("status") != "failed":
        raise HTTPException(
            status_code=409,
            detail=f"Dispute checkpoint is '{ckpt.get('status')}', not 'failed'",
        )

    queue: asyncio.Queue[GraphEvent | None] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def _on_event(event: GraphEvent) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, event)

    def _worker() -> None:
        try:
            pack = _build_banking_pack(
                mode=mode,
                checkpoint_store=checkpoint_store,
                db_session_factory=session_factory,
                enable_llm_checker=(mode == "live"),
            )
            state, trace = pack.resume_failed_run(
                thread_id=thread_id,
                track=track,
                on_event=_on_event,
            )
            _persist_run_outcome(
                session_factory,
                dispute_id=dispute_id,
                thread_id=trace.thread_id,
                state=state,
                trace_dict=trace.model_dump(),
            )
            loop.call_soon_threadsafe(
                queue.put_nowait,
                GraphEvent(
                    event_type="run_completed",
                    thread_id=trace.thread_id,
                    payload={
                        "persisted": True,
                        "resumed": True,
                        "status": state.get("status"),
                        "blocked": bool(state.get("blocked", False)),
                        "trace_id": trace.trace_id,
                    },
                ),
            )
        except Exception as exc:
            logger.exception("SSE resume failed for dispute %s (thread %s)", dispute_id, thread_id)
            failed_ckpt = checkpoint_store.load_checkpoint(thread_id)
            failed_node_name = (
                str(failed_ckpt["current_node"])
                if failed_ckpt and failed_ckpt.get("status") == "failed"
                else None
            )
            loop.call_soon_threadsafe(
                queue.put_nowait,
                GraphEvent(
                    event_type="run_error",
                    thread_id=thread_id,
                    node_name=failed_node_name,
                    payload={
                        "error_type": type(exc).__name__,
                        "message": "Resume failed; you can retry from the last checkpoint.",
                        "failed_node": failed_node_name,
                    },
                ),
            )
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    worker = threading.Thread(target=_worker, name=f"sse-resume-{dispute_id}", daemon=True)
    worker.start()

    async def _event_gen() -> AsyncIterator[str]:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield _sse_frame(item.event_type, item.model_dump(mode="json"))

    return StreamingResponse(
        _event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/disputes/{dispute_id}/hitl")
def resolve_dispute_hitl(
    dispute_id: str,
    req: HITLDecisionRequest,
    session_factory: SessionFactoryDep,
    checkpoint_store: CheckpointStoreDep,
) -> dict[str, Any]:
    idem_key = req.idempotency_key or f"hitl-{dispute_id}-{'approve' if req.approved else 'reject'}"

    with session_factory() as session:
        existing_credit = session.execute(
            select(ProvisionalCredit).where(ProvisionalCredit.idempotency_key == idem_key)
        ).scalar_one_or_none()
        if existing_credit is not None and req.approved:
            account = session.get(Account, existing_credit.account_id)
            dispute = session.get(DisputeCase, dispute_id)
            return {
                "status": dispute.status if dispute else "approved_credited",
                "idempotent_replay": True,
                "ledger_entry_ref": existing_credit.ledger_entry_ref,
                "credited_amount_usd": str(
                    Decimal(existing_credit.amount_usd).quantize(Decimal("0.01"))
                ),
                "account_balance_usd": (
                    str(Decimal(account.balance_usd).quantize(Decimal("0.01"))) if account else None
                ),
            }

        dispute = session.get(DisputeCase, dispute_id)
        if dispute is None:
            raise HTTPException(status_code=404, detail="Dispute not found")
        if dispute.status not in _ACTIONABLE_HITL_STATUSES:
            raise HTTPException(
                status_code=409,
                detail=f"Dispute status '{dispute.status}' cannot accept a HITL decision.",
            )
        thread_id = dispute.thread_id
        account_id = dispute.account_id

    if not req.approved:
        with session_factory() as session, session.begin():
            updated_dispute = record_hitl_rejection(
                session,
                dispute_id=dispute_id,
                reviewer=req.reviewer,
                review_note=req.review_note,
            )
            account = session.get(Account, account_id)
        if thread_id and checkpoint_store.load_checkpoint(thread_id) is not None:
            checkpoint_store.resolve_interrupt(
                thread_id=thread_id,
                approved=False,
                reviewer=req.reviewer,
                review_note=req.review_note,
            )
        return {
            "status": updated_dispute.status,
            "idempotent_replay": False,
            "ledger_entry_ref": None,
            "credited_amount_usd": None,
            "account_balance_usd": (
                str(Decimal(account.balance_usd).quantize(Decimal("0.01"))) if account else None
            ),
        }

    if not thread_id or checkpoint_store.load_checkpoint(thread_id) is None:
        raise HTTPException(
            status_code=409,
            detail="No paused workflow checkpoint found; run the agent investigation first.",
        )

    pack = _build_banking_pack(
        mode=req.mode,
        checkpoint_store=checkpoint_store,
        db_session_factory=session_factory,
    )
    try:
        resumed, trace = pack.resume_hitl(
            thread_id=thread_id,
            approved=True,
            reviewer=req.reviewer,
            review_note=req.review_note,
            override_amount_usd=req.override_amount_usd,
            idempotency_key=idem_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    mcp_res = resumed.get("mcp_action_result") or {}
    with session_factory() as session:
        account = session.get(Account, account_id)
        dispute = session.get(DisputeCase, dispute_id)

    return {
        "status": dispute.status if dispute else resumed.get("status"),
        "idempotent_replay": bool(mcp_res.get("idempotent_replay", False)),
        "ledger_entry_ref": mcp_res.get("ledger_tx_id") or mcp_res.get("escalation_id"),
        "credited_amount_usd": (
            str(Decimal(str(mcp_res["amount_usd"])).quantize(Decimal("0.01")))
            if mcp_res.get("amount_usd") is not None
            else None
        ),
        "account_balance_usd": (
            str(Decimal(account.balance_usd).quantize(Decimal("0.01"))) if account else None
        ),
        "trace": trace.model_dump(),
    }


@router.get("/audit")
def list_audit_logs(
    session_factory: SessionFactoryDep,
    dispute_id: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    with session_factory() as session:
        stmt = select(AuditLog).order_by(desc(AuditLog.id)).offset(offset).limit(limit)
        count_stmt = select(func.count(AuditLog.id))
        if dispute_id:
            stmt = stmt.where(AuditLog.dispute_id == dispute_id)
            count_stmt = count_stmt.where(AuditLog.dispute_id == dispute_id)
        if action:
            stmt = stmt.where(AuditLog.action == action)
            count_stmt = count_stmt.where(AuditLog.action == action)
        rows = session.execute(stmt).scalars().all()
        total = int(session.execute(count_stmt).scalar_one() or 0)
        traces_rows = session.execute(
            select(DisputeCase.id, DisputeCase.case_number, DisputeCase.last_trace_json)
            .where(DisputeCase.last_trace_json.is_not(None))
            .order_by(desc(DisputeCase.updated_at))
            .limit(10)
        ).all()

    return {
        "entries": [
            {
                "id": r.id,
                "dispute_id": r.dispute_id,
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
        "total": total,
        "recent_traces": [
            {
                "dispute_id": did,
                "case_number": cnum,
                "trace": _safe_json_loads(tr_json),
            }
            for did, cnum, tr_json in traces_rows
        ],
    }


@router.get("/audit/verify")
def verify_audit_integrity(
    session_factory: SessionFactoryDep,
) -> dict[str, Any]:
    with session_factory() as session:
        valid, checked, error = verify_audit_chain(session)
    return {
        "valid": valid,
        "checked_entries": checked,
        "error": error,
        "verified_at": datetime.now(UTC).isoformat(),
    }


@router.get("/benchmarks/latest")
def get_latest_benchmark() -> dict[str, Any]:
    if not _BENCHMARK_OUTPUT_PATH.exists():
        raise HTTPException(status_code=404, detail="No benchmark report generated yet")
    raw = json.loads(_BENCHMARK_OUTPUT_PATH.read_text(encoding="utf-8"))
    report = BenchmarkReport.model_validate(raw)
    return report.model_dump(mode="json")


@router.post("/benchmarks/run")
def run_benchmark_endpoint(req: BenchmarkRunRequest) -> dict[str, Any]:
    try:
        ow, fr = build_providers_from_env(mode=req.mode)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    model_router = ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
    pack = BankingDomainPack(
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
            r_ow, r_fr = build_providers_from_env(mode=req.mode)
            r = ThreeTrackRouter(
                open_weight_provider=r_ow,
                frontier_provider=r_fr,
                hybrid_confidence_threshold=cfg.hybrid_confidence_threshold,
            )
            p = BankingDomainPack(
                router=r,
                checkpoint_store=SQLiteCheckpointStore(":memory:"),
                retrieval_top_k=cfg.retrieval_top_k,
                distilled_exemplar_count=cfg.distilled_exemplar_count,
            )
            if req.mode == "live" and len(eval_cases) > 1:

                def _run_hybrid(c: Any) -> tuple[Any, Any]:
                    return p.evaluate_case(c, ModelTrack.TIERED_HYBRID)

                with ThreadPoolExecutor(max_workers=min(5, len(eval_cases))) as pool:
                    results = list(pool.map(_run_hybrid, eval_cases))
            else:
                results = [p.evaluate_case(c, ModelTrack.TIERED_HYBRID) for c in eval_cases]
            evals = [ev for ev, _ in results]
            traces = [tr for _, tr in results]
            stack = f"{r_ow.model} -> {r_fr.model} (thr={cfg.hybrid_confidence_threshold}, ex={cfg.distilled_exemplar_count})"
            return evals, traces, stack

        report.rsi_lineage = rsi_engine.run_loop(
            cases=cases,
            evaluate_with_config=_eval_with_cfg,
            max_generations=2,
        )

    export_benchmark_report(
        report=report,
        portfolio_dir=None
        if not req.export_to_portfolio
        else Path("artifacts/benchmarks"),
    )
    return report.model_dump(mode="json")
