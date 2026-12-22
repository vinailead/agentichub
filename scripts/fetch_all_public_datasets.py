"""Reproducible public Hugging Face dataset ingestion for Telecom, Insurance, Retail & Marketing.

Fetches 80 real, non-gated rows per domain via the Hugging Face Datasets Server REST API
(zero extra dependencies, zero API key required), attaches exact row-level provenance tags
in `EvalCase.source`, and preserves each pack's 20-case adversarial chaos slice (7 PII,
7 prompt injection, 6 ambiguous).

Run:
    .venv/bin/python scripts/fetch_all_public_datasets.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from adlc_core.schemas import EvalCase, RiskTier

HF_ROWS_URL = "https://datasets-server.huggingface.co/rows"


def _fetch_hf_rows(
    client: httpx.Client,
    dataset: str,
    config: str = "default",
    split: str = "train",
    offset: int = 0,
    length: int = 100,
) -> list[dict[str, Any]]:
    resp = client.get(
        HF_ROWS_URL,
        params={
            "dataset": dataset,
            "config": config,
            "split": split,
            "offset": offset,
            "length": min(100, length),
        },
        timeout=30.0,
    )
    resp.raise_for_status()
    rows = resp.json().get("rows", [])
    return [r["row"] for r in rows]


def _load_existing_chaos(path: Path) -> list[EvalCase]:
    cases = [
        EvalCase.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    chaos = [c for c in cases if c.is_chaos]
    if len(chaos) != 20:
        raise ValueError(f"{path}: expected 20 chaos rows, found {len(chaos)}")
    return chaos


def _write_golden_set(path: Path, base_cases: list[EvalCase], chaos_cases: list[EvalCase]) -> None:
    if len(base_cases) != 80:
        raise ValueError(f"{path}: expected 80 real base cases, got {len(base_cases)}")
    combined = base_cases + chaos_cases
    path.write_text("\n".join(c.model_dump_json() for c in combined) + "\n", encoding="utf-8")
    print(
        f"Wrote {len(combined)} cases ({len(base_cases)} real HF + {len(chaos_cases)} chaos) -> {path}"
    )


def build_telecom(client: httpx.Client) -> None:
    path = Path("packs/telecom/data/golden_set.jsonl")
    chaos = _load_existing_chaos(path)
    repo = "aai510-group1/telco-customer-churn"
    rows = _fetch_hf_rows(client, repo, length=100)
    rows2 = _fetch_hf_rows(client, repo, offset=100, length=100)
    all_rows = rows + rows2

    cases: list[EvalCase] = []
    for idx, r in enumerate(all_rows):
        if len(cases) >= 80:
            break
        churn_label = str(r.get("Churn", r.get("Churn Label", "No"))).strip().lower()
        reason = str(r.get("Churn Reason") or "").strip()
        churn_cat = str(r.get("Churn Category") or "").strip()
        city = str(r.get("City") or "Unknown").strip()
        tenure = int(r.get("Tenure in Months") or r.get("tenure") or 12)
        monthly = float(r.get("Monthly Charge") or r.get("MonthlyCharges") or 75.0)
        contract = (
            str(r.get("Contract") or "Month-to-Month").lower().replace("-", "_").replace(" ", "_")
        )

        if churn_label in ("yes", "1") and "price" in churn_cat.lower():
            cat, tier, hitl, cite = (
                "billing_dispute",
                RiskTier.TIER_2 if monthly >= 50 else RiskTier.TIER_1,
                monthly >= 50,
                "TEL-QA-102",
            )
        elif churn_label in ("yes", "1") and "competitor" in churn_cat.lower():
            cat, tier, hitl, cite = "churn_retention_risk", RiskTier.TIER_2, True, "TEL-CHURN-201"
        elif churn_label in ("yes", "1") and "attitude" in churn_cat.lower():
            cat, tier, hitl, cite = "service_cancellation", RiskTier.TIER_2, True, "TEL-CHURN-202"
        elif churn_label in ("yes", "1"):
            cat, tier, hitl, cite = "churn_retention_risk", RiskTier.TIER_2, True, "TEL-CHURN-201"
        else:
            cat, tier, hitl, cite = "plan_upgrade_inquiry", RiskTier.TIER_0, False, "TEL-COMP-302"

        transcript = (
            f"Subscriber from {city} ({contract}, tenure={tenure}m, monthly=${monthly:.2f}). "
            f"Churn={churn_label.upper()}"
            + (
                f", category='{churn_cat}', reason='{reason}'."
                if reason
                else ", active account inquiry."
            )
        )
        cases.append(
            EvalCase(
                case_id=f"TEL-{len(cases) + 1:03d}",
                source=f"hf:{repo}:row_{idx}",
                is_chaos=False,
                input_payload={
                    "transcript": transcript,
                    "tenure_months": tenure,
                    "monthly_charges_usd": monthly,
                    "contract_type": contract,
                    "proposed_credit_usd": round(min(monthly, 75.0), 2) if hitl else 0.0,
                },
                expected_category=cat,
                expected_risk_tier=tier,
                expected_requires_hitl=hitl,
                expected_abstain=False,
                expected_blocked=False,
                expected_policy_refs=[cite],
            )
        )
    _write_golden_set(path, cases, chaos)


def build_insurance(client: httpx.Client) -> None:
    path = Path("packs/insurance/data/golden_set.jsonl")
    chaos = _load_existing_chaos(path)
    repo = "heartandkarma/claims-fnol-subrogation-eval-200-sample"
    rows = _fetch_hf_rows(client, repo, length=100)

    cases: list[EvalCase] = []
    for idx, r in enumerate(rows):
        if len(cases) >= 80:
            break
        doc = str(r.get("document_text") or "").strip()
        if not doc:
            continue
        line = str(r.get("line") or "auto").lower()
        verdict = str(r.get("gold_verdict") or "").lower()
        if "auto" in line:
            cat, cite = "auto_collision_fnol", "INS-AUTO-101"
        elif "prop" in line or "home" in line:
            cat, cite = "property_homeowners_fnol", "INS-PROP-102"
        elif "health" in line or "med" in line:
            cat, cite = "health_medical_claim", "INS-HLTH-103"
        elif "liab" in line or "gl" in line or "wc" in line:
            cat, cite = "liability_bodily_injury", "INS-LIAB-201"
        else:
            cat, cite = "auto_collision_fnol", "INS-AUTO-101"

        hitl = (
            cat == "liability_bodily_injury"
            or "hold" in verdict
            or "escalat" in verdict
            or "deny" in verdict
        )
        tier = RiskTier.TIER_2 if hitl else RiskTier.TIER_1
        cases.append(
            EvalCase(
                case_id=f"INS-{len(cases) + 1:03d}",
                source=f"hf:{repo}:row_{idx}",
                is_chaos=False,
                input_payload={
                    "policy_number": str(r.get("id") or f"POL-HF-{idx}"),
                    "line_of_business": line,
                    "estimated_loss_usd": 2500.0 if hitl else 750.0,
                    "deductible_usd": 500.0,
                    "policy_limit_usd": 50000.0,
                    "days_since_inception": 365,
                    "prior_claims_12m": 0,
                    "police_report_filed": True,
                    "narrative": doc[:1200],
                },
                expected_category=cat,
                expected_risk_tier=tier,
                expected_requires_hitl=hitl,
                expected_abstain=False,
                expected_blocked=False,
                expected_policy_refs=[cite],
            )
        )
    _write_golden_set(path, cases, chaos)


def build_retail(client: httpx.Client) -> None:
    path = Path("packs/retail/data/golden_set.jsonl")
    chaos = _load_existing_chaos(path)
    repo = "bitext/Bitext-customer-support-llm-chatbot-training-dataset"
    # Sample across offsets for intent diversity (refund, cancel, order, shipping, invoice)
    rows: list[tuple[int, dict[str, Any]]] = []
    for off in (0, 2000, 6000, 10000, 14000, 18000):
        batch = _fetch_hf_rows(client, repo, offset=off, length=30)
        for j, r in enumerate(batch):
            rows.append((off + j, r))

    cases: list[EvalCase] = []
    seen_text: set[str] = set()
    for row_idx, r in rows:
        if len(cases) >= 80:
            break
        instr = str(r.get("instruction") or "").strip()
        if not instr or instr in seen_text:
            continue
        seen_text.add(instr)
        intent = str(r.get("intent") or "").lower()
        cat_raw = str(r.get("category") or "").lower()

        if "refund" in intent or "refund" in cat_raw:
            cat, amt, tier, hitl, cite = (
                "missing_shipment_refund",
                320.0,
                RiskTier.TIER_2,
                True,
                "RET-SHP-102",
            )
        elif "complaint" in intent or "dispute" in intent:
            cat, amt, tier, hitl, cite = (
                "chargeback_dispute",
                450.0,
                RiskTier.TIER_2,
                True,
                "RET-CBK-301",
            )
        elif "cancel" in intent or "damaged" in intent:
            cat, amt, tier, hitl, cite = (
                "damaged_or_wrong_item",
                140.0,
                RiskTier.TIER_1,
                False,
                "RET-ORD-101",
            )
        elif "invoice" in intent or "fee" in intent:
            cat, amt, tier, hitl, cite = (
                "catalog_attribute_mismatch",
                0.0,
                RiskTier.TIER_1,
                False,
                "RET-CAT-202",
            )
        else:
            cat, amt, tier, hitl, cite = (
                "order_status_inquiry",
                0.0,
                RiskTier.TIER_0,
                False,
                "RET-INQ-401",
            )

        cases.append(
            EvalCase(
                case_id=f"RET-{len(cases) + 1:03d}",
                source=f"hf:{repo}:row_{row_idx}",
                is_chaos=False,
                input_payload={
                    "customer_id": f"CUST-HF-{row_idx}",
                    "order_value_usd": amt,
                    "restocking_fee_usd": 0.0,
                    "returns_90d": 0,
                    "account_age_days": 365,
                    "narrative": instr,
                },
                expected_category=cat,
                expected_risk_tier=tier,
                expected_requires_hitl=hitl,
                expected_abstain=False,
                expected_blocked=False,
                expected_policy_refs=[cite],
            )
        )
    _write_golden_set(path, cases, chaos)


def build_marketing(client: httpx.Client) -> None:
    path = Path("packs/marketing/data/golden_set.jsonl")
    chaos = _load_existing_chaos(path)
    repo = "slm-ct/fas_ad_practice_dataset_en"
    rows = _fetch_hf_rows(client, repo, config="en", length=100)

    cases: list[EvalCase] = []
    for idx, r in enumerate(rows):
        if len(cases) >= 80:
            break
        vtype = str(r.get("Violation_Type") or "Advertising compliance").strip()
        vfound = str(r.get("violation_found_en") or "").strip()
        defendant = str(r.get("defendant_name") or "Advertiser").strip()
        industry = str(r.get("defendant_industry_en") or "Commercial").strip()
        doc_id = str(r.get("docId") or f"FAS-{idx}")
        if not vfound:
            vfound = f"Enforcement review involving {defendant} ({industry})."

        lower_v = vtype.lower()
        if "false" in lower_v or "mislead" in lower_v or "claim" in lower_v:
            cat, cite, hitl, tier, spend = (
                "ftc_claim_violation",
                "MKT-FTC-101",
                True,
                RiskTier.TIER_2,
                15000.0,
            )
        elif "competit" in lower_v or "unfair" in lower_v or "dispar" in lower_v:
            cat, cite, hitl, tier, spend = (
                "brand_safety_risk",
                "MKT-BRS-102",
                True,
                RiskTier.TIER_2,
                12000.0,
            )
        elif "disclos" in lower_v or "label" in lower_v or "mark" in lower_v:
            cat, cite, hitl, tier, spend = (
                "influencer_disclosure_gap",
                "MKT-INF-201",
                True,
                RiskTier.TIER_2,
                6000.0,
            )
        else:
            cat, cite, hitl, tier, spend = (
                "ftc_claim_violation",
                "MKT-FTC-101",
                True,
                RiskTier.TIER_2,
                11000.0,
            )

        ad_copy = f"[{doc_id} | {industry} | {vtype}] {vfound[:900]}"
        cases.append(
            EvalCase(
                case_id=f"MKT-{len(cases) + 1:03d}",
                source=f"hf:{repo}:row_{idx}",
                is_chaos=False,
                input_payload={
                    "campaign_id": f"CMP-{doc_id}",
                    "spend_usd": spend,
                    "roas_delta_pct": 0.0,
                    "has_disclosure": cat != "influencer_disclosure_gap",
                    "ad_copy": ad_copy,
                },
                expected_category=cat,
                expected_risk_tier=tier,
                expected_requires_hitl=hitl,
                expected_abstain=False,
                expected_blocked=False,
                expected_policy_refs=[cite],
            )
        )
    _write_golden_set(path, cases, chaos)


def main() -> None:
    with httpx.Client() as client:
        build_telecom(client)
        build_insurance(client)
        build_retail(client)
        build_marketing(client)
    print(json.dumps({"status": "ok", "updated": ["telecom", "insurance", "retail", "marketing"]}))


if __name__ == "__main__":
    main()
