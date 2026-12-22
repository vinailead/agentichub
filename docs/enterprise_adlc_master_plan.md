# Enterprise AI ADLC & Benchmark Showcase — Master Plan & Status

> **Repository:** [github.com/vinailead/enterprise-adlc-lab](https://github.com/vinailead/enterprise-adlc-lab) (private)
> **Source Plan:** Consolidated from the original Antigravity showcase plan (`enterprise_adlc_showcase_plan.md`) and updated to match the implemented codebase and ADR-001 through ADR-009.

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
| **Workflow Orchestrator** | LangGraph wrapper in `core/harness` | Pluggable `@runtime_checkable` **`WorkflowRuntime` port** (`ADLC_RUNTIME=local\|dbos\|temporal`). Default `local` is `StateGraphHarness` + SQLite checkpoint store. `dbos` (Postgres 16) and `temporal` adapters fail loudly with `NotImplementedError` until activated by use case. | [ADR-009](adr/README.md#adr-009-pluggable-workflowruntime-port-hexagonal-architecture-local--dbos--temporal) |
| **Failover Recovery** | Not specified | `StateGraphHarness` persists `failed` checkpoints on unexpected exceptions; `POST /api/banking/disputes/{id}/resume` resumes directly at `failed_node` over SSE. | [ADR-003](adr/README.md) |
| **Observability** | Generic OTel traces | In-memory OTel-compatible `TraceCollector` + opt-in fail-open **OTLP/HTTP JSON** export (`OTEL_EXPORTER_OTLP_ENDPOINT`) for Jaeger (`docker-compose --profile observability`). | `src/adlc_core/observability/tracer.py` |
| **RSI Artifacts** | Planned | Implemented: `harvester`, `proposer` (default `0.78` threshold matching ADR-005), `gate`, `engine`, and `promoter.py` emitting standalone `outputs/rsi/<pack_id>/rsi_lineage.json` & `rsi_diff.json`. | [recursive_self_improvement.md](recursive_self_improvement.md) |
| **Trace & Reasoning UI** | High-level replay | Implemented expandable span attributes in Audit Console (`/audit`) and expandable stage reasoning payloads in Case Workbench (`/disputes/<id>`), showing redacted/structured outputs only. | `web/components/` |
| **CI Automation** | Not specified | `.github/workflows/ci.yml` runs full ADR-008 verification pyramid (`ruff`, `format`, `mypy`, `pytest` 35 tests, `typecheck`, `lint`, `vitest` 8 tests, `next build`). | `.github/workflows/ci.yml` |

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

## 4. `vinoth-portfolio` Benchmark Export Status

- **Export wiring (Completed):** `src/adlc_core/evals/exporter.py`, `packs/banking/cli.py`, and `packs/banking/routes.py` validate and write `<pack_id>.json` to both `outputs/benchmarks/` and `/Users/vinoth/project/vinoth-portfolio/data/benchmarks/` (`PORTFOLIO_BENCHMARK_DIR` in `.env`).
- **Banking benchmark artifacts:**
  - `/Users/vinoth/project/vinoth-portfolio/data/benchmarks/banking.json`: **25-case live OpenRouter run** (`2026-12-19T09:14:54`, `meta-llama/llama-3.3-70b-instruct`).
  - `outputs/benchmarks/banking.json`: 10-case `mock` baseline.
  - **Deferred action (remind after every wave):** Run full **100-case live 3-way benchmark** (`uv run adlc-banking benchmark --mode live --export`) and refresh both `outputs/benchmarks/banking.json` and `vinoth-portfolio`.
- **Phase 3 (Pending):** Export live reports for the remaining 4 packs and finalize the cross-industry explorer view on `vinoth-portfolio`.
