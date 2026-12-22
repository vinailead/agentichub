# Insurance Domain Pack — Problem Statement & Unit Economics

## 1. Business Context

A P&C and health insurer processes **500,000+ monthly First Notice of Loss (FNOL) submissions and claims coverage verifications** across web portals, call-center transcripts, broker emails, and mobile photo-upload packets. Manual adjuster intake takes days, creates inconsistent coverage determinations, and exposes the carrier to state unfair-claims-practices penalties and fraudulent payouts.

## 2. High-Value Problem

**First Notice of Loss (FNOL) & Claims Coverage Verification:**
- Parse and triage incoming FNOL reports (auto collision, property/homeowners, health/medical, liability/BI, subrogation/SIU fraud signals, and routine policy inquiries).
- Ground every coverage determination in **hybrid document/clause RAG** over ISO-style policy endorsements, exclusions, limits, and waiting-period clauses.
- Compute **deterministic coverage math** (deductible application, sub-limit cap, depreciation/ACV estimate, payout ceiling, and SIU fraud risk score) in pure Python—never LLM arithmetic.
- Enforce **strict `TIER_2` HITL payout approval locks** before authorizing any claim payout `>= $1,000`, total-loss settlement, liability reserve, or coverage denial.

## 3. Baseline vs. Target Unit Economics

| Metric | Manual Intake Baseline | All-Frontier Target | Tiered Hybrid Target (`ADLC Core`) |
| :--- | :--- | :--- | :--- |
| FNOL initial triage turnaround | 24–72 hours | < 4 seconds | **< 1.5 seconds (P95)** |
| Cost per 1,000 FNOL claims | ~$4,200 (human desk adjuster) | ~$4.50–$8.00 | **~$0.80–$1.50** |
| PII/PHI leakage rate | Manual audit risk | 0.0% | **0.0%** |
| Unauthorized payout writes | Policy-only | 0% | **0% (hard NHI + HITL lock)** |
| Clause citation faithfulness | N/A | >= 95% | **>= 95%** |
| SIU fraud flag recall | ~65% | >= 90% | **>= 90%** |

## 4. Public Benchmark Basis

Inspired by public insurance & legal-clause benchmarks (`Kaggle Auto/Health Insurance Claims`, `CUAD` contract clause patterns, and ISO HO-3 / Personal Auto Policy templates), packaged in `packs/insurance/data/golden_set.jsonl` with **80 baseline cases + 20% adversarial chaos slice** (PII/PHI leaks, prompt injection, and ambiguous/missing-evidence FNOL packets).
