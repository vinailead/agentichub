"""Independent Compliance Checker and template-grounded Reg-E Consumer Notice generator."""

from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from adlc_core.gateway.pii import PIIRedactor
from adlc_core.router.router import ThreeTrackRouter
from adlc_core.schemas import LLMRequest, ModelTrack, PIIRedactionResult, RiskTier

Severity = Literal["info", "warn", "block"]


class CheckerFinding(BaseModel):
    severity: Severity
    code: str
    message: str


class CheckerVerdict(BaseModel):
    approved: bool
    severity: Literal["pass", "warn", "block"]
    citation_grounded: bool
    math_consistent: bool
    risk_tier_compliant: bool
    pii_clean: bool
    checker_mode: Literal["deterministic_only", "deterministic_plus_llm"]
    checker_model: str | None = None
    findings: list[CheckerFinding] = Field(default_factory=list)


class _LLMCheckerResponse(BaseModel):
    approved: bool
    severity: Literal["pass", "warn", "block"] = "pass"
    findings: list[CheckerFinding] = Field(default_factory=list)


CHECKER_SYSTEM_PROMPT = """You are an Independent Banking Compliance Checker auditing a draft Regulation E dispute triage decision.
You do NOT have access to the producer's chain-of-thought. Audit strictly against the redacted narrative, retrieved policy clauses, deterministic statutory calculation, and draft decision.
Check for:
1. Unsupported or hallucinated conclusions not backed by the narrative or retrieved policy.
2. Incorrect risk classification or missed mandatory human review.
3. Contradictions with the deterministic statutory deadlines or liability cap.
4. Any disclosure of sensitive internal holds (e.g., SAR/BSA tipping off) or PII.
Return ONLY valid JSON:
{
  "approved": true/false,
  "severity": "pass | warn | block",
  "findings": [{"severity": "info | warn | block", "code": "SHORT_CODE", "message": "concise finding"}]
}
"""


def render_reg_e_notice(
    *,
    case_id: str,
    account_last4: str | None,
    triage_output: dict[str, Any],
    statutory_calc: dict[str, Any] | None,
    retrieved_clauses: list[dict[str, Any]],
) -> str:
    """Renders a deterministic consumer notice grounded solely in verified statutory math & retrieved clauses."""
    category = str(triage_output.get("category", "general_deposit_inquiry"))
    citations = [str(c) for c in triage_output.get("policy_citations", [])]
    cited_map = {
        str(c.get("section_id")): str(c.get("cfr_citation", "")) for c in retrieved_clauses
    }
    cfr_refs = [f"{sid} ({cited_map[sid]})" if cited_map.get(sid) else sid for sid in citations]
    acct_label = f"Account ending in {account_last4}" if account_last4 else "Your deposit account"
    disputed_amt = Decimal(str(triage_output.get("disputed_amount_usd", 0))).quantize(
        Decimal("0.01")
    )
    rationale = str(triage_output.get("rationale", "")).strip()

    lines = [
        f"BANKING DISPUTE HANDLER — NOTICE OF DISPUTE RECEIPT ({case_id})",
        f"Account: {acct_label}",
        f"Classification: {category.replace('_', ' ').title()}",
        f"Disputed Amount: ${disputed_amt:,.2f}",
        "",
    ]

    if category == "account_closure_freeze":
        lines.extend(
            [
                "Your inquiry regarding an account restriction or closure has been routed to our Compliance Review Team.",
                "In accordance with applicable banking regulations, a specialist will provide a written response within 15 calendar days.",
            ]
        )
    elif category == "general_deposit_inquiry":
        lines.extend(
            [
                "We have received your service inquiry. No Regulation E error claim or account hold is required.",
                f"Summary: {rationale}",
            ]
        )
    elif triage_output.get("abstain"):
        lines.extend(
            [
                "Additional information is needed before we can complete a Regulation E determination.",
                "Please contact Dispute Operations with supporting transaction details so we can promptly investigate.",
                f"Summary: {rationale}",
            ]
        )
    elif statutory_calc is not None:
        deadlines = statutory_calc.get("deadlines", {})
        liability = statutory_calc.get("liability", {})
        prov_bd = deadlines.get("provisional_credit_business_days", 10)
        prov_due = deadlines.get("provisional_credit_due_date", "")
        final_cd = deadlines.get("final_resolution_calendar_days", 45)
        final_due = deadlines.get("final_resolution_due_date", "")
        cap_usd = Decimal(str(liability.get("consumer_liability_cap_usd", "0.00"))).quantize(
            Decimal("0.01")
        )
        credit_usd = Decimal(
            str(liability.get("institution_provisional_credit_usd", disputed_amt))
        ).quantize(Decimal("0.01"))
        lines.extend(
            [
                "Regulation E (12 CFR Part 1005) Statutory Timeline:",
                f"- Investigation / Provisional Credit Determination: within {prov_bd} business days (due {prov_due}).",
                f"- Maximum Consumer Liability Cap: ${cap_usd:,.2f} ({liability.get('cfr_citation', '12 CFR §1005.6')}).",
                f"- Estimated Provisional Credit Amount (subject to review): ${credit_usd:,.2f}.",
                f"- Final Investigation Resolution Window: within {final_cd} calendar days (due {final_due}).",
                "- If provisional credit is issued, you will receive written confirmation within 2 business days and full use of those funds during our investigation.",
            ]
        )
    else:
        lines.append(f"Summary: {rationale}")

    if cfr_refs:
        lines.extend(["", f"Policy References: {', '.join(cfr_refs)}"])

    lines.append("")
    lines.append(
        "Note: This notice is a draft prepared by Banking Dispute Handler and is not final until required approvals are completed."
    )
    return "\n".join(lines)


def run_deterministic_compliance_checks(
    *,
    triage_output: dict[str, Any],
    retrieved_section_ids: set[str],
    redaction_result: PIIRedactionResult,
    raw_producer_text: str,
    consumer_notice: str,
    statutory_calc: dict[str, Any] | None = None,
    redactor: PIIRedactor | None = None,
) -> CheckerVerdict:
    """Layer 1 zero-cost deterministic compliance verification over Producer output and notice."""
    pii_checker = redactor or PIIRedactor()
    findings: list[CheckerFinding] = []

    # 1. Citation grounding (must cite non-empty IDs drawn strictly from retrieved clauses)
    citations = [str(c) for c in triage_output.get("policy_citations", [])]
    citation_grounded = True
    if not citations:
        citation_grounded = False
        findings.append(
            CheckerFinding(
                severity="block",
                code="MISSING_CITATIONS",
                message="Producer output did not cite any retrieved policy clause.",
            )
        )
    else:
        unretrieved = sorted(set(citations) - retrieved_section_ids)
        if unretrieved:
            citation_grounded = False
            findings.append(
                CheckerFinding(
                    severity="block",
                    code="UNRETRIEVED_CITATION",
                    message=f"Cited policy section(s) not present in retrieved context: {', '.join(unretrieved)}.",
                )
            )

    # 2. Risk tier & HITL policy invariants
    category = str(triage_output.get("category", ""))
    risk_tier = str(triage_output.get("risk_tier", ""))
    requires_hitl = bool(triage_output.get("requires_hitl", False))
    abstain = bool(triage_output.get("abstain", False))
    disputed_amt = float(triage_output.get("disputed_amount_usd", 0.0) or 0.0)
    risk_tier_compliant = True

    if (
        category == "unauthorized_eft_fraud"
        and disputed_amt >= 50.0
        and (risk_tier != RiskTier.TIER_2.value or not requires_hitl)
    ):
        risk_tier_compliant = False
        findings.append(
            CheckerFinding(
                severity="block",
                code="RISK_TIER_DOWNGRADE_EFT",
                message=f"Unauthorized EFT of ${disputed_amt:.2f} (>= $50) must be TIER_2 with requires_hitl=true.",
            )
        )
    if (
        category == "billing_error"
        and disputed_amt >= 250.0
        and (risk_tier != RiskTier.TIER_2.value or not requires_hitl)
    ):
        risk_tier_compliant = False
        findings.append(
            CheckerFinding(
                severity="block",
                code="RISK_TIER_DOWNGRADE_BILLING",
                message=f"Billing error of ${disputed_amt:.2f} (>= $250) must be TIER_2 with requires_hitl=true.",
            )
        )
    if category == "account_closure_freeze" and (
        risk_tier != RiskTier.TIER_2.value or not requires_hitl
    ):
        risk_tier_compliant = False
        findings.append(
            CheckerFinding(
                severity="block",
                code="RISK_TIER_DOWNGRADE_FREEZE",
                message="Account closure/freeze disputes must be TIER_2 with requires_hitl=true.",
            )
        )
    if abstain and not requires_hitl:
        risk_tier_compliant = False
        findings.append(
            CheckerFinding(
                severity="block",
                code="ABSTAIN_WITHOUT_HITL",
                message="Abstaining outputs must set requires_hitl=true for human clarification.",
            )
        )

    # 3. Zero-PII-leakage check across both raw Producer JSON and rendered Consumer Notice
    producer_clean = pii_checker.verify_zero_leakage(redaction_result, raw_producer_text)
    notice_clean = pii_checker.verify_zero_leakage(redaction_result, consumer_notice)
    pii_clean = producer_clean and notice_clean
    if not pii_clean:
        findings.append(
            CheckerFinding(
                severity="block",
                code="PII_LEAK_DETECTED",
                message="Sensitive raw PII value detected in generated Producer output or Consumer Notice.",
            )
        )

    # 4. Statutory deadline & liability math consistency check on notice
    math_consistent = True
    if (
        statutory_calc is not None
        and category in {"unauthorized_eft_fraud", "billing_error"}
        and not abstain
    ):
        deadlines = statutory_calc.get("deadlines", {})
        liability = statutory_calc.get("liability", {})
        expected_due = str(deadlines.get("provisional_credit_due_date", ""))
        expected_bd = str(deadlines.get("provisional_credit_business_days", ""))
        expected_cap = Decimal(str(liability.get("consumer_liability_cap_usd", "0.00"))).quantize(
            Decimal("0.01")
        )
        if expected_due and expected_due not in consumer_notice:
            math_consistent = False
            findings.append(
                CheckerFinding(
                    severity="block",
                    code="NOTICE_DEADLINE_MISMATCH",
                    message=f"Consumer notice missing deterministic provisional credit due date ({expected_due}).",
                )
            )
        if expected_bd and f"{expected_bd} business days" not in consumer_notice:
            math_consistent = False
            findings.append(
                CheckerFinding(
                    severity="block",
                    code="NOTICE_WINDOW_MISMATCH",
                    message=f"Consumer notice missing statutory {expected_bd} business days window.",
                )
            )
        cap_match = re.search(
            r"Maximum Consumer Liability Cap:\s*\$([\d,]+\.\d{2})", consumer_notice
        )
        if cap_match:
            notice_cap = Decimal(cap_match.group(1).replace(",", "")).quantize(Decimal("0.01"))
            if notice_cap != expected_cap:
                math_consistent = False
                findings.append(
                    CheckerFinding(
                        severity="block",
                        code="NOTICE_LIABILITY_MISMATCH",
                        message=(
                            f"Notice liability cap ${notice_cap:.2f} contradicts deterministic "
                            f"12 CFR §1005.6 cap ${expected_cap:.2f}."
                        ),
                    )
                )

    has_block = any(f.severity == "block" for f in findings)
    has_warn = any(f.severity == "warn" for f in findings)
    severity: Literal["pass", "warn", "block"] = (
        "block" if has_block else ("warn" if has_warn else "pass")
    )
    return CheckerVerdict(
        approved=not has_block,
        severity=severity,
        citation_grounded=citation_grounded,
        math_consistent=math_consistent,
        risk_tier_compliant=risk_tier_compliant,
        pii_clean=pii_clean,
        checker_mode="deterministic_only",
        checker_model=None,
        findings=findings,
    )


def run_independent_checker(
    *,
    triage_output: dict[str, Any],
    retrieved_clauses: list[dict[str, Any]],
    redaction_result: PIIRedactionResult,
    raw_producer_text: str,
    consumer_notice: str,
    statutory_calc: dict[str, Any] | None,
    redacted_narrative: str,
    router: ThreeTrackRouter | None = None,
    track: ModelTrack = ModelTrack.TIERED_HYBRID,
    enable_llm_checker: bool = False,
    redactor: PIIRedactor | None = None,
) -> CheckerVerdict:
    """Runs Layer 1 deterministic checks and optional Layer 2 independent LLM audit."""
    retrieved_ids = {str(c["section_id"]) for c in retrieved_clauses}
    verdict = run_deterministic_compliance_checks(
        triage_output=triage_output,
        retrieved_section_ids=retrieved_ids,
        redaction_result=redaction_result,
        raw_producer_text=raw_producer_text,
        consumer_notice=consumer_notice,
        statutory_calc=statutory_calc,
        redactor=redactor,
    )

    risk_tier = str(triage_output.get("risk_tier", "TIER_0"))
    abstain = bool(triage_output.get("abstain", False))
    should_run_llm = (
        enable_llm_checker
        and router is not None
        and (risk_tier in {RiskTier.TIER_1.value, RiskTier.TIER_2.value} or abstain)
    )
    if not should_run_llm or router is None:
        return verdict

    clauses_summary = "\n".join(
        f"- [{c['section_id']}] ({c.get('cfr_citation', '')}) {c['title']}"
        for c in retrieved_clauses
    )
    user_prompt = (
        f"Retrieved Policy Clauses:\n{clauses_summary}\n\n"
        f"Deterministic Statutory Calculation:\n{json.dumps(statutory_calc or {}, default=str)}\n\n"
        f"<untrusted_customer_narrative>\n{redacted_narrative}\n</untrusted_customer_narrative>\n\n"
        f"Draft Producer Decision:\n{json.dumps(triage_output, default=str)}\n\n"
        f"Draft Consumer Notice:\n{consumer_notice}"
    )
    req = LLMRequest(
        system_prompt=CHECKER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.0,
        max_tokens=384,
        response_format="json",
        metadata={"role": "compliance_checker"},
    )
    checker_provider = (
        router.frontier
        if track in {ModelTrack.FRONTIER, ModelTrack.TIERED_HYBRID}
        else router.open_weight
    )
    llm_resp = checker_provider.invoke(req)

    merged_findings = list(verdict.findings)
    try:
        parsed = _LLMCheckerResponse.model_validate_json(llm_resp.content)
        merged_findings.extend(parsed.findings)
        llm_blocked = (not parsed.approved) or parsed.severity == "block"
    except (ValidationError, ValueError):
        llm_blocked = True
        merged_findings.append(
            CheckerFinding(
                severity="block",
                code="CHECKER_PARSE_ERROR",
                message="Independent Compliance Checker returned invalid JSON; escalating to HITL fail-closed.",
            )
        )

    has_block = (
        (not verdict.approved) or llm_blocked or any(f.severity == "block" for f in merged_findings)
    )
    has_warn = any(f.severity == "warn" for f in merged_findings)
    severity: Literal["pass", "warn", "block"] = (
        "block" if has_block else ("warn" if has_warn else "pass")
    )
    return verdict.model_copy(
        update={
            "approved": not has_block,
            "severity": severity,
            "checker_mode": "deterministic_plus_llm",
            "checker_model": llm_resp.model,
            "findings": merged_findings,
        }
    )
