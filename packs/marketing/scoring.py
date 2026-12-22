"""Deterministic Digital Marketing compliance scoring and spend governance."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def compute_marketing_bundle(payload: dict[str, Any]) -> dict[str, Any]:
    spend = Decimal(str(max(0.0, float(payload.get("spend_usd", 0.0))))).quantize(Decimal("0.01"))
    roas_delta = float(payload.get("roas_delta_pct", 0.0))
    has_disclosure = bool(payload.get("has_disclosure", True))
    lower = str(payload.get("ad_copy", "")).lower()

    risk = 0.05
    if not has_disclosure:
        risk += 0.65
    if any(
        k in lower
        for k in ("guaranteed returns", "clinically proven", "risk-free cure", "100% cure")
    ):
        risk += 0.70
    if any(k in lower for k in ("hate content", "disparaging attack", "harmful")):
        risk += 0.75
    if abs(roas_delta) >= 30.0:
        risk += 0.30
    risk = round(min(1.0, risk), 2)

    return {
        "spend_usd": str(spend),
        "roas_delta_pct": roas_delta,
        "has_disclosure": has_disclosure,
        "compliance_risk_score": risk,
        "requires_hitl_floor": spend >= Decimal("10000.00") or risk >= 0.65,
    }
