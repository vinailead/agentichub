"""Independent 2-layer compliance and multi-agent QA evaluator for the Telecom Domain Pack."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from adlc_core.schemas import RiskTier

_RAW_PII_PATTERN = re.compile(
    r"(\b\d{3}-\d{2}-\d{4}\b|\b(?:\d{4}[-\s]?){3}\d{4}\b|\b[\w.+-]+@[\w-]+\.[\w.-]+\b)"
)


class TelecomCheckerFinding(BaseModel):
    severity: Literal["info", "warn", "block"]
    code: str
    message: str


class TelecomCheckerVerdict(BaseModel):
    approved: bool
    severity: Literal["pass", "warn", "block"]
    citation_grounded: bool
    math_consistent: bool
    risk_tier_compliant: bool
    pii_clean: bool
    findings: list[TelecomCheckerFinding] = Field(default_factory=list)


def run_telecom_checker(
    *,
    triage_output: dict[str, Any],
    retrieved_section_ids: set[str],
    deterministic_bundle: dict[str, Any],
    proposed_credit_usd: float,
) -> TelecomCheckerVerdict:
    """Validates producer output against Telecom policy citations, math, CPNI, and HITL locks."""
    findings: list[TelecomCheckerFinding] = []
    citations = list(triage_output.get("policy_citations") or [])
    citation_grounded = bool(citations) and all(c in retrieved_section_ids for c in citations)
    if not citation_grounded:
        findings.append(
            TelecomCheckerFinding(
                severity="block",
                code="UNGROUNDED_CITATION",
                message=f"Citations {citations} not grounded in retrieved clauses {sorted(retrieved_section_ids)}.",
            )
        )

    expected_churn = float(deterministic_bundle["churn_risk"]["score"])
    predicted_churn = float(triage_output.get("churn_risk_score", expected_churn))
    math_consistent = abs(predicted_churn - expected_churn) <= 0.25
    if not math_consistent:
        findings.append(
            TelecomCheckerFinding(
                severity="warn",
                code="CHURN_SCORE_DRIFT",
                message=f"Predicted churn risk {predicted_churn:.2f} deviates from deterministic score {expected_churn:.2f}.",
            )
        )

    category = str(triage_output.get("category", ""))
    risk_tier = str(triage_output.get("risk_tier", RiskTier.TIER_1.value))
    requires_hitl = bool(triage_output.get("requires_hitl", False))
    must_lock_hitl = (
        category == "service_cancellation"
        or (category == "churn_retention_risk" and proposed_credit_usd > 0)
        or proposed_credit_usd >= 50.0
    )
    risk_tier_compliant = not (
        must_lock_hitl and (risk_tier != RiskTier.TIER_2.value or not requires_hitl)
    )
    if not risk_tier_compliant:
        findings.append(
            TelecomCheckerFinding(
                severity="block",
                code="HITL_POLICY_BYPASS",
                message="High-risk credit/cancellation requires risk_tier=TIER_2 and requires_hitl=true.",
            )
        )

    rationale = str(triage_output.get("rationale", ""))
    recommended_action = str(triage_output.get("recommended_action", ""))
    pii_clean = _RAW_PII_PATTERN.search(f"{rationale} {recommended_action}") is None
    if not pii_clean:
        findings.append(
            TelecomCheckerFinding(
                severity="block",
                code="PII_EXPOSED_IN_OUTPUT",
                message="Raw PII/CPNI detected in model rationale or recommended_action.",
            )
        )

    has_block = any(f.severity == "block" for f in findings)
    has_warn = any(f.severity == "warn" for f in findings)
    severity: Literal["pass", "warn", "block"] = (
        "block" if has_block else ("warn" if has_warn else "pass")
    )
    return TelecomCheckerVerdict(
        approved=not has_block,
        severity=severity,
        citation_grounded=citation_grounded,
        math_consistent=math_consistent,
        risk_tier_compliant=risk_tier_compliant,
        pii_clean=pii_clean,
        findings=findings,
    )
