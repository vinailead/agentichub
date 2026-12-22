"""Isolated SQLAlchemy ledger and SHA-256 hash-chained audit trail for the Marketing pack."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import DateTime, Engine, Integer, Numeric, String, Text, desc, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

GENESIS_HASH = "0" * 64


def _utc_now() -> datetime:
    return datetime.now(UTC)


class MarketingBase(DeclarativeBase):
    """Isolated declarative base for Digital Marketing tables."""


class MarketingAuditLog(MarketingBase):
    __tablename__ = "marketing_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    actor_type: Mapped[str] = mapped_column(String(16), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(80), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    risk_tier: Mapped[str] = mapped_column(String(16), nullable=False)
    spend_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    after_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )


def init_marketing_db(engine: Engine) -> None:
    MarketingBase.metadata.create_all(engine)


def _hash_entry(
    prev_hash: str,
    case_id: str | None,
    actor_type: str,
    actor_id: str,
    action: str,
    risk_tier: str,
    after_json: str | None,
    trace_id: str | None,
) -> str:
    payload = "|".join(
        [
            prev_hash,
            case_id or "",
            actor_type,
            actor_id,
            action,
            risk_tier,
            after_json or "",
            trace_id or "",
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_marketing_audit_log(
    session: Session,
    *,
    case_id: str | None,
    actor_type: str,
    actor_id: str,
    action: str,
    risk_tier: str,
    spend_usd: Decimal = Decimal("0.00"),
    after: dict[str, Any] | None = None,
    trace_id: str | None = None,
) -> MarketingAuditLog:
    last = session.execute(
        select(MarketingAuditLog).order_by(MarketingAuditLog.id.desc()).limit(1)
    ).scalar_one_or_none()
    prev_hash = last.entry_hash if last is not None else GENESIS_HASH
    after_json = json.dumps(after, sort_keys=True, default=str) if after is not None else None
    row = MarketingAuditLog(
        case_id=case_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        risk_tier=risk_tier,
        spend_usd=spend_usd.quantize(Decimal("0.01")),
        after_json=after_json,
        trace_id=trace_id,
        prev_hash=prev_hash,
        entry_hash=_hash_entry(
            prev_hash, case_id, actor_type, actor_id, action, risk_tier, after_json, trace_id
        ),
    )
    session.add(row)
    session.flush()
    return row


def list_marketing_audit_logs(session: Session, limit: int = 100) -> list[dict[str, Any]]:
    rows = (
        session.execute(select(MarketingAuditLog).order_by(desc(MarketingAuditLog.id)).limit(limit))
        .scalars()
        .all()
    )
    return [
        {
            "id": r.id,
            "case_id": r.case_id,
            "actor_type": r.actor_type,
            "actor_id": r.actor_id,
            "action": r.action,
            "risk_tier": r.risk_tier,
            "spend_usd": float(r.spend_usd),
            "trace_id": r.trace_id,
            "prev_hash": r.prev_hash,
            "entry_hash": r.entry_hash,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


def verify_marketing_audit_chain(session: Session) -> dict[str, Any]:
    rows = (
        session.execute(select(MarketingAuditLog).order_by(MarketingAuditLog.id.asc()))
        .scalars()
        .all()
    )
    expected_prev = GENESIS_HASH
    for r in rows:
        if r.prev_hash != expected_prev:
            return {"valid": False, "total_entries": len(rows), "broken_at_id": r.id}
        recomputed = _hash_entry(
            r.prev_hash,
            r.case_id,
            r.actor_type,
            r.actor_id,
            r.action,
            r.risk_tier,
            r.after_json,
            r.trace_id,
        )
        if r.entry_hash != recomputed:
            return {"valid": False, "total_entries": len(rows), "broken_at_id": r.id}
        expected_prev = r.entry_hash
    return {
        "valid": True,
        "total_entries": len(rows),
        "head_hash": expected_prev,
        "broken_at_id": None,
    }
