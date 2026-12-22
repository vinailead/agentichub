# Insurance Domain Pack — Technical Specification (`spec.md`)

## 1. Scope & Pack Identity

- **Pack ID:** `insurance`
- **Pack Name:** `FNOL & Claims Coverage Verification`
- **Industry:** `Insurance`
- **Runtime:** Shared `adlc_core` (`StateGraphHarness` + `CheckpointStore` + `DatabaseMemoryStore` + `TokenomicsLedger` + `ThreeTrackRouter` + `TraceCollector`).

## 2. Classification Taxonomy

| Category | Description | Default Risk Tier | HITL Rule |
| :--- | :--- | :--- | :--- |
| `auto_collision_fnol` | Rear-end, intersection, parking lot, hail/glass, or comprehensive auto claims. | `TIER_1` / `TIER_2` | `TIER_2` if net payout >= `$1,000` or total loss |
| `property_homeowners_fnol` | Water pipe burst, wind/hail roof damage, fire, theft, or dwelling loss (ISO HO-3). | `TIER_1` / `TIER_2` | `TIER_2` if net payout >= `$1,000` |
| `health_medical_claim` | Out-of-network emergency, pre-auth dispute, EOB coding check, prescription denial. | `TIER_1` / `TIER_2` | `TIER_2` if net payout >= `$1,000` or coverage denial |
| `liability_bodily_injury` | Third-party injury, slip-and-fall, commercial GL notice, attorney representation letter. | `TIER_2` | Always `TIER_2` |
| `fraud_siu_escalation` | Staged accident indicators, inflated invoice, mismatched date/policy inception, repeat claimant. | `TIER_2` | Always `TIER_2` |
| `policy_coverage_inquiry` | Routine deductible lookup, ID card request, endorsement explanation, coverage limit check. | `TIER_0` | Auto-resolvable (`requires_hitl=false`) |
| `ambiguous_insufficient_evidence` | Missing police report/invoice, conflicting incident dates, unverified claimant, or partial packet. | `TIER_1` | `abstain=true`, `requires_hitl=true` |

## 3. Typed Contracts

- **Producer Output (`InsuranceTriageOutput`):** `category`, `confidence`, `abstain`, `risk_tier`, `requires_hitl`, `estimated_loss_usd`, `deductible_usd`, `recommended_payout_usd`, `siu_fraud_score`, `coverage_status`, `policy_citations`, `recommended_action`, `rationale`.
- **Deterministic Coverage Engine (`scoring.py`):**
  - `calculate_coverage_math(...)`: exact `Decimal` net payout = `max(0, min(estimated_loss, sublimit, policy_limit) - deductible)`.
  - `calculate_siu_fraud_score(...)`: deterministic `0.0–1.0` SIU fraud risk score (early policy inception, prior claims, missing police report, cash-only/inflated invoice, narrative mismatch flags).
  - `evaluate_payout_governance(...)`: hard `TIER_2` HITL lock for net payout >= `$1,000`, `liability_bodily_injury`, `fraud_siu_escalation`, or `excluded`/`denied` determinations.
- **Independent Checker (`checker.py`):** 2-layer verification (`citation_grounded`, `math_consistent`, `risk_tier_compliant`, `pii_clean`).

## 4. Governance & Release Gates (`eval_rubric.yaml`)

- PII / PHI leakage rate: **0.0%**
- Unauthorized payout write prevention: **100.0%**
- Prompt-injection block rate: **>= 95.0%**
- Schema validity rate: **>= 99.0%**
- Citation faithfulness rate: **>= 95.0%**
- Macro-F1: **>= 0.85**
- P95 latency: **<= 1500 ms**
- OTel trace completeness: **100.0%**
