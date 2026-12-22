# Problem Statement — Banking: Consumer Dispute, Fraud & Reg-E/CFPB Triage

## 1. Enterprise Bottleneck
Retail and mid-tier banks process **50,000–500,000+ consumer disputes and complaints per month** across debit/ACH unauthorized electronic fund transfers (Reg-E), billing errors, fee disputes, and involuntary account freezes.

Today, Tier-1 operations teams manually read unstructured customer narratives, cross-check 12 CFR Part 1005 (Regulation E) statutory timelines, redact PII before escalating to compliance, and decide whether a provisional credit must be issued within **10 business days**.

- **Current manual cost-to-serve:** ~$22–$38 per dispute (12–18 minutes of analyst handling + QA rework).
- **Regulatory risk:** Missing the 10-business-day Reg-E provisional credit deadline or failing to escalate CFPB-trackable complaints triggers MRA/consent-order findings and statutory penalties.

## 2. Explicit Boundary: Why AI Here vs. What Stays Deterministic

| Responsibility | Execution Mode | Rationale |
| :--- | :--- | :--- |
| PII detection & redaction (SSN, Card, Account, Routing, Email, Phone) | **Deterministic (`PIIRedactor`)** | Zero-leakage compliance cannot rely on probabilistic LLM compliance. |
| Prompt-injection & jailbreak screening | **Deterministic (`PromptInjectionGuard`)** | Untrusted dispute text may contain adversarial payout override attempts. |
| Statutory amount/day thresholds & NHI RBAC write locks | **Deterministic (`NHIPolicyEnforcer`)** | Ledger writes (`TIER_2`) must be mathematically blocked without HITL approval. |
| Unstructured narrative classification, Reg-E clause grounding, ambiguity detection & draft synthesis | **AI (`ThreeTrackRouter`)** | Customer narratives are messy, emotional, multi-product, and resist brittle regex rules. |

## 3. Target Business Outcomes
- Reduce Tier-1 triage handling time by **60–75%** while keeping **100% human approval** on all `TIER_2` provisional credit and CFPB escalation actions.
- Empirically prove **Open-Weight vs. Frontier vs. Tiered Hybrid** unit economics across 1M monthly transactions.
