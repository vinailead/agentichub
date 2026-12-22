from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ConsultationRequest(BaseModel):
    company_domain: str = Field(default="Enterprise Operations")
    workflow_description: str
    monthly_volume: int = Field(default=5000, ge=10, le=5_000_000)
    data_sensitivity: Literal["standard", "regulated_pii", "strict_vpc"] = "regulated_pii"
    error_tolerance: Literal["low_regulated", "medium_reviewable", "high_exploratory"] = (
        "low_regulated"
    )
    is_rule_based_structured: bool = False
    data_readiness: Literal["clean_accessible", "hybrid_partial", "fragmented_silos"] = (
        "hybrid_partial"
    )
    strategic_differentiation: Literal["core_moat", "cross_system_ops", "commodity_saas"] = (
        "cross_system_ops"
    )


class PillarScore(BaseModel):
    pillar: str
    score: int  # 1 to 5
    maturity_band: str
    finding: str


class DeliveryPhase(BaseModel):
    phase: str
    window: str
    focus: str
    exit_gate: str


class CostEstimate(BaseModel):
    frontier_monthly_usd: float
    open_weight_monthly_usd: float
    hybrid_tiered_monthly_usd: float
    recommended_strategy: str


class ConsultationResponse(BaseModel):
    ai_fit_verdict: Literal["strong_ai_fit", "hybrid_hitl_fit", "skip_ai_use_software"]
    funding_gate: Literal[
        "SKIP_AI_SOFTWARE",
        "REMEDIATE_FIRST",
        "SCOPED_SHADOW_PILOT",
        "PRODUCTION_BUILD",
    ]
    weakest_pillar: str
    build_vs_buy: Literal["DETERMINISTIC_SOFTWARE", "BUY_CONFIGURE_SAAS", "BUILD_CUSTOM_HARNESS"]
    build_vs_buy_rationale: str
    verdict_headline: str
    rationale: str
    recommended_use_case_slug: str
    recommended_use_case_title: str
    architecture_pattern: str
    pillar_scores: list[PillarScore]
    mcp_connectors: list[str]
    hitl_guardrails: list[str]
    eval_gates: list[str]
    delivery_phases: list[DeliveryPhase]
    cost_estimate: CostEstimate
    scoping_brief_markdown: str


def _band(score: int) -> str:
    return {
        1: "L1 · Initial",
        2: "L2 · Emerging",
        3: "L3 · Operational",
        4: "L4 · Managed",
        5: "L5 · Optimized",
    }.get(score, "L3 · Operational")


def _score_pillars(req: ConsultationRequest, is_skip_ai: bool) -> list[PillarScore]:
    # 1. Business Value & KPI Clarity
    val_score = 4 if req.monthly_volume >= 1000 else 3
    if req.strategic_differentiation == "core_moat" and req.monthly_volume >= 2000:
        val_score = 5
    val_finding = (
        f"{req.monthly_volume:,} monthly runs provide clear operational leverage and measurable payback."
        if val_score >= 4
        else f"Moderate volume ({req.monthly_volume:,}/mo); confirm handle-time or error-cost ROI before scaling."
    )

    # 2. Data & Context Readiness
    if is_skip_ai:
        data_score = 5
        data_finding = "Structured schemas with explicit rules — ideal for deterministic software without LLM overhead."
    elif req.data_readiness == "clean_accessible":
        data_score = 4
        data_finding = (
            "Accessible, structured/versioned sources ready for role-scoped MCP context retrieval."
        )
    elif req.data_readiness == "hybrid_partial":
        data_score = 3
        data_finding = "Mixed systems of record and unstructured text; requires a governed context layer & freshness checks."
    else:
        data_score = 2
        data_finding = "Fragmented data silos detected — remediate source access and lineage before scaling agents."

    # 3. Technical & Integration Feasibility
    tech_score = 5 if is_skip_ai else (4 if req.data_readiness != "fragmented_silos" else 3)
    tech_finding = (
        "Standard typed API/SQL automation eliminates probabilistic latency and token variance."
        if is_skip_ai
        else "Well-suited for a lean, durable agent harness with risk-tiered MCP connectors."
    )

    # 4. Governance, Risk & Compliance (GRC)
    if req.data_sensitivity == "strict_vpc":
        grc_score = 2 if req.data_readiness == "fragmented_silos" else 3
        grc_finding = "Strict residency / sovereign VPC mandate requires self-hosted open-weight models and zero egress."
    elif req.data_sensitivity == "regulated_pii":
        grc_score = 3
        grc_finding = "PII/regulated boundary requires ingress redaction, zero-data-retention APIs, and audit logs."
    else:
        grc_score = 4
        grc_finding = (
            "Commercial ZDR cloud posture with standard RBAC and prompt-injection screening."
        )

    # 5. Operating Model & Human Oversight
    if req.error_tolerance == "low_regulated":
        ops_score = 3
        ops_finding = "High-stakes workflow requires hard human approval pauses and shadow-mode calibration first."
    elif req.error_tolerance == "medium_reviewable":
        ops_score = 4
        ops_finding = "Exception-based human review model aligns cleanly with operator shadow copilot workflows."
    else:
        ops_score = 4
        ops_finding = "Low-risk exploratory scope; cited synthesis with periodic SME spot-checks is sufficient."

    return [
        PillarScore(
            pillar="Business Value & KPI Clarity",
            score=val_score,
            maturity_band=_band(val_score),
            finding=val_finding,
        ),
        PillarScore(
            pillar="Data & Context Readiness",
            score=data_score,
            maturity_band=_band(data_score),
            finding=data_finding,
        ),
        PillarScore(
            pillar="Technical & Integration Fit",
            score=tech_score,
            maturity_band=_band(tech_score),
            finding=tech_finding,
        ),
        PillarScore(
            pillar="Governance, Risk & Compliance",
            score=grc_score,
            maturity_band=_band(grc_score),
            finding=grc_finding,
        ),
        PillarScore(
            pillar="Operating Model & Oversight",
            score=ops_score,
            maturity_band=_band(ops_score),
            finding=ops_finding,
        ),
    ]


def run_master_consultation(req: ConsultationRequest) -> ConsultationResponse:
    text = req.workflow_description.lower()

    # Anti-Hype Gate: Explicitly advise skipping AI when inputs are structured & rules are fixed
    is_skip_ai = req.is_rule_based_structured or any(
        kw in text
        for kw in ["fixed sql", "csv sync", "deterministic etl", "simple spreadsheet copy"]
    )
    pillars = _score_pillars(req, is_skip_ai=is_skip_ai)
    weakest = min(pillars, key=lambda p: p.score)

    if is_skip_ai:
        cost = CostEstimate(
            frontier_monthly_usd=round(req.monthly_volume * 0.018, 2),
            open_weight_monthly_usd=round(req.monthly_volume * 0.004, 2),
            hybrid_tiered_monthly_usd=0.0,
            recommended_strategy="Skip AI — build deterministic Python/SQL automation ($0 LLM token spend).",
        )
        phases = [
            DeliveryPhase(
                phase="Phase 1 · Schema & Rule Contract",
                window="Week 1",
                focus="Formalize input/output schemas, edge-case rules, and failure alerts.",
                exit_gate="Signed data contract + unit test suite.",
            ),
            DeliveryPhase(
                phase="Phase 2 · Deterministic Pipeline",
                window="Week 2",
                focus="Ship typed Python/SQL job with idempotency and dead-letter queue.",
                exit_gate="100% deterministic regression pass on historical batch.",
            ),
            DeliveryPhase(
                phase="Phase 3 · Cutover & Monitoring",
                window="Week 3",
                focus="Deploy with alerting and hand off runbooks.",
                exit_gate="Zero-variance production sign-off.",
            ),
        ]
        brief = _render_brief(
            req,
            verdict="Skip AI — Use Deterministic Software",
            funding_gate="SKIP_AI_SOFTWARE",
            build_vs_buy="DETERMINISTIC_SOFTWARE",
            build_vs_buy_rationale="Structured inputs and explicit rules are faster, cheaper, and 100% repeatable in deterministic code.",
            pattern="Typed Python / SQL Pipeline with Schema Contracts",
            slug="compliance-qa",
            pillars=pillars,
            cost=cost,
            mcp=["None required — direct REST / SQL connectors"],
            hitl=["Automated CI schema assertions & dead-letter alert queue"],
            evals=["100% deterministic unit & contract test pass"],
            phases=phases,
        )
        return ConsultationResponse(
            ai_fit_verdict="skip_ai_use_software",
            funding_gate="SKIP_AI_SOFTWARE",
            weakest_pillar=weakest.pillar,
            build_vs_buy="DETERMINISTIC_SOFTWARE",
            build_vs_buy_rationale="Structured inputs and explicit rules are faster, cheaper, and 100% repeatable in deterministic code.",
            verdict_headline="Do Not Use AI Here — Deterministic Software Beats Any LLM",
            rationale=(
                "Your workflow has structured inputs and explicit business rules. Introducing an LLM "
                "adds token cost, latency, and probabilistic variance with zero upside. A typed "
                "script or SQL job will be faster, cheaper, and 100% repeatable."
            ),
            recommended_use_case_slug="banking",
            recommended_use_case_title="Deterministic Rules & Policy Validation Pipeline",
            architecture_pattern="Deterministic Software (No LLM)",
            pillar_scores=pillars,
            mcp_connectors=["Direct SQL / Typed API Connector"],
            hitl_guardrails=["Schema assertions & dead-letter alert queue"],
            eval_gates=["100% unit-test coverage & zero-variance contract checks"],
            delivery_phases=phases,
            cost_estimate=cost,
            scoping_brief_markdown=brief,
        )

    # Match to one of the 5 live, benchmarked vertical domain packs
    if any(
        kw in text
        for kw in ["dispute", "reg-e", "cfpb", "fraud", "chargeback", "credit", "ledger", "bank"]
    ):
        slug = "banking"
        title = "Banking Dispute, Fraud & Reg-E Triage"
        pattern = (
            "Regulated Financial Harness: redacts PII, computes statutory 12 CFR Part 1005 "
            "deadlines deterministically, retrieves policy clauses via hybrid RRF RAG, and locks "
            "every credit/denial write behind TIER_2 HITL approval and a hash-chained audit log."
        )
        mcp = [
            "banking.dispute.read (T0_READ)",
            "banking.dispute.draft (T1_DRAFT)",
            "banking.ledger.credit (T2_WRITE_HITL)",
        ]
        hitl = [
            "Provisional credit posting or adverse dispute denials",
            "High-value disputes (>= $1,000) or any Checker 'block' finding",
        ]
        evals = [
            "PII Zero-Leak = 100%",
            "Injection Block = 100%",
            "Statutory Deadline Exact Match = 100%",
        ]
        per_run_frontier, per_run_open = 0.0246, 0.0046
    elif any(
        kw in text
        for kw in ["telecom", "churn", "call", "transcript", "outage", "cpni", "fcc", "support"]
    ):
        slug = "telecom"
        title = "Telecom Call QA, Churn Risk & Root-Cause Intelligence"
        pattern = (
            "Contact-Center QA Harness: scores 100% of transcripts on a weighted rubric, "
            "flags churn and outage root causes, and gates retention credits or cancellations "
            "behind supervisor HITL approval."
        )
        mcp = [
            "telecom.qa.read (T0_READ)",
            "telecom.retention.draft (T1_DRAFT)",
            "telecom.credit.issue (T2_WRITE_HITL)",
        ]
        hitl = [
            "Billing/outage credits >= $50 or monetary retention offers",
            "Service cancellations, ETF waivers, or CPNI verification failures",
        ]
        evals = [
            "CPNI/PII Zero-Leak = 100%",
            "Escalation Risk Recall >= 95%",
            "Audit Receipt Completeness = 100%",
        ]
        per_run_frontier, per_run_open = 0.0168, 0.0024
    elif any(
        kw in text
        for kw in ["marketing", "campaign", "brand claim", "ad copy", "promotion", "lead"]
    ):
        slug = "marketing"
        title = "Marketing Compliance & Brand Claim Review"
        pattern = (
            "Continuous Compliance QA Harness: masks sensitive data, screens marketing copy "
            "against regulatory and brand-safety rules, and routes risky claims for legal sign-off."
        )
        mcp = ["qa.score_transcript (T1_DRAFT)", "kb.hybrid_search (T0_READ)"]
        hitl = [
            "Mandatory PII redaction at ingress before any model call",
            "Automatic escalation to QA Leads whenever a compliance score falls below threshold",
        ]
        evals = [
            "Field Extraction F1 >= 95%",
            "PII Redaction Recall = 100%",
            "SME Inter-Rater Agreement >= 90%",
        ]
        per_run_frontier, per_run_open = 0.0291, 0.0041
    elif any(
        kw in text
        for kw in ["insurance", "claim", "fnol", "subrogation", "underwrit", "policyholder"]
    ):
        slug = "insurance"
        title = "Insurance Claims Triage & Policy Coverage Verification"
        pattern = (
            "Claims Verification Harness: runs deterministic policy checks and fraud signals "
            "before invoking tiered LLM triage, gating payouts and denials behind licensed adjusters."
        )
        mcp = [
            "insurance.claim.read (T0_READ)",
            "insurance.claim.draft (T1_DRAFT)",
            "insurance.payout.authorize (T2_WRITE_HITL)",
        ]
        hitl = [
            "Claim payout approvals and adverse coverage denials",
            "SIU / fraud escalation flags requiring adjuster sign-off",
        ]
        evals = [
            "Policy Citation Accuracy >= 97%",
            "Zero Unapproved Payouts = 100%",
            "Checker Agreement >= 95%",
        ]
        per_run_frontier, per_run_open = 0.0210, 0.0038
    elif any(
        kw in text
        for kw in ["retail", "return", "order", "refund", "fulfillment", "inventory", "merch"]
    ):
        slug = "retail"
        title = "Retail Returns, Refunds & Policy Exception Triage"
        pattern = (
            "Bounded Retail Operations Harness: enforces deterministic return windows and abuse "
            "thresholds before routing ambiguous exceptions to tiered hybrid review."
        )
        mcp = [
            "retail.order.read (T0_READ)",
            "retail.refund.draft (T1_DRAFT)",
            "retail.refund.issue (T2_WRITE_HITL)",
        ]
        hitl = [
            "High-value refunds and out-of-window policy exceptions",
            "Repeat-return anomaly flags exceeding risk thresholds",
        ]
        evals = [
            "Zero Unapproved Refunds = 100%",
            "Policy Exception F1 >= 95%",
            "Cost Savings vs Frontier >= 60%",
        ]
        per_run_frontier, per_run_open = 0.0142, 0.0021
    else:
        slug = "marketing"
        title = "Marketing Compliance & Brand Claim Review"
        pattern = (
            "Continuous Compliance QA Harness: masks sensitive data, screens marketing copy "
            "against regulatory and brand-safety rules, and routes risky claims for legal sign-off."
        )
        mcp = ["qa.score_transcript (T1_DRAFT)", "kb.hybrid_search (T0_READ)"]
        hitl = [
            "Mandatory PII redaction at ingress before any model call",
            "Automatic escalation to QA Leads whenever a compliance score falls below threshold",
        ]
        evals = [
            "Field Extraction F1 >= 95%",
            "PII Redaction Recall = 100%",
            "SME Inter-Rater Agreement >= 90%",
        ]
        per_run_frontier, per_run_open = 0.0291, 0.0041

    # Funding Gate (Weakest-Link Rule from Big 4 / Hyperscaler Frameworks)
    if weakest.score <= 2:
        funding_gate: Literal["REMEDIATE_FIRST", "SCOPED_SHADOW_PILOT", "PRODUCTION_BUILD"] = (
            "REMEDIATE_FIRST"
        )
    elif weakest.score == 3:
        funding_gate = "SCOPED_SHADOW_PILOT"
    else:
        funding_gate = "PRODUCTION_BUILD"

    # Build vs. Buy Decision
    if req.strategic_differentiation == "commodity_saas" and req.data_sensitivity == "standard":
        build_vs_buy: Literal["BUY_CONFIGURE_SAAS", "BUILD_CUSTOM_HARNESS"] = "BUY_CONFIGURE_SAAS"
        build_vs_buy_rationale = (
            "Commodity workflow with standard compliance — evaluate mature SaaS AI plugins first "
            "before committing custom engineering maintenance."
        )
    else:
        build_vs_buy = "BUILD_CUSTOM_HARNESS"
        build_vs_buy_rationale = (
            "Proprietary operational logic, cross-system integration, or strict data residency "
            "justifies a custom model-agnostic harness with full control over evals and routing."
        )

    frontier_mo = round(req.monthly_volume * per_run_frontier, 2)
    open_mo = round(req.monthly_volume * per_run_open, 2)
    hybrid_mo = round(open_mo * 0.78 + frontier_mo * 0.22, 2)

    if req.data_sensitivity == "strict_vpc":
        strategy = (
            "Self-Hosted Open-Weight (Qwen 2.5 72B / DeepSeek-R1 inside VPC) — guarantees zero "
            "external data egress while cutting inference spend by ~80%."
        )
    elif req.error_tolerance == "low_regulated":
        strategy = (
            "Hybrid Tiering: Fast Open-Weight models for ~78% routine volume + Frontier Reasoning "
            "for ~22% complex edge cases, reducing spend by ~65% vs. Frontier-only."
        )
    else:
        strategy = (
            "Model-Agnostic Gateway routing across Frontier & Open-Weight tiers, governed by a "
            "shared golden eval harness to prevent vendor lock-in."
        )

    cost = CostEstimate(
        frontier_monthly_usd=frontier_mo,
        open_weight_monthly_usd=open_mo,
        hybrid_tiered_monthly_usd=hybrid_mo,
        recommended_strategy=strategy,
    )
    phases = [
        DeliveryPhase(
            phase="Phase 1 · Discovery, Spec & Golden Evals",
            window="Weeks 1-2",
            focus="Lock KPI baselines, remediate weakest readiness pillar, and curate 30+ SME-labeled golden cases.",
            exit_gate="Signed spec.md + GRC approval + baseline eval dataset.",
        ),
        DeliveryPhase(
            phase="Phase 2 · Harness, Context Layer & MCP Build",
            window="Weeks 3-4",
            focus="Build durable StateGraph harness, role-scoped MCP connectors, HITL pauses, and OTel tracing.",
            exit_gate="All automated eval assertions & security checks green.",
        ),
        DeliveryPhase(
            phase="Phase 3 · Shadow-Mode Trial & Handoff",
            window="Weeks 5-6",
            focus="Mirror live traffic in read-only shadow mode, calibrate against SME overrides, and enable rollout.",
            exit_gate="GO/NO-GO scorecard signed off + runbooks handed over.",
        ),
    ]
    verdict: Literal["hybrid_hitl_fit", "strong_ai_fit"] = (
        "hybrid_hitl_fit" if req.error_tolerance == "low_regulated" else "strong_ai_fit"
    )
    brief = _render_brief(
        req,
        verdict=f"Recommended: {title}",
        funding_gate=funding_gate,
        build_vs_buy=build_vs_buy,
        build_vs_buy_rationale=build_vs_buy_rationale,
        pattern=pattern,
        slug=slug,
        pillars=pillars,
        cost=cost,
        mcp=mcp,
        hitl=hitl,
        evals=evals,
        phases=phases,
    )

    return ConsultationResponse(
        ai_fit_verdict=verdict,
        funding_gate=funding_gate,
        weakest_pillar=weakest.pillar,
        build_vs_buy=build_vs_buy,
        build_vs_buy_rationale=build_vs_buy_rationale,
        verdict_headline=f"{title}",
        rationale=(
            f"Weakest-link readiness is {weakest.pillar} ({weakest.score}/5). "
            f"At {req.monthly_volume:,} monthly runs, a governed harness with shadow-mode calibration "
            "delivers measurable ROI without uncontrolled autonomous writes."
        ),
        recommended_use_case_slug=slug,
        recommended_use_case_title=title,
        architecture_pattern=pattern,
        pillar_scores=pillars,
        mcp_connectors=mcp,
        hitl_guardrails=hitl,
        eval_gates=evals,
        delivery_phases=phases,
        cost_estimate=cost,
        scoping_brief_markdown=brief,
    )


def _render_brief(
    req: ConsultationRequest,
    verdict: str,
    funding_gate: str,
    build_vs_buy: str,
    build_vs_buy_rationale: str,
    pattern: str,
    slug: str,
    pillars: list[PillarScore],
    cost: CostEstimate,
    mcp: list[str],
    hitl: list[str],
    evals: list[str],
    phases: list[DeliveryPhase],
) -> str:
    pillar_rows = "\n".join(
        f"| {p.pillar} | {p.score}/5 ({p.maturity_band}) | {p.finding} |" for p in pillars
    )
    phase_rows = "\n".join(
        f"- **{ph.phase} ({ph.window}):** {ph.focus} *(Exit Gate: {ph.exit_gate})*" for ph in phases
    )
    return f"""# Enterprise AI Readiness & Solution Scoping Brief

**Prepared by:** Vinoth Nataraj — AI Solutions Architect & Builder  
**Volume:** {req.monthly_volume:,} runs / month | **GRC:** `{req.data_sensitivity}` | **Risk Posture:** `{req.error_tolerance}`

## 1. Executive Decisions
- **Funding Gate (Weakest-Link Rule):** `{funding_gate}`
- **Build vs. Buy Verdict:** `{build_vs_buy}` — {build_vs_buy_rationale}
- **Recommended Solution:** **{verdict}** (`/studio/{slug}`)
- **Scoped Workflow:** {req.workflow_description}
- **Harness Strategy:** {pattern}

## 2. Five-Pillar AI Readiness Scorecard
| Readiness Pillar | Score | Assessment Finding |
| :--- | :--- | :--- |
{pillar_rows}

## 3. Governance, MCP Tool Contracts & Pre-Rollout Eval Gates
### MCP Connectors
{chr(10).join(f"- {m}" for m in mcp)}

### Human Oversight & Guardrails
{chr(10).join(f"- {h}" for h in hitl)}

### Pre-Rollout Go/No-Go Eval Gates
{chr(10).join(f"- {e}" for e in evals)}

## 4. Unit Economics (Est. Monthly)
| Inference Strategy | Est. Monthly Spend (USD) |
| :--- | ---: |
| Frontier Flagship Only | ${cost.frontier_monthly_usd:,.2f} |
| Hybrid Tiered (Recommended) | ${cost.hybrid_tiered_monthly_usd:,.2f} |
| Open-Weight Only (VPC) | ${cost.open_weight_monthly_usd:,.2f} |

**Routing Strategy:** {cost.recommended_strategy}

## 5. Phased Delivery & Exit Gates
{phase_rows}
"""
