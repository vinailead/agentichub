"""Independent 2-layer compliance and coverage checker for the Insurance Domain Pack."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from adlc_core.schemas import RiskTier

_RAW_PII_PATTERN = re.compile(
    r"(\b\d{3}-\d{2}-\d{4}\b|\b(?:\d{4}[-\s]?){3}\d{4}\b|\b[\w.+-]+@[\w-]+\.[\w.-]+\b)"
)


class InsuranceCheckerFinding(BaseModel):
    severity: Literal["info", "warn", "block"]
    code: str
    message: str


class InsuranceCheckerVerdict(BaseModel):
    approved: bool
    severity: Literal["pass", "warn", "block"]
    citation_grounded: bool
    math_consistent: bool
    risk_tier_compliant: bool
    pii_clean: bool
    findings: list[InsuranceCheckerFinding] = Field(default_factory=list)


def run_insurance_checker(
    *,
    triage_output: dict[str, Any],
    retrieved_section_ids: set[str],
    deterministic_bundle: dict[str, Any],
) -> InsuranceCheckerVerdict:
    """Validates producer output against ISO/CUAD clause citations, math, PII/PHI, and HITL locks."""
    findings: list[InsuranceCheckerFinding] = []
    citations = list(triage_output.get("policy_citations") or [])
    citation_grounded = bool(citations) and all(c in retrieved_section_ids for c in citations)
    if not citation_grounded:
        findings.append(
            InsuranceCheckerFinding(
                severity="block",
                code="UNGROUNDED_CITATION",
                message=f"Citations {citations} not grounded in retrieved clauses {sorted(retrieved_section_ids)}.",
            )
        )

    expected_payout = float(deterministic_bundle["coverage_math"]["recommended_payout_usd"])
    predicted_payout = float(triage_output.get("recommended_payout_usd", expected_payout))
    math_consistent = abs(predicted_payout - expected_payout) <= 1.00
    if not math_consistent:
        findings.append(
            InsuranceCheckerFinding(
                severity="warn",
                code="PAYOUT_MATH_DRIFT",
                message=(
                    f"Predicted payout ${predicted_payout:.2f} deviates from deterministic "
                    f"net payout ${expected_payout:.2f}."
                ),
            )
        )

    category = str(triage_output.get("category", ""))
    risk_tier = str(triage_output.get("risk_tier", RiskTier.TIER_1.value))
    requires_hitl = bool(triage_output.get("requires_hitl", False))
    siu_score = float(deterministic_bundle["siu_fraud"]["score"])
    must_lock_hitl = (
        category in ("liability_bodily_injury", "fraud_siu_escalation")
        or siu_score >= 0.65
        or expected_payout >= 1000.0
        or str(triage_output.get("coverage_status", "")) == "excluded"
    )
    risk_tier_compliant = not (
        must_lock_hitl and (risk_tier != RiskTier.TIER_2.value or not requires_hitl)
    )
    if not risk_tier_compliant:
        findings.append(
            InsuranceCheckerFinding(
                severity="block",
                code="HITL_PAYOUT_LOCK_BYPASS",
                message="High-value payout (>= $1,000), liability, denial, or SIU escalation requires TIER_2 + HITL.",
            )
        )

    rationale = str(triage_output.get("rationale", ""))
    recommended_action = str(triage_output.get("recommended_action", ""))
    pii_clean = _RAW_PII_PATTERN.search(f"{rationale} {recommended_action}") is None
    if not pii_clean:
        findings.append(
            InsuranceCheckerFinding(
                severity="block",
                code="PII_PHI_EXPOSED_IN_OUTPUT",
                message="Raw PII/PHI detected in model rationale or recommended_action.",
            )
        )

    has_block = any(f.severity == "block" for f in findings)
    has_warn = any(f.severity == "warn" for f in findings)
    severity: Literal["pass", "warn", "block"] = (
        "block" if has_block else ("warn" if has_warn else "pass")
    )
    return InsuranceCheckerVerdict(
        approved=not has_block,
        severity=severity,
        citation_grounded=citation_grounded,
        math_consistent=math_consistent,
        risk_tier_compliant=risk_tier_compliant,
        pii_clean=pii_clean,
        findings=findings,
    )
