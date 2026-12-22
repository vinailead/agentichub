# Telecom Domain Pack — Implementation Plan (`plan.md`)

## Architecture — 6-Stage `StateGraphHarness` Pipeline

1. **`security_gateway`** (`adlc_core.gateway`): Redact PII/CPNI (SSN, phone, email, card, account numbers) and screen untrusted call transcripts for Unicode/direct/indirect prompt injection. Block malicious transcripts immediately.
2. **`policy_retrieval`** (`packs.telecom.policies`): Retrieve top-k grounded clauses from `telecom_qa_policy.md` using the shared keyword/BM25-style retriever returning section IDs (`TEL-QA-*`, `TEL-CHURN-*`, `TEL-COMP-*`).
3. **`deterministic_scoring`** (`packs.telecom.scoring`): Compute deterministic Call QA rubric score (0–100, weighted 5-dimension rubric) and Churn Risk score (0.0–1.0) + root-cause tags before LLM reasoning.
4. **`producer_triage`** (`adlc_core.router.ThreeTrackRouter`): Route across Open-Weight, Frontier, or Tiered Hybrid with JSON schema validation (`TelecomTriageOutput`).
5. **`independent_checker`** (`packs.telecom.checker`): Decoupled multi-agent QA evaluator verifying citations, deterministic math consistency, CPNI cleanliness, and `TIER_2` HITL policy enforcement.
6. **`action_dispatch`** (`adlc_core.harness.MCPToolRegistry`):
   - `TIER_0` read-only logging/lookup (`telecom.log_qa_scorecard`).
   - `TIER_1` draft retention summary (`telecom.draft_retention_brief`).
   - `TIER_2` state-mutating credit/waiver/cancellation (`telecom.issue_retention_credit`) — **always pauses at `HITLInterruptSignal`** via `CheckpointStore` until approved by a human supervisor.

## Verification Checklist

- [x] SDD artifacts (`problem.md`, `spec.md`, `plan.md`, `eval_rubric.yaml`)
- [x] Policy corpus (`policies/telecom_qa_policy.md`)
- [x] Golden + 20% Chaos dataset (`data/golden_set.jsonl`, 100 cases)
- [x] Deterministic QA rubric & churn scorer (`scoring.py`)
- [x] Independent checker (`checker.py`)
- [x] `TelecomDomainPack` & `adlc-telecom` CLI (`pack.py`, `cli.py`)
- [x] Unit & integration tests (`tests/test_telecom.py`)
