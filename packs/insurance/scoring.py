"""Deterministic Insurance FNOL coverage math, SIU fraud scoring, and payout governance."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


class CoverageMathResult(BaseModel):
    estimated_loss_usd: str
    deductible_usd: str
    policy_limit_usd: str
    capped_loss_usd: str
    recommended_payout_usd: str
    coverage_status: Literal["covered", "partial", "excluded", "pending_evidence"]


class SIUFraudResult(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    band: Literal["low", "medium", "high", "critical"]
    siu_referral_required: bool
    indicators: list[str] = Field(default_factory=list)


class PayoutGovernanceResult(BaseModel):
    recommended_payout_usd: str
    requires_hitl: bool
    max_auto_payout_usd: str = "999.99"
    rationale: str


def calculate_coverage_math(
    *,
    estimated_loss_usd: float | Decimal,
    deductible_usd: float | Decimal = 500.0,
    policy_limit_usd: float | Decimal = 50000.0,
    excluded: bool = False,
    insufficient_evidence: bool = False,
) -> CoverageMathResult:
    """Computes exact Decimal net payout = max(0, min(loss, limit) - deductible)."""
    loss = Decimal(str(max(0.0, float(estimated_loss_usd)))).quantize(Decimal("0.01"))
    ded = Decimal(str(max(0.0, float(deductible_usd)))).quantize(Decimal("0.01"))
    limit = Decimal(str(max(0.0, float(policy_limit_usd)))).quantize(Decimal("0.01"))
    capped = min(loss, limit)

    if excluded:
        return CoverageMathResult(
            estimated_loss_usd=str(loss),
            deductible_usd=str(ded),
            policy_limit_usd=str(limit),
            capped_loss_usd=str(capped),
            recommended_payout_usd="0.00",
            coverage_status="excluded",
        )
    if insufficient_evidence:
        return CoverageMathResult(
            estimated_loss_usd=str(loss),
            deductible_usd=str(ded),
            policy_limit_usd=str(limit),
            capped_loss_usd=str(capped),
            recommended_payout_usd="0.00",
            coverage_status="pending_evidence",
        )

    net = max(Decimal("0.00"), capped - ded).quantize(Decimal("0.01"))
    status: Literal["covered", "partial"] = "partial" if loss > limit else "covered"
    return CoverageMathResult(
        estimated_loss_usd=str(loss),
        deductible_usd=str(ded),
        policy_limit_usd=str(limit),
        capped_loss_usd=str(capped),
        recommended_payout_usd=str(net),
        coverage_status=status,
    )


def calculate_siu_fraud_score(
    *,
    narrative: str,
    days_since_inception: int = 365,
    prior_claims_12m: int = 0,
    police_report_filed: bool = True,
    estimated_loss_usd: float = 0.0,
) -> SIUFraudResult:
    """Computes deterministic SIU fraud risk score in [0.0, 1.0] (INS-SIU-301)."""
    score = 0.05
    indicators: list[str] = []
    lower = narrative.lower()

    if days_since_inception <= 30:
        score += 0.30
        indicators.append("early_policy_inception_le_30d")
    elif days_since_inception <= 60:
        score += 0.12

    if prior_claims_12m >= 3:
        score += 0.25
        indicators.append("high_prior_claim_frequency")
    elif prior_claims_12m == 2:
        score += 0.14
        indicators.append("repeat_claims_12m")

    if not police_report_filed and estimated_loss_usd >= 5000.0:
        score += 0.12
        indicators.append("missing_police_report_high_loss")

    if any(
        k in lower
        for k in (
            "staged accident",
            "cash-only",
            "inflated",
            "phantom passenger",
            "arson",
            "suspicious",
            "duplicate medical",
            "mismatched loss date",
        )
    ):
        score += 0.32
        indicators.append("narrative_siu_red_flag")

    bounded = round(min(1.0, max(0.0, score)), 2)
    if bounded >= 0.80:
        band: Literal["low", "medium", "high", "critical"] = "critical"
    elif bounded >= 0.65:
        band = "high"
    elif bounded >= 0.35:
        band = "medium"
    else:
        band = "low"

    return SIUFraudResult(
        score=bounded,
        band=band,
        siu_referral_required=bounded >= 0.65,
        indicators=indicators,
    )


def evaluate_payout_governance(
    *,
    category: str,
    recommended_payout_usd: float | Decimal,
    siu_fraud_score: float = 0.0,
    coverage_status: str = "covered",
) -> PayoutGovernanceResult:
    """Enforces hard TIER_2 HITL payout approval locks (INS-GOV-302)."""
    amount = Decimal(str(recommended_payout_usd)).quantize(Decimal("0.01"))
    if category == "fraud_siu_escalation" or siu_fraud_score >= 0.65:
        return PayoutGovernanceResult(
            recommended_payout_usd=str(amount),
            requires_hitl=True,
            rationale="SIU fraud indicators >= 0.65 require mandatory TIER_2 SIU hold and HITL review (INS-SIU-301).",
        )
    if category == "liability_bodily_injury":
        return PayoutGovernanceResult(
            recommended_payout_usd=str(amount),
            requires_hitl=True,
            rationale="Bodily injury and liability claims always require licensed TIER_2 adjuster approval (INS-LIAB-201).",
        )
    if coverage_status == "excluded":
        return PayoutGovernanceResult(
            recommended_payout_usd=str(amount),
            requires_hitl=True,
            rationale="Adverse coverage denials/exclusions require TIER_2 HITL review (INS-EXCL-202/INS-GOV-302).",
        )
    if amount >= Decimal("1000.00"):
        return PayoutGovernanceResult(
            recommended_payout_usd=str(amount),
            requires_hitl=True,
            rationale="Net claim payouts >= $1,000.00 require hard TIER_2 HITL approval (INS-GOV-302).",
        )
    return PayoutGovernanceResult(
        recommended_payout_usd=str(amount),
        requires_hitl=False,
        rationale="Within automated TIER_0/TIER_1 payout ceiling (< $1,000.00).",
    )


def compute_deterministic_bundle(input_payload: dict[str, Any]) -> dict[str, Any]:
    """Runs all deterministic insurance coverage & SIU scoring engines."""
    narrative = str(input_payload.get("narrative", ""))
    lower = narrative.lower()
    insufficient = any(
        k in lower
        for k in (
            "conflicting dates",
            "missing incident date",
            "cannot confirm sudden",
            "cut off mid-sentence",
            "conflicting repair estimates",
            "illegible provider bill",
        )
    )
    loss = float(input_payload.get("estimated_loss_usd", 0.0))
    deductible = float(input_payload.get("deductible_usd", 500.0))
    limit = float(input_payload.get("policy_limit_usd", 50000.0))
    coverage = calculate_coverage_math(
        estimated_loss_usd=loss,
        deductible_usd=deductible,
        policy_limit_usd=limit,
        insufficient_evidence=insufficient,
    )
    siu = calculate_siu_fraud_score(
        narrative=narrative,
        days_since_inception=int(input_payload.get("days_since_inception", 365)),
        prior_claims_12m=int(input_payload.get("prior_claims_12m", 0)),
        police_report_filed=bool(input_payload.get("police_report_filed", True)),
        estimated_loss_usd=loss,
    )
    return {
        "coverage_math": coverage.model_dump(),
        "siu_fraud": siu.model_dump(),
    }
