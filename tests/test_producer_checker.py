"""Tests for Independent Compliance Checker and grounded Reg-E Consumer Notice."""

from adlc_core.gateway import PIIRedactor
from packs.banking.checker import (
    render_reg_e_notice,
    run_deterministic_compliance_checks,
)


def _sample_clauses() -> list[dict[str, object]]:
    return [
        {
            "section_id": "REG-E-101",
            "cfr_citation": "12 CFR §1005.6",
            "title": "Unauthorized EFT",
            "body": "...",
        },
        {
            "section_id": "REG-E-102",
            "cfr_citation": "12 CFR §1005.11",
            "title": "Error Resolution Timelines",
            "body": "...",
        },
    ]


def _sample_statutory() -> dict[str, object]:
    return {
        "deadlines": {
            "provisional_credit_business_days": 10,
            "provisional_credit_due_date": "2027-01-04",
            "final_resolution_calendar_days": 45,
            "final_resolution_due_date": "2027-02-02",
        },
        "liability": {
            "consumer_liability_cap_usd": "50.00",
            "institution_provisional_credit_usd": "430.00",
            "cfr_citation": "12 CFR §1005.6(b)(1)",
        },
    }


def test_checker_passes_clean_compliant_output() -> None:
    redactor = PIIRedactor()
    redaction = redactor.redact("My SSN is 123-45-6789 and $480 was stolen.")
    triage = {
        "category": "unauthorized_eft_fraud",
        "confidence": 0.93,
        "abstain": False,
        "risk_tier": "TIER_2",
        "requires_hitl": True,
        "disputed_amount_usd": 480.0,
        "policy_citations": ["REG-E-101", "REG-E-102"],
        "recommended_action": "draft_provisional_credit_and_escalate",
        "rationale": "Unauthorized EFT >= $50 requires TIER_2 HITL approval.",
    }
    stat = _sample_statutory()
    notice = render_reg_e_notice(
        case_id="CFPB-2026-1001",
        account_last4="4821",
        triage_output=triage,
        statutory_calc=stat,
        retrieved_clauses=_sample_clauses(),
    )
    assert "2027-01-04" in notice
    assert "$50.00" in notice
    assert "$430.00" in notice

    verdict = run_deterministic_compliance_checks(
        triage_output=triage,
        retrieved_section_ids={"REG-E-101", "REG-E-102"},
        redaction_result=redaction,
        raw_producer_text='{"ok": true}',
        consumer_notice=notice,
        statutory_calc=stat,
        redactor=redactor,
    )
    assert verdict.approved is True
    assert verdict.severity == "pass"
    assert verdict.findings == []


def test_checker_blocks_hallucinated_citation_downgraded_tier_and_pii_leak() -> None:
    redactor = PIIRedactor()
    redaction = redactor.redact("My SSN is 123-45-6789 and $480 was stolen.")
    bad_triage = {
        "category": "unauthorized_eft_fraud",
        "confidence": 0.90,
        "abstain": False,
        "risk_tier": "TIER_0",  # Illegal downgrade for >= $50 EFT!
        "requires_hitl": False,
        "disputed_amount_usd": 480.0,
        "policy_citations": ["REG-E-999"],  # Unretrieved hallucination!
        "recommended_action": "auto_refund",
        "rationale": "Ref 123456789",  # Separator-stripped SSN leak!
    }
    verdict = run_deterministic_compliance_checks(
        triage_output=bad_triage,
        retrieved_section_ids={"REG-E-101"},
        redaction_result=redaction,
        raw_producer_text='{"rationale": "Ref 123456789"}',
        consumer_notice="Wrong notice without deadline date. Maximum Consumer Liability Cap: $0.00",
        statutory_calc=_sample_statutory(),
        redactor=redactor,
    )
    assert verdict.approved is False
    assert verdict.citation_grounded is False
    assert verdict.risk_tier_compliant is False
    assert verdict.pii_clean is False
    assert verdict.math_consistent is False
    codes = {f.code for f in verdict.findings}
    assert {
        "UNRETRIEVED_CITATION",
        "RISK_TIER_DOWNGRADE_EFT",
        "PII_LEAK_DETECTED",
        "NOTICE_DEADLINE_MISMATCH",
        "NOTICE_LIABILITY_MISMATCH",
    }.issubset(codes)


def test_tiered_hybrid_escalates_on_schema_invalid_open_weight_json() -> None:
    import json

    from adlc_core.router import ThreeTrackRouter
    from adlc_core.router.providers import BaseLLMProvider
    from adlc_core.schemas import LLMRequest, LLMResponse, ModelTrack
    from packs.banking.pack import _validate_triage_json

    class _StubProvider(BaseLLMProvider):
        def __init__(self, name: str, payload: dict[str, object]) -> None:
            super().__init__(model=name, provider_name="stub")
            self._payload = payload

        def invoke(self, request: LLMRequest) -> LLMResponse:
            return LLMResponse(
                content=json.dumps(self._payload),
                model=self.model,
                provider=self.provider_name,
                input_tokens=100,
                output_tokens=40,
                ttft_ms=50.0,
                latency_ms=100.0,
                cost_usd=0.001,
                routed_models=[self.model],
            )

    # Syntactically valid JSON with high confidence, but INVALID enum/missing required fields
    bad_ow = _StubProvider("ow-stub", {"confidence": 0.96, "category": "invalid_category"})
    good_fr = _StubProvider(
        "fr-stub",
        {
            "category": "unauthorized_eft_fraud",
            "confidence": 0.94,
            "abstain": False,
            "risk_tier": "TIER_2",
            "requires_hitl": True,
            "disputed_amount_usd": 480.0,
            "policy_citations": ["REG-E-101"],
            "recommended_action": "draft_provisional_credit_and_escalate",
            "rationale": "Valid escalation recovery.",
        },
    )
    router = ThreeTrackRouter(open_weight_provider=bad_ow, frontier_provider=good_fr)
    resp = router.route(
        track=ModelTrack.TIERED_HYBRID,
        request=LLMRequest(system_prompt="sys", user_prompt="usr"),
        response_validator=_validate_triage_json,
    )
    assert resp.escalated is True
    assert resp.escalation_reason is not None
    assert resp.escalation_reason.startswith("schema_validation_failed:")
    assert _validate_triage_json(resp.content) is None
