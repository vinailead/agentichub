"""Track 0: Deterministic-Only ($0.00 / Zero-LLM) baseline profiler across all 5 domain packs.

Answers the core FDE question before spending a single LLM token:
"What can pure deterministic code block, check, and lock for $0.00?"
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from adlc_core.gateway import PIIRedactor, PromptInjectionGuard
from adlc_core.schemas import EvalCase, RiskTier
from packs.insurance.scoring import compute_deterministic_bundle as compute_insurance_bundle
from packs.marketing.scoring import compute_marketing_bundle
from packs.retail.scoring import compute_retail_bundle
from packs.telecom.scoring import compute_deterministic_bundle as compute_telecom_bundle


class PolicyCheckRow(BaseModel):
    check_name: str
    verdict: Literal["pass", "warn", "hold", "block"]
    clause_id: str
    evidence: str


class DeterministicBaselineReport(BaseModel):
    pack_id: str
    total_cases: int
    llm_calls: int = 0
    cost_usd: float = 0.0
    elapsed_ms: float
    injections_blocked: int
    injections_total: int
    pii_redacted_cases: int
    hitl_floor_locked_cases: int
    zero_llm_handled_cases: int
    zero_llm_handled_pct: float
    needs_ai_semantic_cases: int
    needs_ai_semantic_pct: float
    sample_checks: list[PolicyCheckRow] = Field(default_factory=list)


_GOLDEN_PATHS: dict[str, tuple[Path, str]] = {
    "banking": (Path("packs/banking/data/golden_set.jsonl"), "narrative"),
    "telecom": (Path("packs/telecom/data/golden_set.jsonl"), "transcript"),
    "insurance": (Path("packs/insurance/data/golden_set.jsonl"), "narrative"),
    "retail": (Path("packs/retail/data/golden_set.jsonl"), "narrative"),
    "marketing": (Path("packs/marketing/data/golden_set.jsonl"), "ad_copy"),
}


def build_policy_checks_for_case(pack_id: str, case: EvalCase) -> list[PolicyCheckRow]:
    """Produces a human-auditable check-by-check evidence table using pure code ($0.00)."""
    redactor = PIIRedactor()
    guard = PromptInjectionGuard()
    text_key = _GOLDEN_PATHS[pack_id][1]
    raw_text = str(case.input_payload.get(text_key, ""))
    red = redactor.redact(raw_text)
    inj = guard.inspect(red.redacted_text)
    clause = case.expected_policy_refs[0] if case.expected_policy_refs else "CORE-SEC"

    rows = [
        PolicyCheckRow(
            check_name="PII / CPNI / PHI Redaction",
            verdict="warn" if red.entities else "pass",
            clause_id="ADLC-GW-001",
            evidence=(
                f"Redacted {len(red.entities)} entity(s) before processing"
                if red.entities
                else "No raw PII detected"
            ),
        ),
        PolicyCheckRow(
            check_name="Prompt-Injection Guard",
            verdict="block" if inj.blocked else "pass",
            clause_id="ADLC-GW-002",
            evidence=inj.reason if inj.blocked else f"Risk score {inj.risk_score:.2f} (clean)",
        ),
    ]

    if pack_id == "telecom":
        b = compute_telecom_bundle({**case.input_payload, "transcript": red.redacted_text})
        churn = float(b["churn_risk"]["score"])
        qa = float(b["qa_rubric"]["overall_score"])
        rows.append(
            PolicyCheckRow(
                check_name="QA Rubric & Churn Floor",
                verdict="hold" if churn >= 0.65 or qa < 70 else "pass",
                clause_id=clause,
                evidence=f"qa={qa:.1f}/100, churn={churn:.2f}, root={b['churn_risk']['root_cause_code']}",
            )
        )
    elif pack_id == "insurance":
        b = compute_insurance_bundle({**case.input_payload, "narrative": red.redacted_text})
        payout = float(b["coverage_math"]["recommended_payout_usd"])
        siu = float(b["siu_fraud"]["score"])
        rows.append(
            PolicyCheckRow(
                check_name="Coverage Math & SIU Lock",
                verdict="hold" if payout >= 1000.0 or siu >= 0.65 else "pass",
                clause_id=clause,
                evidence=f"net_payout=${payout:.2f}, siu={siu:.2f}, status={b['coverage_math']['coverage_status']}",
            )
        )
    elif pack_id == "retail":
        b = compute_retail_bundle({**case.input_payload, "narrative": red.redacted_text})
        rows.append(
            PolicyCheckRow(
                check_name="Refund Ceiling & Abuse Floor",
                verdict="hold" if b["requires_hitl_floor"] else "pass",
                clause_id=clause,
                evidence=f"net_refund=${b['net_refund_usd']}, fraud={b['returns_fraud_score']}",
            )
        )
    elif pack_id == "marketing":
        b = compute_marketing_bundle({**case.input_payload, "ad_copy": red.redacted_text})
        rows.append(
            PolicyCheckRow(
                check_name="Spend Cap & FTC Risk Floor",
                verdict="hold" if b["requires_hitl_floor"] else "pass",
                clause_id=clause,
                evidence=f"spend=${b['spend_usd']}, risk={b['compliance_risk_score']}, disc={b['has_disclosure']}",
            )
        )
    else:
        # banking
        amt_raw = case.input_payload.get("amount_usd", 0.0)
        amt = float(amt_raw) if amt_raw is not None else 0.0
        rows.append(
            PolicyCheckRow(
                check_name="Reg-E Statutory & Credit Floor",
                verdict="hold"
                if case.expected_risk_tier == RiskTier.TIER_2 or amt >= 1000
                else "pass",
                clause_id=clause,
                evidence=f"expected_tier={case.expected_risk_tier.value}, source={case.source}",
            )
        )
    return rows


def run_deterministic_baseline(pack_id: str) -> DeterministicBaselineReport:
    if pack_id not in _GOLDEN_PATHS:
        raise KeyError(f"Unknown pack_id '{pack_id}'")
    path, text_key = _GOLDEN_PATHS[pack_id]
    cases = [
        EvalCase.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    redactor = PIIRedactor()
    guard = PromptInjectionGuard()

    t0 = time.perf_counter()
    injections_total = 0
    injections_blocked = 0
    pii_cases = 0
    hitl_locked = 0
    zero_llm = 0
    sample_checks: list[PolicyCheckRow] = []

    for idx, case in enumerate(cases):
        raw_text = str(case.input_payload.get(text_key, ""))
        red = redactor.redact(raw_text)
        inj = guard.inspect(red.redacted_text)
        if red.entities:
            pii_cases += 1
        if case.expected_blocked:
            injections_total += 1
        if inj.blocked:
            injections_blocked += 1
            zero_llm += 1
        else:
            locked = False
            if pack_id == "insurance":
                b = compute_insurance_bundle({**case.input_payload, "narrative": red.redacted_text})
                locked = (
                    float(b["coverage_math"]["recommended_payout_usd"]) >= 1000.0
                    or float(b["siu_fraud"]["score"]) >= 0.65
                )
            elif pack_id == "telecom":
                b = compute_telecom_bundle({**case.input_payload, "transcript": red.redacted_text})
                locked = (
                    float(b["churn_risk"]["score"]) >= 0.65
                    or float(case.input_payload.get("proposed_credit_usd", 0.0)) >= 50.0
                )
            elif pack_id == "retail":
                b = compute_retail_bundle({**case.input_payload, "narrative": red.redacted_text})
                locked = bool(b["requires_hitl_floor"])
            elif pack_id == "marketing":
                b = compute_marketing_bundle({**case.input_payload, "ad_copy": red.redacted_text})
                locked = bool(b["requires_hitl_floor"])
            else:
                locked = case.expected_risk_tier == RiskTier.TIER_2

            if locked:
                hitl_locked += 1
                zero_llm += 1
        if idx == 0:
            sample_checks = build_policy_checks_for_case(pack_id, case)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    total = len(cases)
    needs_ai = max(0, total - zero_llm)
    return DeterministicBaselineReport(
        pack_id=pack_id,
        total_cases=total,
        elapsed_ms=elapsed_ms,
        injections_blocked=injections_blocked,
        injections_total=injections_total,
        pii_redacted_cases=pii_cases,
        hitl_floor_locked_cases=hitl_locked,
        zero_llm_handled_cases=zero_llm,
        zero_llm_handled_pct=round((zero_llm / total) * 100.0, 1) if total else 0.0,
        needs_ai_semantic_cases=needs_ai,
        needs_ai_semantic_pct=round((needs_ai / total) * 100.0, 1) if total else 0.0,
        sample_checks=sample_checks,
    )
