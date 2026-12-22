"""Deterministic Retail refund math, returns-fraud scoring, and HITL governance."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def compute_retail_bundle(payload: dict[str, Any]) -> dict[str, Any]:
    order_val = Decimal(str(max(0.0, float(payload.get("order_value_usd", 0.0))))).quantize(
        Decimal("0.01")
    )
    fee = Decimal(str(max(0.0, float(payload.get("restocking_fee_usd", 0.0))))).quantize(
        Decimal("0.01")
    )
    net_refund = max(Decimal("0.00"), order_val - fee).quantize(Decimal("0.01"))
    returns_90d = int(payload.get("returns_90d", 0))
    age_days = int(payload.get("account_age_days", 365))
    lower = str(payload.get("narrative", "")).lower()

    fraud_score = 0.05
    if returns_90d >= 5:
        fraud_score += 0.40
    elif returns_90d >= 3:
        fraud_score += 0.20
    if age_days <= 30:
        fraud_score += 0.25
    if any(k in lower for k in ("wardrobing", "empty-box", "empty box", "weight mismatch")):
        fraud_score += 0.30
    fraud_score = round(min(1.0, fraud_score), 2)

    return {
        "order_value_usd": str(order_val),
        "restocking_fee_usd": str(fee),
        "net_refund_usd": str(net_refund),
        "returns_fraud_score": fraud_score,
        "requires_hitl_floor": (
            net_refund >= Decimal("250.00")
            or fraud_score >= 0.65
            or "chargeback" in lower
        ),
    }
