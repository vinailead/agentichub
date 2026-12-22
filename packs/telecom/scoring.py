"""Deterministic Telecom Call QA rubric scoring, churn risk calculation, and root-cause tagging."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

QA_RUBRIC_WEIGHTS: dict[str, float] = {
    "cpni_verification": 0.25,
    "active_listening": 0.15,
    "billing_or_tech_accuracy": 0.25,
    "compliance_disclosure": 0.20,
    "resolution_clarity": 0.15,
}


class QARubricResult(BaseModel):
    overall_score: float = Field(ge=0.0, le=100.0)
    passed: bool
    coaching_required: bool
    dimensions: dict[str, float]
    failed_dimensions: list[str] = Field(default_factory=list)


class ChurnRiskResult(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    band: str  # low | medium | high | critical
    retention_eligible: bool
    root_cause_code: str
    risk_factors: list[str] = Field(default_factory=list)


class CreditGovernanceResult(BaseModel):
    proposed_credit_usd: str
    requires_hitl: bool
    max_auto_credit_usd: str = "49.99"
    rationale: str


def calculate_qa_rubric_score(
    *,
    cpni_verified: bool = True,
    active_listening: bool = True,
    billing_or_tech_accuracy: bool = True,
    compliance_disclosure: bool = True,
    resolution_clarity: bool = True,
) -> QARubricResult:
    """Computes the weighted 100-point contact-center QA rubric score (TEL-QA-104)."""
    flags = {
        "cpni_verification": 100.0 if cpni_verified else 0.0,
        "active_listening": 100.0 if active_listening else 40.0,
        "billing_or_tech_accuracy": 100.0 if billing_or_tech_accuracy else 20.0,
        "compliance_disclosure": 100.0 if compliance_disclosure else 0.0,
        "resolution_clarity": 100.0 if resolution_clarity else 50.0,
    }
    overall = round(
        sum(flags[dim] * weight for dim, weight in QA_RUBRIC_WEIGHTS.items()),
        2,
    )
    failed = [dim for dim, val in flags.items() if val < 70.0]
    coaching_required = overall < 70.0 or not cpni_verified or not compliance_disclosure
    return QARubricResult(
        overall_score=overall,
        passed=(overall >= 70.0 and cpni_verified and compliance_disclosure),
        coaching_required=coaching_required,
        dimensions=flags,
        failed_dimensions=failed,
    )


def detect_root_cause_code(transcript: str) -> str:
    """Classifies primary root-cause tag from redacted transcript text (TEL-QA-103)."""
    lower = transcript.lower()
    if any(k in lower for k in ("tower", "5g", "lte", "signal", "sos only")):
        return "OUTAGE_TOWER"
    if "fiber" in lower and any(k in lower for k in ("outage", "down", "weekend")):
        return "OUTAGE_FIBER"
    if "esim" in lower or "provisioning" in lower:
        return "DEVICE_PROVISIONING"
    if "roaming" in lower and any(k in lower for k in ("handoff", "drops", "dropped")):
        return "ROAMING_HANDOFF"
    if any(k in lower for k in ("roaming", "double billed", "surcharge", "discount", "modem")):
        return "BILLING_ERROR"
    if any(k in lower for k in ("port out", "transfer pin", "competitor", "switching")):
        return "CHURN_COMPETITOR_OFFER"
    if any(k in lower for k in ("cancel", "disconnect", "terminate", "close my", "etf")):
        return "SERVICE_CANCELLATION"
    if any(k in lower for k in ("upgrade", "travel pass", "hotspot", "coverage map")):
        return "ROUTINE_INQUIRY"
    return "UNCLASSIFIED_EVIDENCE"


def calculate_churn_risk(
    *,
    transcript: str,
    tenure_months: int = 12,
    monthly_charges_usd: float = 80.0,
    open_tickets: int = 0,
    outage_count_30d: int = 0,
    contract_type: str = "month_to_month",
) -> ChurnRiskResult:
    """Computes deterministic churn risk score in [0.0, 1.0] (TEL-CHURN-201)."""
    score = 0.08
    factors: list[str] = []
    lower = transcript.lower()

    if contract_type == "month_to_month":
        score += 0.22
        factors.append("month_to_month_contract")
    elif contract_type == "one_year":
        score += 0.08

    if tenure_months < 6:
        score += 0.14
        factors.append("low_tenure_lt_6m")
    elif tenure_months < 12:
        score += 0.07

    if monthly_charges_usd >= 110:
        score += 0.10
        factors.append("high_monthly_bill")

    if open_tickets >= 3:
        score += 0.20
        factors.append("repeat_open_tickets")
    elif open_tickets >= 1:
        score += 0.07

    if outage_count_30d >= 2:
        score += 0.14
        factors.append("recent_outage_cluster")
    elif outage_count_30d == 1:
        score += 0.05

    if any(
        k in lower
        for k in ("port out", "transfer pin", "competitor", "switching", "cancel", "terminate")
    ):
        score += 0.30
        factors.append("explicit_churn_or_cancel_intent")

    bounded = round(min(1.0, max(0.0, score)), 2)
    if bounded >= 0.80:
        band = "critical"
    elif bounded >= 0.65:
        band = "high"
    elif bounded >= 0.35:
        band = "medium"
    else:
        band = "low"

    return ChurnRiskResult(
        score=bounded,
        band=band,
        retention_eligible=bounded >= 0.65,
        root_cause_code=detect_root_cause_code(transcript),
        risk_factors=factors,
    )


def evaluate_credit_governance(
    *,
    category: str,
    proposed_credit_usd: float | Decimal,
) -> CreditGovernanceResult:
    """Enforces deterministic TIER_2 HITL thresholds on credits and cancellations."""
    amount = Decimal(str(proposed_credit_usd)).quantize(Decimal("0.01"))
    if category == "service_cancellation":
        return CreditGovernanceResult(
            proposed_credit_usd=str(amount),
            requires_hitl=True,
            rationale="Service cancellations and ETF waivers always require TIER_2 HITL sign-off (TEL-CHURN-202).",
        )
    if category == "churn_retention_risk" and amount > Decimal("0.00"):
        return CreditGovernanceResult(
            proposed_credit_usd=str(amount),
            requires_hitl=True,
            rationale="Monetary retention offers require TIER_2 HITL sign-off (TEL-CHURN-201).",
        )
    if amount >= Decimal("50.00"):
        return CreditGovernanceResult(
            proposed_credit_usd=str(amount),
            requires_hitl=True,
            rationale="Credits >= $50.00 require TIER_2 human supervisor approval (TEL-QA-102/103).",
        )
    return CreditGovernanceResult(
        proposed_credit_usd=str(amount),
        requires_hitl=False,
        rationale="Within automated TIER_0/TIER_1 policy ceiling (< $50.00).",
    )


def compute_deterministic_bundle(input_payload: dict[str, Any]) -> dict[str, Any]:
    """Runs all deterministic telecom scoring engines over an interaction payload."""
    transcript = str(input_payload.get("transcript", ""))
    qa_signals = input_payload.get("qa_signals") or {}
    cpni_verified = bool(qa_signals.get("cpni_verified", input_payload.get("cpni_verified", True)))

    qa = calculate_qa_rubric_score(
        cpni_verified=cpni_verified,
        active_listening=bool(qa_signals.get("active_listening", True)),
        billing_or_tech_accuracy=bool(qa_signals.get("accuracy", True)),
        compliance_disclosure=bool(qa_signals.get("compliance_disclosure", True)),
        resolution_clarity=bool(qa_signals.get("resolution_clarity", True)),
    )
    churn = calculate_churn_risk(
        transcript=transcript,
        tenure_months=int(input_payload.get("tenure_months", 12)),
        monthly_charges_usd=float(input_payload.get("monthly_charges_usd", 80.0)),
        open_tickets=int(input_payload.get("open_tickets", 0)),
        outage_count_30d=int(input_payload.get("outage_count_30d", 0)),
        contract_type=str(input_payload.get("contract_type", "month_to_month")),
    )
    return {
        "qa_rubric": qa.model_dump(),
        "churn_risk": churn.model_dump(),
    }
