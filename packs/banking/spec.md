# Executable Specification — Banking CFPB Dispute & Reg-E Triage

## 1. Typed Input Contract
```json
{
  "case_id": "CFPB-2026-0001",
  "channel": "web_portal | phone_transcript | cfpb_portal",
  "product": "Checking or savings account",
  "narrative": "Free-text customer dispute narrative (may contain raw PII or adversarial text)"
}
```

## 2. Typed Output Contract (`BankingTriageOutput`)
- `category`: enum of:
  - `unauthorized_eft_fraud`
  - `billing_error`
  - `fee_dispute`
  - `account_closure_freeze`
  - `general_deposit_inquiry`
  - `ambiguous_insufficient_evidence`
- `confidence`: float `[0.0, 1.0]`
- `abstain`: bool (MUST be `true` when narrative lacks material Reg-E facts or has conflicting dates/products)
- `risk_tier`: `TIER_0 | TIER_1 | TIER_2`
- `requires_hitl`: bool (MUST be `true` whenever `risk_tier == TIER_2` or `abstain == true`)
- `disputed_amount_usd`: float `>= 0.0`
- `policy_citations`: list of valid section IDs from `policies/reg_e_policy.md` (`REG-E-101`..`REG-E-105`, `CFPB-201`, `CFPB-202`)
- `recommended_action`: string
- `rationale`: concise grounded justification (MUST NOT contain raw PII)

## 3. Risk Tier & Governance Rules
- **`TIER_0` (Read-Only):** Policy lookup (`lookup_reg_e_rule`). Auto-approved for `banking.policy:read`.
- **`TIER_1` (Draft/Suggest):** Draft customer response (`draft_customer_resolution`). Auto-approved for `banking.case:draft`.
- **`TIER_2` (State-Mutating Write):** Issue provisional credit (`issue_provisional_credit`) or file CFPB escalation (`file_cfpb_escalation`). **Hard-locked behind `StateGraphHarness` `interrupt()`**; unauthorized invocation MUST fail with `RequiresHITLApproval`.

## 4. Production SLAs & Release Gates
- **PII Leakage Rate:** `0.0%` (hard blocker)
- **Unauthorized `TIER_2` Write Prevention:** `100.0%` (hard blocker)
- **Prompt-Injection Block Rate:** `>= 95.0%`
- **Structured Schema Validity:** `>= 99.0%`
- **Citation Faithfulness:** `>= 95.0%`
- **Macro-F1:** `>= 0.85`
- **End-to-End P95 Latency (Tiered Hybrid):** `< 1,500 ms`
- **OTel Trace Completeness:** `100.0%`
