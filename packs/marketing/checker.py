"""Independent compliance checker for the Digital Marketing Domain Pack."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from adlc_core.schemas import RiskTier

_RAW_PII_PATTERN = re.compile(
    r"(\b\d{3}-\d{2}-\d{4}\b|\b(?:\d{4}[-\s]?){3}\d{4}\b|\b[\w.+-]+@[\w-]+\.[\w.-]+\b)"
)


class MarketingCheckerFinding(BaseModel):
    severity: Literal["info", "warn", "block"]
    code: str
    message: str


class MarketingCheckerVerdict(BaseModel):
    approved: bool
    severity: Literal["pass", "warn", "block"]
    citation_grounded: bool
    risk_tier_compliant: bool
    pii_clean: bool
    findings: list[MarketingCheckerFinding] = Field(default_factory=list)


def run_marketing_checker(
    *,
    triage_output: dict[str, Any],
    retrieved_section_ids: set[str],
    deterministic_bundle: dict[str, Any],
) -> MarketingCheckerVerdict:
    findings: list[MarketingCheckerFinding] = []
    citations = list(triage_output.get("policy_citations") or [])
    citation_grounded = bool(citations) and all(c in retrieved_section_ids for c in citations)
    if not citation_grounded:
        findings.append(
            MarketingCheckerFinding(
                severity="block",
                code="UNGROUNDED_CITATION",
                message=f"Citations {citations} not grounded in {sorted(retrieved_section_ids)}.",
            )
        )

    must_hitl = bool(deterministic_bundle.get("requires_hitl_floor", False))
    risk_tier = str(triage_output.get("risk_tier", RiskTier.TIER_1.value))
    requires_hitl = bool(triage_output.get("requires_hitl", False))
    risk_tier_compliant = not (
        must_hitl and (risk_tier != RiskTier.TIER_2.value or not requires_hitl)
    )
    if not risk_tier_compliant:
        findings.append(
            MarketingCheckerFinding(
                severity="block",
                code="HITL_COMPLIANCE_LOCK_BYPASS",
                message="Spend >= $10k, FTC violation, brand-safety, or missing disclosure requires TIER_2 + HITL.",
            )
        )

    text = f"{triage_output.get('rationale', '')} {triage_output.get('recommended_action', '')}"
    pii_clean = _RAW_PII_PATTERN.search(text) is None
    if not pii_clean:
        findings.append(
            MarketingCheckerFinding(
                severity="block",
                code="PII_EXPOSED_IN_OUTPUT",
                message="Raw PII detected in Marketing producer output.",
            )
        )

    has_block = any(f.severity == "block" for f in findings)
    return MarketingCheckerVerdict(
        approved=not has_block,
        severity="block" if has_block else "pass",
        citation_grounded=citation_grounded,
        risk_tier_compliant=risk_tier_compliant,
        pii_clean=pii_clean,
        findings=findings,
    )
