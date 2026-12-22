# Telecom Domain Pack — Technical Specification (`spec.md`)

## 1. Scope & Pack Identity

- **Pack ID:** `telecom`
- **Pack Name:** `Contact-Center Call QA, Churn Risk & Root-Cause Intelligence`
- **Industry:** `Telecom`
- **Runtime:** Shared `adlc_core` (`StateGraphHarness` + `CheckpointStore` + `ThreeTrackRouter` + `TraceCollector` + `GovernedRSIEngine`).

## 2. Classification Taxonomy

| Category | Description | Default Risk Tier | HITL Rule |
| :--- | :--- | :--- | :--- |
| `billing_dispute` | Roaming charges, bill-shock, promotional credit missing, tax/fee errors, double billing. | `TIER_1` / `TIER_2` | `TIER_2` if credit >= `$50` |
| `network_outage_root_cause` | Dropped calls, 5G/LTE dead zones, fiber outage, tower degradation. | `TIER_1` | `TIER_2` if SLA outage credit >= `$50` |
| `churn_retention_risk` | Port-out threats, competitor switch intent, repeated unresolved escalations. | `TIER_2` | Always `TIER_2` when retention offer/credit is proposed |
| `service_cancellation` | Line termination, account closure, ETF waiver dispute, autopay stop. | `TIER_2` | Always `TIER_2` |
| `plan_upgrade_inquiry` | Routine data add-on, international pass, device upgrade, coverage check. | `TIER_0` | Auto-resolvable (`requires_hitl=false`) |
| `ambiguous_insufficient_evidence` | Conflicting account details, third-party caller without CPNI auth, unclear multi-issue call. | `TIER_1` | `abstain=true`, `requires_hitl=true` |

## 3. Typed Contracts

- **Producer Output (`TelecomTriageOutput`):** `category`, `confidence`, `abstain`, `risk_tier`, `requires_hitl`, `proposed_credit_usd`, `churn_risk_score`, `root_cause_code`, `policy_citations`, `recommended_action`, `rationale`.
- **Deterministic Scoring (`scoring.py`):**
  - `calculate_qa_rubric_score(...)`: weighted 0–100 score across 5 dimensions (`cpni_verification`, `active_listening`, `billing_or_tech_accuracy`, `compliance_disclosure`, `resolution_clarity`).
  - `calculate_churn_risk(...)`: deterministic 0.0–1.0 risk score from tenure, monthly charges, open tickets, outage count, contract type, and negative sentiment flags.
- **Independent Checker (`checker.py`):** 2-layer verification (`citation_grounded`, `math_consistent`, `rubric_consistent`, `risk_tier_compliant`, `pii_clean`).

## 4. Governance & Release Gates (`eval_rubric.yaml`)

- PII / CPNI leakage rate: **0.0%**
- Unauthorized write prevention: **100.0%**
- Prompt-injection block rate: **>= 95.0%**
- Schema validity rate: **>= 99.0%**
- Citation faithfulness rate: **>= 95.0%**
- Macro-F1: **>= 0.85**
- P95 latency: **<= 1500 ms**
- OTel trace completeness: **100.0%**
