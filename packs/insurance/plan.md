# Insurance Domain Pack — Implementation Plan (`plan.md`)

1. **SDD & Policy Corpus:** Author `problem.md`, `spec.md`, `eval_rubric.yaml`, and ISO/CUAD-inspired `policies/insurance_fnol_policy.md`.
2. **Golden Dataset:** Build `data/golden_set.jsonl` with 100 cases (80 baseline across 7 categories + 20% chaos slice: PII/PHI, prompt injection, ambiguous packets).
3. **Deterministic Engine (`scoring.py`):** Exact `Decimal` deductible/sub-limit/payout math, SIU fraud risk scorer, and hard `TIER_2` payout approval governance.
4. **Independent Checker (`checker.py`):** Validate policy citations, payout math tolerance, `TIER_2` lock invariants, and zero PII/PHI exposure.
5. **Hybrid Clause RAG & Domain Pack (`pack.py`):** 6-stage `StateGraphHarness` reusing ADR-010 Harness v2 (`run_parallel_branches` for clause retrieval + deterministic coverage math, cooperative stop/cancel, isolated `DatabaseMemoryStore` per `(insurance, policy_number)`, and `TokenomicsLedger` accounting).
6. **Isolated DB Ledger & API (`db/`, `routes.py`, `cli.py`):** Separate `insurance_*` tables with idempotent `insurance_payout_ledger` and hash-chained `insurance_audit_logs`, FastAPI SSE streaming + resume + HITL approval endpoints, and `adlc-insurance` CLI.
7. **Workbench UI:** Domain-scoped `/insurance`, `/insurance/[id]`, `/insurance/benchmarks`, and `/insurance/audit` routes in `web/` reusing the shared shell and adding an Insurance tab in `TopNav`.
8. **Verification:** Unit, security, idempotency, Harness v2, API/SSE tests + `ruff`, `mypy`, `pytest`, `tsc`, `eslint`, `vitest`, and `next build`.
