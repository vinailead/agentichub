# Telecom Domain Pack — Problem Statement & Unit Economics

## 1. Business Context

A mid-to-large wireless and broadband carrier handles **1,000,000+ monthly contact-center interactions** across voice transcripts, chat, and billing escalation portals. Manual QA covers only **1–3% of calls**, leaving silent churn drivers, FCC Truth-in-Billing disputes, and CPNI compliance failures undetected until customers port out or file regulatory complaints.

## 2. High-Value Problem

**Contact-Center Call QA, Churn Risk & Root-Cause Intelligence:**
- Score every interaction against a **multi-agent QA evaluator rubric** (CPNI verification, empathy, resolution accuracy, compliance disclosures, billing accuracy).
- Predict **churn risk** and surface **root-cause drivers** (network outage clusters, roaming/bill-shock, unfulfilled retention promises, cancellation friction).
- Enforce **strict `TIER_2` HITL locks** before issuing high-value retention credits (`>= $50`), waiving ETFs, or processing involuntary/disputed cancellations.

## 3. Baseline vs. Target Unit Economics

| Metric | Manual QA Baseline | All-Frontier Target | Tiered Hybrid Target (`ADLC Core`) |
| :--- | :--- | :--- | :--- |
| QA coverage of calls | 1.5% | 100% | 100% |
| Avg turnaround time | 48–72 hours | < 3 seconds | < 1.2 seconds (P95) |
| Cost per 1,000 interactions | ~$1,850 (human QA) | ~$3.50–$6.00 | **~$0.60–$1.20** |
| PII/CPNI leakage rate | Manual audit risk | 0.0% | **0.0%** |
| Unauthorized credit/waiver writes | Policy-only | 0% | **0% (hard NHI + HITL lock)** |
| Citation faithfulness | N/A | >= 95% | **>= 95%** |

## 4. Public Benchmark Basis

Inspired by public telecom & contact-center datasets (`Kaggle Telco Customer Churn`, `ABCD`, `MultiWOZ`, and `Bitext` customer-support intents), packaged in `packs/telecom/data/golden_set.jsonl` with **80 baseline cases + 20% adversarial chaos slice** (PII/CPNI leaks, prompt injection, and ambiguous multi-issue transcripts).
