"""Atomic financial ledger operations and tamper-evident hash-chained audit logging."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from packs.banking.db.models import Account, AuditLog, DisputeCase, ProvisionalCredit, Transaction

GENESIS_HASH = "0" * 64
MAX_PROVISIONAL_CREDIT_USD = Decimal("1000000.00")


def _compute_entry_hash(
    *,
    prev_hash: str,
    dispute_id: str | None,
    actor_type: str,
    actor_id: str,
    action: str,
    risk_tier: str,
    before_json: str | None,
    after_json: str | None,
    trace_id: str | None,
    created_at_iso: str,
) -> str:
    payload = json.dumps(
        {
            "prev_hash": prev_hash,
            "dispute_id": dispute_id,
            "actor_type": actor_type,
            "actor_id": actor_id,
            "action": action,
            "risk_tier": risk_tier,
            "before_json": before_json,
            "after_json": after_json,
            "trace_id": trace_id,
            "created_at": created_at_iso,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_audit_log(
    session: Session,
    *,
    dispute_id: str | None,
    actor_type: str,
    actor_id: str,
    action: str,
    risk_tier: str,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    trace_id: str | None = None,
) -> AuditLog:
    """Appends an immutable SHA-256 hash-chained record to the compliance audit log."""
    prev_row = session.execute(
        select(AuditLog.entry_hash).order_by(AuditLog.id.desc()).limit(1)
    ).scalar_one_or_none()
    prev_hash = prev_row if prev_row is not None else GENESIS_HASH

    now = datetime.now(UTC)
    now_iso = now.isoformat()
    before_json = json.dumps(before, sort_keys=True, default=str) if before is not None else None
    after_json = json.dumps(after, sort_keys=True, default=str) if after is not None else None

    entry_hash = _compute_entry_hash(
        prev_hash=prev_hash,
        dispute_id=dispute_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        risk_tier=risk_tier,
        before_json=before_json,
        after_json=after_json,
        trace_id=trace_id,
        created_at_iso=now_iso,
    )
    entry = AuditLog(
        dispute_id=dispute_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        risk_tier=risk_tier,
        before_json=before_json,
        after_json=after_json,
        trace_id=trace_id,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
        created_at=now,
    )
    session.add(entry)
    session.flush()
    return entry


def verify_audit_chain(session: Session) -> tuple[bool, int, str | None]:
    """Replays the SHA-256 hash chain over all audit rows to detect tampering or deletion."""
    rows = session.execute(select(AuditLog).order_by(AuditLog.id.asc())).scalars().all()
    expected_prev = GENESIS_HASH
    for row in rows:
        created_at = row.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        created_iso = created_at.isoformat()
        if row.prev_hash != expected_prev:
            return (
                False,
                len(rows),
                f"Broken prev_hash link at audit row id={row.id}: expected {expected_prev}, got {row.prev_hash}",
            )
        recomputed = _compute_entry_hash(
            prev_hash=row.prev_hash,
            dispute_id=row.dispute_id,
            actor_type=row.actor_type,
            actor_id=row.actor_id,
            action=row.action,
            risk_tier=row.risk_tier,
            before_json=row.before_json,
            after_json=row.after_json,
            trace_id=row.trace_id,
            created_at_iso=created_iso,
        )
        if row.entry_hash != recomputed:
            return (
                False,
                len(rows),
                f"Hash mismatch at audit row id={row.id}: stored {row.entry_hash}, recomputed {recomputed}",
            )
        expected_prev = row.entry_hash
    return True, len(rows), None


def post_provisional_credit(
    session: Session,
    *,
    dispute_id: str,
    amount_usd: Decimal,
    approved_by: str,
    review_note: str,
    idempotency_key: str,
    trace_id: str | None = None,
) -> tuple[ProvisionalCredit, Decimal, bool]:
    """
    Atomically posts a Reg-E provisional credit and updates Account.balance_usd.
    Returns (credit, account_balance_after, created_new). Duplicate idempotency_key replays safely.
    """
    quantized = amount_usd.quantize(Decimal("0.01"))
    if quantized <= Decimal("0.00"):
        raise ValueError("Provisional credit amount must be greater than $0.00")
    if quantized > MAX_PROVISIONAL_CREDIT_USD:
        raise ValueError(
            f"Provisional credit exceeds hard ceiling of ${MAX_PROVISIONAL_CREDIT_USD}"
        )
    if not idempotency_key.strip():
        raise ValueError("idempotency_key is required for provisional credit postings")

    existing = session.execute(
        select(ProvisionalCredit).where(ProvisionalCredit.idempotency_key == idempotency_key)
    ).scalar_one_or_none()
    if existing is not None:
        acct = session.get(Account, existing.account_id)
        balance = Decimal(acct.balance_usd) if acct is not None else Decimal("0.00")
        return existing, balance, False

    dispute = session.get(DisputeCase, dispute_id)
    if dispute is None:
        raise KeyError(f"Dispute '{dispute_id}' not found")

    account_stmt = select(Account).where(Account.id == dispute.account_id).with_for_update()
    account = session.execute(account_stmt).scalar_one_or_none()
    if account is None:
        raise KeyError(f"Account '{dispute.account_id}' not found")

    before_balance = Decimal(account.balance_usd).quantize(Decimal("0.01"))
    after_balance = (before_balance + quantized).quantize(Decimal("0.01"))
    before_status = dispute.status

    account.balance_usd = after_balance
    dispute.status = "approved_credited"

    if dispute.transaction_id:
        txn = session.get(Transaction, dispute.transaction_id)
        if txn is not None and txn.status == "posted":
            txn.status = "disputed"

    credit = ProvisionalCredit(
        id=f"CRD-{uuid.uuid4().hex[:10].upper()}",
        dispute_id=dispute.id,
        account_id=account.id,
        amount_usd=quantized,
        idempotency_key=idempotency_key,
        ledger_entry_ref=f"PROV-{uuid.uuid4().hex[:10].upper()}",
        approved_by=approved_by,
        review_note=review_note,
        approved_at=datetime.now(UTC),
        status="posted",
    )
    session.add(credit)
    session.flush()

    append_audit_log(
        session,
        dispute_id=dispute.id,
        actor_type="human",
        actor_id=approved_by,
        action="provisional_credit_posted",
        risk_tier="TIER_2",
        before={
            "account_balance_usd": str(before_balance),
            "dispute_status": before_status,
        },
        after={
            "account_balance_usd": str(after_balance),
            "credit_amount_usd": str(quantized),
            "ledger_entry_ref": credit.ledger_entry_ref,
            "idempotency_key": idempotency_key,
            "dispute_status": dispute.status,
            "review_note": review_note,
        },
        trace_id=trace_id,
    )
    return credit, after_balance, True


def record_cfpb_escalation(
    session: Session,
    *,
    dispute_id: str,
    approved_by: str,
    review_note: str,
    idempotency_key: str,
    trace_id: str | None = None,
) -> tuple[str, bool]:
    """Transitions a dispute to escalated_cfpb and records a hash-chained audit entry."""
    dispute = session.get(DisputeCase, dispute_id)
    if dispute is None:
        raise KeyError(f"Dispute '{dispute_id}' not found")
    if dispute.status == "escalated_cfpb":
        return f"CFPB-ESC-{dispute.id}", False

    before_status = dispute.status
    dispute.status = "escalated_cfpb"
    escalation_ref = f"CFPB-ESC-{uuid.uuid4().hex[:8].upper()}"
    append_audit_log(
        session,
        dispute_id=dispute.id,
        actor_type="human",
        actor_id=approved_by,
        action="cfpb_escalation_filed",
        risk_tier="TIER_2",
        before={"dispute_status": before_status},
        after={
            "dispute_status": dispute.status,
            "escalation_ref": escalation_ref,
            "idempotency_key": idempotency_key,
            "review_note": review_note,
        },
        trace_id=trace_id,
    )
    return escalation_ref, True


def record_hitl_rejection(
    session: Session,
    *,
    dispute_id: str,
    reviewer: str,
    review_note: str,
    trace_id: str | None = None,
) -> DisputeCase:
    dispute = session.get(DisputeCase, dispute_id)
    if dispute is None:
        raise KeyError(f"Dispute '{dispute_id}' not found")
    before_status = dispute.status
    dispute.status = "rejected"
    append_audit_log(
        session,
        dispute_id=dispute.id,
        actor_type="human",
        actor_id=reviewer,
        action="hitl_rejected",
        risk_tier=dispute.risk_tier or "TIER_2",
        before={"dispute_status": before_status},
        after={"dispute_status": "rejected", "review_note": review_note},
        trace_id=trace_id,
    )
    return dispute
