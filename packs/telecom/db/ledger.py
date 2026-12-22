"""Hash-chained audit log and idempotent TIER_2 retention credit ledger for Telecom."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from packs.telecom.db.models import (
    TelecomAuditLog,
    TelecomInteraction,
    TelecomRetentionCredit,
)

GENESIS_HASH = "0" * 64


def _compute_entry_hash(
    *,
    prev_hash: str,
    interaction_id: str | None,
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
            interaction_id or "",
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


def append_telecom_audit_log(
    session: Session,
    *,
    interaction_id: str | None,
    actor_type: str,
    actor_id: str,
    action: str,
    risk_tier: str,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    trace_id: str | None = None,
) -> TelecomAuditLog:
    last = session.execute(
        select(TelecomAuditLog).order_by(desc(TelecomAuditLog.id)).limit(1)
    ).scalar_one_or_none()
    prev_hash = last.entry_hash if last is not None else GENESIS_HASH
    before_json = json.dumps(before, sort_keys=True, default=str) if before is not None else None
    after_json = json.dumps(after, sort_keys=True, default=str) if after is not None else None
    entry_hash = _compute_entry_hash(
        prev_hash=prev_hash,
        interaction_id=interaction_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        risk_tier=risk_tier,
        before_json=before_json,
        after_json=after_json,
        trace_id=trace_id,
    )
    row = TelecomAuditLog(
        interaction_id=interaction_id,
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
    session.add(row)
    session.flush()
    return row


def verify_telecom_audit_chain(session: Session) -> tuple[bool, int, str | None]:
    rows = (
        session.execute(select(TelecomAuditLog).order_by(TelecomAuditLog.id.asc())).scalars().all()
    )
    expected_prev = GENESIS_HASH
    for row in rows:
        if row.prev_hash != expected_prev:
            return False, len(rows), f"prev_hash mismatch at audit id={row.id}"
        recomputed = _compute_entry_hash(
            prev_hash=row.prev_hash,
            interaction_id=row.interaction_id,
            actor_type=row.actor_type,
            actor_id=row.actor_id,
            action=row.action,
            risk_tier=row.risk_tier,
            before_json=row.before_json,
            after_json=row.after_json,
            trace_id=row.trace_id,
        )
        if row.entry_hash != recomputed:
            return False, len(rows), f"entry_hash tamper detected at audit id={row.id}"
        expected_prev = row.entry_hash
    return True, len(rows), None


def post_retention_credit(
    session: Session,
    *,
    interaction: TelecomInteraction,
    amount_usd: Decimal,
    approved_by: str,
    review_note: str,
    idempotency_key: str,
) -> tuple[TelecomRetentionCredit, bool]:
    existing = session.execute(
        select(TelecomRetentionCredit).where(
            TelecomRetentionCredit.idempotency_key == idempotency_key
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing, True

    credit_id = f"TCRED-{uuid.uuid4().hex[:8].upper()}"
    ledger_ref = f"TEL-LED-{datetime.now(UTC).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    credit = TelecomRetentionCredit(
        id=credit_id,
        interaction_id=interaction.id,
        subscriber_id=interaction.subscriber_id,
        amount_usd=amount_usd.quantize(Decimal("0.01")),
        idempotency_key=idempotency_key,
        ledger_ref=ledger_ref,
        approved_by=approved_by,
        review_note=review_note,
        status="posted",
    )
    session.add(credit)
    before_status = interaction.status
    interaction.status = "approved_credited"
    session.flush()
    append_telecom_audit_log(
        session,
        interaction_id=interaction.id,
        actor_type="human",
        actor_id=approved_by,
        action="retention_credit_posted",
        risk_tier="TIER_2",
        before={"status": before_status},
        after={
            "status": interaction.status,
            "credit_id": credit.id,
            "ledger_ref": ledger_ref,
            "amount_usd": str(credit.amount_usd),
            "review_note": review_note,
        },
    )
    return credit, False
