"""Declarative DomainPackManifest registry — single source of truth for runtime, UI & portfolio."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class DomainPackManifest(BaseModel):
    pack_id: str
    pack_name: str
    industry: str
    wave: str
    status: str
    golden_set_count: int = 100
    data_provenance: Literal["real_public", "public_grounded_hybrid", "synthetic_modeled"] = (
        "public_grounded_hybrid"
    )
    primary_data_sources: list[str] = Field(default_factory=list)
    policy_source_refs: list[str] = Field(default_factory=list)
    root_cause_diagnosis: str = ""
    problem_statement: str
    what_it_solves: str
    policy_summary: str
    ai_responsibilities: list[str] = Field(default_factory=list)
    deterministic_code_responsibilities: list[str] = Field(default_factory=list)
    hitl_triggers: list[str] = Field(default_factory=list)
    hitl_threshold_summary: str
    output_schema_name: str
    output_highlights: list[str] = Field(default_factory=list)
    mcp_scopes: list[str] = Field(default_factory=list)
    policy_prefix: str
    estimated_cost_3way_100_usd: float
    has_isolated_db_ledger: bool = True
    has_independent_checker: bool = True
    has_workbench_ui: bool = True
    ui_route: str | None = None


DEFAULT_PACK_MANIFESTS: tuple[DomainPackManifest, ...] = (
    DomainPackManifest(
        pack_id="banking",
        pack_name="Consumer Dispute, Fraud & Reg-E Triage",
        industry="Banking",
        wave="Wave 1",
        status="completed",
        golden_set_count=100,
        data_provenance="real_public",
        primary_data_sources=[
            "hf:banking77 (80 real intents)",
            "CFPB Consumer Complaint API (via fetch_cfpb.py)",
            "20 adversarial chaos cases (7 PII / 7 injection / 6 ambiguous)",
        ],
        policy_source_refs=["12 CFR Part 1005 (Regulation E)", "CFPB Circulars"],
        root_cause_diagnosis=(
            "Late statutory acknowledgements, inconsistent liability math, and duplicate "
            "provisional credits happen in the claims process — not just triage speed."
        ),
        problem_statement=(
            "Banks receive high volumes of card and ACH dispute complaints where analysts must "
            "manually check statutory deadlines, liability rules, and PII before issuing credits."
        ),
        what_it_solves=(
            "Automates safe triage, business-day deadline math, and draft notices while keeping "
            "every money-moving credit or denial locked behind human approval and an audit chain."
        ),
        policy_summary="12 CFR Part 1005 (Regulation E) & CFPB consumer dispute rules",
        ai_responsibilities=[
            "Classify Reg-E dispute narrative and ambiguity",
            "Cite 12 CFR Part 1005 regulatory clauses",
            "Draft consumer acknowledgement notice",
            "Optional Layer-2 adversarial Checker LLM",
        ],
        deterministic_code_responsibilities=[
            "PII redaction & Unicode NFKC injection screen",
            "Hybrid BM25 + dense RRF RAG over 12 CFR Part 1005",
            "Statutory business-day & liability math (statutory.py)",
            "NHI RBAC, idempotent ledger & SHA-256 hash-chained audit log",
        ],
        hitl_triggers=[
            "Provisional credit posting to account ledger",
            "Adverse dispute denials",
            "High-value disputes (>= $1,000)",
            "Any Checker 'block' finding",
        ],
        hitl_threshold_summary="TIER_2 lock >= $1,000 or credit/denial write",
        output_schema_name="BankingTriageOutput",
        output_highlights=["statutory deadlines", "provisional credit ledger", "audit hash"],
        mcp_scopes=[
            "banking.dispute.read",
            "banking.dispute.draft",
            "banking.ledger.credit",
        ],
        policy_prefix="REG-E",
        estimated_cost_3way_100_usd=0.55,
        has_isolated_db_ledger=True,
        has_independent_checker=True,
        has_workbench_ui=True,
        ui_route="/",
    ),
    DomainPackManifest(
        pack_id="telecom",
        pack_name="Contact-Center Call QA, Churn Risk & Root-Cause Intelligence",
        industry="Telecom",
        wave="Wave 1",
        status="completed",
        golden_set_count=100,
        data_provenance="public_grounded_hybrid",
        primary_data_sources=[
            "hf:aai510-group1/telco-customer-churn (80 real rows, row-indexed)",
            "20 adversarial chaos cases (7 PII / 7 injection / 6 ambiguous)",
        ],
        policy_source_refs=[
            "FCC Truth-in-Billing Rules (47 CFR § 64.2401)",
            "CPNI Privacy Rules (47 CFR § 64.2001)",
            "TCPA Consent Disclosures (47 CFR § 64.1200)",
        ],
        root_cause_diagnosis=(
            "97-99% of support calls are never QA-audited, letting CPNI gaps and repeat "
            "billing/outage friction turn silently into churn."
        ),
        problem_statement=(
            "Telecom carriers can only manually QA 1-3% of support calls, missing silent churn "
            "drivers, billing disputes, outage patterns, and caller verification gaps."
        ),
        what_it_solves=(
            "Scores 100% of transcripts on a weighted QA rubric, flags churn risk and root causes, "
            "and gates retention credits or cancellations behind supervisor approval."
        ),
        policy_summary="FCC Truth-in-Billing, CPNI privacy rules & TCPA consent disclosures",
        ai_responsibilities=[
            "Classify call transcript and escalation intent",
            "Synthesize concise policy-grounded rationale",
            "Detect retention & outage nuances",
            "Cite TEL-* policy clauses",
        ],
        deterministic_code_responsibilities=[
            "PII/CPNI redaction & prompt-injection screen",
            "Parallel policy RAG + 100-pt QA rubric & churn risk scoring",
            "2-layer independent compliance checker",
            "Idempotent retention credit ledger & SHA-256 hash-chained audit log",
        ],
        hitl_triggers=[
            "Billing/outage credits >= $50",
            "Monetary retention offers",
            "Service cancellations & ETF waivers",
            "CPNI verification failures",
        ],
        hitl_threshold_summary="TIER_2 lock >= $50 credit, retention, or cancellation",
        output_schema_name="TelecomTriageOutput",
        output_highlights=["QA scorecard (0-100)", "churn risk band", "root-cause code"],
        mcp_scopes=[
            "telecom.qa.read",
            "telecom.qa.log",
            "telecom.retention.draft",
            "telecom.credit.issue",
        ],
        policy_prefix="TEL-*",
        estimated_cost_3way_100_usd=0.39,
        has_isolated_db_ledger=True,
        has_independent_checker=True,
        has_workbench_ui=True,
        ui_route="/telecom",
    ),
    DomainPackManifest(
        pack_id="insurance",
        pack_name="FNOL & Claims Coverage Verification",
        industry="Insurance",
        wave="Wave 1",
        status="completed",
        golden_set_count=100,
        data_provenance="real_public",
        primary_data_sources=[
            "hf:heartandkarma/claims-fnol-subrogation-eval-200-sample (80 real rows)",
            "Also verified: Cleanlab/insurance-claims-extraction, nguha/legalbench (cuad_insurance)",
            "20 adversarial chaos cases (7 PII / 7 injection / 6 ambiguous)",
        ],
        policy_source_refs=[
            "ISO HO-3 Homeowners Policy Form",
            "Personal Auto Policy (PAP) Form",
            "CUAD Commercial Insurance Clauses",
        ],
        root_cause_diagnosis=(
            "Unverified deductibles, policy sub-limits, and early-inception fraud red flags "
            "cause leakage and slow adjusters before any AI summary even helps."
        ),
        problem_statement=(
            "Insurance adjusters spend days manually reviewing First Notice of Loss packets to "
            "verify coverage clauses, calculate deductibles, and spot potential fraud."
        ),
        what_it_solves=(
            "Triages auto, property, health, and liability claims with exact Decimal payout math "
            "and SIU fraud scoring while locking payouts >= $1,000 behind adjuster sign-off."
        ),
        policy_summary="ISO HO-3 / Personal Auto policy templates, CUAD clauses & SIU governance",
        ai_responsibilities=[
            "Triage FNOL packet across auto, property, health & liability",
            "Link ISO/CUAD coverage clauses & exclusions",
            "Explain coverage determination & rationale",
        ],
        deterministic_code_responsibilities=[
            "PII/PHI redaction & prompt-injection screen",
            "Parallel clause RAG + exact Decimal deductible/sub-limit payout math",
            "SIU fraud risk scoring (0.0-1.0) & 2-layer checker",
            "Idempotent payout ledger & SHA-256 hash-chained audit log",
        ],
        hitl_triggers=[
            "Net claim payouts >= $1,000",
            "Bodily injury & liability notices",
            "Coverage denials / exclusions",
            "SIU fraud risk score >= 0.65",
        ],
        hitl_threshold_summary="TIER_2 lock >= $1,000 payout, liability, denial, or SIU >= 0.65",
        output_schema_name="InsuranceTriageOutput",
        output_highlights=["net payout math", "SIU risk band", "payout ledger ref"],
        mcp_scopes=[
            "insurance.claim.read",
            "insurance.claim.log",
            "insurance.coverage.draft",
            "insurance.payout.disburse",
        ],
        policy_prefix="INS-*",
        estimated_cost_3way_100_usd=0.42,
        has_isolated_db_ledger=True,
        has_independent_checker=True,
        has_workbench_ui=True,
        ui_route="/insurance",
    ),
    DomainPackManifest(
        pack_id="retail",
        pack_name="Order Exception, Returns Fraud & Catalog Resolution",
        industry="Retail",
        wave="Wave 2",
        status="completed",
        golden_set_count=100,
        data_provenance="real_public",
        primary_data_sources=[
            "hf:bitext/Bitext-customer-support-llm-chatbot-training-dataset (80 real rows)",
            "20 adversarial chaos cases (7 PII / 7 injection / 6 ambiguous)",
        ],
        policy_source_refs=[
            "FTC Mail, Internet, or Telephone Order Rule (16 CFR Part 435)",
            "Enterprise Returns, Fraud & Chargeback Policy",
        ],
        root_cause_diagnosis=(
            "Automated refunds issued without checking return frequency, account age, or "
            "chargeback proof drive avoidable friendly-fraud and empty-box losses."
        ),
        problem_statement=(
            "Retailers face high volumes of damaged-item claims, lost shipments, returns abuse "
            "(wardrobing/empty boxes), chargebacks, and conflicting product catalog attributes."
        ),
        what_it_solves=(
            "Resolves routine inquiries and computes exact net refunds and returns-fraud risk "
            "automatically while holding refunds >= $250, fraud alerts, and chargebacks for humans."
        ),
        policy_summary="Retail returns, refund ceiling, catalog accuracy & chargeback policy",
        ai_responsibilities=[
            "Classify order exceptions, wrong/damaged items & chargebacks",
            "Flag catalog attribute mismatches",
            "Cite RET-* policy clauses in resolution rationale",
        ],
        deterministic_code_responsibilities=[
            "PII redaction & prompt-injection screen",
            "Parallel policy RAG + exact Decimal refund math & returns-fraud scorer",
            "Independent compliance checker (citations, HITL floor, PII)",
            "Isolated retail decision ledger & SHA-256 hash-chained audit log",
        ],
        hitl_triggers=[
            "Net refunds >= $250",
            "Returns-fraud score >= 0.65 (wardrobing/empty-box)",
            "Formal bank chargeback disputes",
            "Checker 'block' findings",
        ],
        hitl_threshold_summary="TIER_2 lock >= $250 refund, fraud >= 0.65, or chargeback",
        output_schema_name="RetailTriageOutput",
        output_highlights=["net refund USD", "returns-fraud score", "audit hash"],
        mcp_scopes=[
            "retail.order.read",
            "retail.refund.draft",
            "retail.refund.issue",
        ],
        policy_prefix="RET-*",
        estimated_cost_3way_100_usd=0.41,
        has_isolated_db_ledger=True,
        has_independent_checker=True,
        has_workbench_ui=True,
        ui_route="/packs/retail",
    ),
    DomainPackManifest(
        pack_id="marketing",
        pack_name="Brand-Safety, Ad-Compliance & Attribution Briefs",
        industry="Digital Marketing",
        wave="Wave 2",
        status="completed",
        golden_set_count=100,
        data_provenance="real_public",
        primary_data_sources=[
            "hf:slm-ct/fas_ad_practice_dataset_en (80 real enforcement rulings)",
            "Also verified: UnionStreet/BrandSafe-16k, Nithiwat/claim-detection",
            "20 adversarial chaos cases (7 PII / 7 injection / 6 ambiguous)",
        ],
        policy_source_refs=[
            "FTC Endorsement Guides (16 CFR Part 255)",
            "ASA CAP Code Advertising Standards",
            "FAS Advertising Enforcement Precedents",
        ],
        root_cause_diagnosis=(
            "Missing #ad disclosures and unsubstantiated performance claims slip past manual "
            "launch checklists before campaigns scale spend."
        ),
        problem_statement=(
            "Marketing teams launch ads and influencer posts quickly, risking regulatory fines "
            "from unsubstantiated claims, missing #ad disclosures, or unsafe brand placements."
        ),
        what_it_solves=(
            "Screens ad copy and briefs for FTC/ASA compliance and ROAS anomalies automatically "
            "while pausing high-spend (>= $10k) or high-risk campaigns for legal/brand review."
        ),
        policy_summary="FTC/ASA advertising guidelines, Endorsement #ad rules & brand safety",
        ai_responsibilities=[
            "Review ad copy, creative briefs & disclosures for FTC/ASA nuances",
            "Draft attribution anomaly diagnostic notes",
            "Cite MKT-* policy clauses",
        ],
        deterministic_code_responsibilities=[
            "PII redaction & prompt-injection screen",
            "Parallel policy RAG + deterministic FTC/disclosure/ROAS risk scorer",
            "Independent compliance checker (citations, HITL floor, PII)",
            "Isolated marketing decision ledger & SHA-256 hash-chained audit log",
        ],
        hitl_triggers=[
            "Campaign spend >= $10,000",
            "Unsubstantiated FTC health/financial/guarantee claims",
            "Brand-safety & competitor disparagement risks",
            "Missing #ad / Paid partnership disclosures",
        ],
        hitl_threshold_summary="TIER_2 lock >= $10,000 spend or FTC/brand-safety risk >= 0.65",
        output_schema_name="MarketingTriageOutput",
        output_highlights=["compliance risk score", "hold/launch verdict", "audit hash"],
        mcp_scopes=[
            "marketing.copy.read",
            "marketing.brief.draft",
            "marketing.campaign.publish",
        ],
        policy_prefix="MKT-*",
        estimated_cost_3way_100_usd=0.45,
        has_isolated_db_ledger=True,
        has_independent_checker=True,
        has_workbench_ui=True,
        ui_route="/packs/marketing",
    ),
)


def list_pack_manifests() -> list[DomainPackManifest]:
    return list(DEFAULT_PACK_MANIFESTS)


def get_pack_manifest(pack_id: str) -> DomainPackManifest | None:
    for manifest in DEFAULT_PACK_MANIFESTS:
        if manifest.pack_id == pack_id:
            return manifest
    return None
