"""Idempotent Insurance payout ledger and SHA-256 hash-chained audit trail."""

from __future__ import annotations

import hashlib
import json
import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from packs.insurance.db.models import InsuranceAuditLog, InsuranceClaim, InsurancePayout

GENESIS_HASH = "0" * 64


def _compute_entry_hash(
    *,
    prev_hash: str,
    claim_id: str | None,
    actor_type: str,
    actor_id: str,
    action: str,
    risk_tier: str,
    before_json: str | None,
    after_json: str | None,
    trace_id: str | None,
) -> str:
    payload = "|".join(
        [
            prev_hash,
            claim_id or "",
            actor_type,
            actor_id,
            action,
            risk_tier,
            before_json or "",
            after_json or "",
            trace_id or "",
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_insurance_audit_log(
    session: Session,
    *,
    claim_id: str | None,
    actor_type: str,
    actor_id: str,
    action: str,
    risk_tier: str,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    trace_id: str | None = None,
) -> InsuranceAuditLog:
    last_row = session.execute(
        select(InsuranceAuditLog).order_by(InsuranceAuditLog.id.desc()).limit(1)
    ).scalar_one_or_none()
    prev_hash = last_row.entry_hash if last_row is not None else GENESIS_HASH
    before_json = json.dumps(before, sort_keys=True, default=str) if before is not None else None
    after_json = json.dumps(after, sort_keys=True, default=str) if after is not None else None
    entry_hash = _compute_entry_hash(
        prev_hash=prev_hash,
        claim_id=claim_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        risk_tier=risk_tier,
        before_json=before_json,
        after_json=after_json,
        trace_id=trace_id,
    )
    log = InsuranceAuditLog(
        claim_id=claim_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        risk_tier=risk_tier,
        before_json=before_json,
        after_json=after_json,
        trace_id=trace_id,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
    )
    session.add(log)
    session.flush()
    return log


def verify_insurance_audit_chain(session: Session) -> dict[str, Any]:
    rows = (
        session.execute(select(InsuranceAuditLog).order_by(InsuranceAuditLog.id.asc()))
        .scalars()
        .all()
    )
    expected_prev = GENESIS_HASH
    for row in rows:
        if row.prev_hash != expected_prev:
            return {
                "valid": False,
                "total_entries": len(rows),
                "broken_at_id": row.id,
                "reason": "prev_hash_mismatch",
            }
        recomputed = _compute_entry_hash(
            prev_hash=row.prev_hash,
            claim_id=row.claim_id,
            actor_type=row.actor_type,
            actor_id=row.actor_id,
            action=row.action,
            risk_tier=row.risk_tier,
            before_json=row.before_json,
            after_json=row.after_json,
            trace_id=row.trace_id,
        )
        if row.entry_hash != recomputed:
            return {
                "valid": False,
                "total_entries": len(rows),
                "broken_at_id": row.id,
                "reason": "entry_hash_mismatch",
            }
        expected_prev = row.entry_hash
    return {
        "valid": True,
        "total_entries": len(rows),
        "head_hash": expected_prev,
        "broken_at_id": None,
    }


def post_claim_payout(
    session: Session,
    *,
    claim_id: str,
    amount_usd: Decimal,
    idempotency_key: str,
    approved_by: str,
    review_note: str = "",
) -> tuple[InsurancePayout, bool]:
    """Idempotently records an approved claim payout inside the caller's transaction."""
    existing = session.execute(
        select(InsurancePayout).where(InsurancePayout.idempotency_key == idempotency_key)
    ).scalar_one_or_none()
    if existing is not None:
        return existing, True

    claim = session.get(InsuranceClaim, claim_id)
    if claim is None:
        raise KeyError(f"InsuranceClaim '{claim_id}' not found")

    payout = InsurancePayout(
        id=f"pay-{uuid.uuid4().hex[:12]}",
        claim_id=claim.id,
        policyholder_id=claim.policyholder_id,
        amount_usd=amount_usd.quantize(Decimal("0.01")),
        idempotency_key=idempotency_key,
        ledger_ref=f"INS-LGR-{uuid.uuid4().hex[:10].upper()}",
        approved_by=approved_by,
        review_note=review_note,
        status="disbursed",
    )
    session.add(payout)
    claim.status = "disbursed"
    session.flush()
    append_insurance_audit_log(
        session,
        claim_id=claim.id,
        actor_type="human",
        actor_id=approved_by,
        action="payout_disbursed",
        risk_tier="TIER_2",
        after={
            "payout_id": payout.id,
            "ledger_ref": payout.ledger_ref,
            "amount_usd": str(payout.amount_usd),
            "idempotency_key": idempotency_key,
        },
    )
    return payout, False
