# Enterprise AI ADLC & Benchmark Showcase — Master Plan & Status

> **Repository:** [github.com/vinailead/agentichub](https://github.com/vinailead/agentichub) (public) · **Live Studio:** [studio-two-kappa-61.vercel.app](https://studio-two-kappa-61.vercel.app)
> **Source Plan:** Consolidated into `agentichub` and updated to match the implemented codebase, ADR-001 through ADR-010, and the multi-stack client decision matrix in [`README.md`](../README.md).

---

## 1. System Architecture: One Reusable ADLC Core + 5 Vertical Domain Packs

Instead of building 5 disconnected demos, every industry use case is a self-contained **Domain Pack** (`packs/<industry>/`) running on one shared **Production ADLC Core Engine** (`src/adlc_core/`).

```mermaid
flowchart TD
    subgraph SDD["1. Spec-Driven Development (Per Domain Pack)"]
        P["problem.md\n(Unit Economics & Baseline)"] --> S["spec.md + plan.md\n(Typed I/O, SLAs, Risk Tiers)"]
        S --> E["eval_rubric.yaml + golden_set.jsonl\n(Real Public Data + 20% Chaos/PII)"]
    end

    subgraph CORE["2. Shared Production ADLC Core Engine"]
        GW["Security & Policy Gateway\n(PII Redaction, Unicode Injection Screen, NHI RBAC)"]
        RT["3-Track Model Router\n(Open-Weight | Frontier | Tiered Hybrid + response_validator)"]
        ORCH["WorkflowRuntime Port (ADR-009)\n(local: StateGraphHarness | opt: DBOS / Temporal)\n(Checkpoints, Failed-Node Resume, MCP, HITL interrupt())"]
        OBS["Observability & Audit Bus\n(OTel Spans + opt-in OTLP/HTTP JSON Export to Jaeger)"]
    end

    subgraph VERIFY["3. Decoupled Verification, RSI & Showcase"]
        EVAL["Producer/Checker Eval Runner & Governed RSI\n(Accuracy, F1, Faithfulness, $/1M Tx, rsi_lineage/diff)"]
        UI["Operations Workbench & vinoth-portfolio Explorer\n(SSE Trace/Reasoning Inspector, Resume UI, HITL Queue)"]
    end

    SDD --> GW
    GW --> RT --> ORCH
    ORCH --> OBS
    ORCH --> EVAL
    OBS --> UI
    EVAL --> UI
```

---

## 2. Key Architectural Decision Updates (vs. Original Plan)

| Topic | Original Plan Assumption | Updated Decision (Current Truth) | Reference |
| :--- | :--- | :--- | :--- |
| **Workflow Orchestrator** | LangGraph wrapper in `core/harness` | Pluggable `@runtime_checkable` **`WorkflowRuntime` port** (`ADLC_RUNTIME=local\|dbos\|temporal`). Default `local` is `StateGraphHarness` + SQLite checkpoint store; `dbos` wraps durable Postgres checkpoint replay; `temporal` fails loudly with `NotImplementedError` until activated by use case. **LangGraph** is intentionally used for cyclic `/discovery` intake (`src/agents/spec_discovery.py`). | [ADR-009](adr/README.md#adr-009-pluggable-workflowruntime-port-hexagonal-architecture-local--dbos--temporal) |
| **Failover Recovery** | Not specified | `StateGraphHarness` persists `failed` checkpoints on unexpected exceptions; `POST /api/banking/disputes/{id}/resume` resumes directly at `failed_node` over SSE. | [ADR-003](adr/README.md) |
| **Observability** | Generic OTel traces | In-memory OTel-compatible `TraceCollector` + opt-in fail-open **OTLP/HTTP JSON** export (`OTEL_EXPORTER_OTLP_ENDPOINT`) for Jaeger (`docker-compose --profile observability`). | `src/adlc_core/observability/tracer.py` |
| **RSI Artifacts** | Planned | Implemented: `harvester`, `proposer` (default `0.78` threshold matching ADR-005), `gate`, `engine`, and `promoter.py` emitting standalone `outputs/rsi/<pack_id>/rsi_lineage.json` & `rsi_diff.json`. | [recursive_self_improvement.md](recursive_self_improvement.md) |
| **Trace & Reasoning UI** | High-level replay | Implemented expandable span attributes in Audit Console (`/audit`) and expandable stage reasoning payloads in Case Workbench (`/disputes/<id>`), showing redacted/structured outputs only. | `web/components/` |
| **CI Automation** | Not specified | `.github/workflows/ci.yml` runs full ADR-008 verification pyramid (`ruff`, `format` 144 files, `mypy` 88 files, `pytest` **80 tests**, `apps/workbench` typecheck/lint/`vitest` 8 tests/build, and `apps/studio` lint/`vitest` 35 tests/build). | `.github/workflows/ci.yml` |

---

## 3. Domain Pack Roadmap & Status

### Phase 0 — Shared Core Engine & CI
- **Status: Completed** (`src/adlc_core/`, `.github/workflows/ci.yml`, `docker-compose.yml`, ADR-001 to ADR-009).

### Wave 1 — Regulated Flagships
| Industry | Status | High-Value Problem | Real Public Data | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **1. Banking** (`packs/banking/`) | **Completed** | Consumer Dispute, Fraud & Reg-E/CFPB Triage | CFPB Consumer Complaint API + 20% chaos slice (100 cases in `golden_set.jsonl`) | Full-stack FastAPI/SSE + Next.js 16 workbench, deterministic `statutory.py`, SQLAlchemy 2.0 + Alembic + idempotent ledger + SHA-256 hash-chained `AuditLog`, Hybrid BM25+dense RRF RAG, 2-layer Checker. |
| **2. Telecom** (`packs/telecom/`) | **Completed** | Contact-Center Call QA, Churn Risk & Root-Cause Intelligence | Kaggle Telecom Churn + `ABCD` / `MultiWOZ` / `Bitext` style (100 cases in `golden_set.jsonl` + 20% chaos slice) | Reuses core engine; adds deterministic QA rubric & churn risk scorer (`scoring.py`), 2-layer compliance checker (`checker.py`), `adlc-telecom` CLI, and `TIER_2` HITL credit/cancellation locks. |
| **3. Insurance** (`packs/insurance/`) | **Completed** | First Notice of Loss (FNOL) & Claims Coverage Verification | Kaggle Auto/Health Claims + `CUAD` + ISO templates (100 cases in `golden_set.jsonl` + 20% chaos slice) | Reuses core engine + ADR-010 Harness v2 (`run_parallel_branches`, cooperative stop/cancel, isolated `DatabaseMemoryStore`, live `TokenomicsLedger`); adds exact `Decimal` coverage/deductible math & SIU fraud scoring (`scoring.py`), 2-layer checker (`checker.py`), `insurance_*` DB ledger, SSE API, `adlc-insurance` CLI, `/insurance` Workbench UI, and hard `TIER_2` payout approval lock (`>= $1,000`). |

### Wave 2 — Commercial Scale Expansion
| Industry | Status | High-Value Problem | Real Public Data | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **4. Retail** (`packs/retail/`) | **Completed** | Order Exception, Returns Fraud & Catalog Attribute Resolution | Amazon Reviews 2023 + Kaggle E-Commerce Returns (100 cases + 20% chaos) | Harness v2 (`run_parallel_branches`, isolated memory, live tokenomics), exact `Decimal` refund math & fraud scorer (`scoring.py`), `/api/retail/*` routes, hard `TIER_2` HITL lock (`>= $250`, fraud `>= 0.65`, chargebacks). |
| **5. Digital Marketing** (`packs/marketing/`) | **Completed** | Brand-Safety, Regulatory Ad-Compliance & Attribution Briefs | Kaggle Ad Copy + FTC/ASA guidelines (100 cases + 20% chaos) | Harness v2, deterministic FTC/disclosure/ROAS risk scorer (`scoring.py`), `/api/marketing/*` routes, hard `TIER_2` HITL lock (`>= $10k` spend, FTC violations, brand safety). |

---

## 4. Single-Source-of-Truth Benchmark Status (`artifacts/benchmarks/`)

- **Export wiring (Completed):** `src/adlc_core/evals/exporter.py` writes transient test/local runs to gitignored `outputs/benchmarks/` (so tests never dirty committed numbers) and publishes explicitly exported reports to `artifacts/benchmarks/` (`PORTFOLIO_BENCHMARK_DIR`).
- **Live benchmark artifacts (all 5 packs completed on `2026-12-22`, 25-case balanced subsets with `sdd_artifacts` preserved):**
  - `artifacts/benchmarks/banking.json` · `telecom.json` · `insurance.json` · `retail.json` · `marketing.json` + `track0_baselines.json`.
  - **Deferred action:** Optionally run full **100-case live 3-way benchmarks** when ready to invest API budget and iterate on Wave 2 (`retail`, `marketing`) F1 scores via the governed RSI loop.
- **Public Studio Explorer (Completed):** Deployed statically at [studio-two-kappa-61.vercel.app](https://studio-two-kappa-61.vercel.app) from `apps/studio`.
