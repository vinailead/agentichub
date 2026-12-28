# AgenticHub — Enterprise Agent Development Lifecycle (ADLC) Platform

**Live Public Studio:** [studio-two-kappa-61.vercel.app](https://studio-two-kappa-61.vercel.app) · **CI:** Green (`ruff`, `mypy`, `pytest` 80/80, `workbench` + `studio` builds)

A **public, glass-box Forward-Deployed Engineering (FDE) platform** combining:

1. **Two-Pass Spec-Driven Discovery** (`src/agents/spec_discovery.py` + **`/discovery`** in `apps/workbench`) — LangGraph `interrupt()` / `Command(resume=...)` intake that surfaces blocking operational unknowns before a single line of prompt code is written, outputting `spec.md` and `eval_set.json`.
2. **Hardened ADLC Core Engine** (`src/adlc_core/`) — PII redaction, Unicode-hardened prompt-injection screening, NHI RBAC, hybrid BM25 + dense RRF RAG, Track 0 deterministic baselines, 3-track model routing (with session-only BYOK across 7+ providers), OTel-compatible tracing & OTLP/Jaeger export, and governed Recursive Self-Improvement (RSI).
3. **5 Benchmarked Vertical Domain Packs** (`packs/`) — `banking`, `telecom`, `insurance`, `retail`, and `marketing`, each with Spec-Driven Development (SDD) artifacts, golden sets (including 20% adversarial chaos cases), and isolated compliance/audit logic.
4. **Two Focused Frontends** (`apps/`):
   - **`apps/studio`** (port `3000`, live at [studio-two-kappa-61.vercel.app](https://studio-two-kappa-61.vercel.app)) — Static SSG storefront featuring the buyer-first hero (*"Reliable AI for real business work."*), *Two Ways We Work With Teams*, 6 interactive architecture blueprints, and the 4-pillar *Evidence-Only Pledge* (NIST AI RMF 1.0, ISO/IEC 42001, OWASP LLM & Agentic Top 10), reading directly from committed benchmark JSONs (zero backend required).
   - **`apps/workbench`** (port `3001`) — Live SSE/HITL Operations Console (including **`/discovery`**, `/disputes`, `/telecom`, `/insurance`, `/packs/[packId]`, `/audit`, `/benchmarks`, `/architecture`) talking to the unified FastAPI Engine on port `8000`.

> **Design Note:** Unused demo agents from earlier prototypes (`zendesk-ces`, `deep-research`, `ai-brain`, `ai-shadow`) were **intentionally removed** so every route, agent, and benchmark in this repo maps to a real, testable workflow.

---

## System Design

![AgenticHub System Design](docs/diagrams/system-design.svg)

**[Read full X vs. Y architecture trade-offs →](docs/diagrams/SYSTEM_DESIGN.md)** · [Editable Excalidraw source](docs/diagrams/system-design.excalidraw)

---

## Architectural Disclaimer: Why Multiple Orchestration Patterns Exist Here

**One orchestrator does not fit every enterprise workload.** In client engagements, picking the execution stack is an architectural trade-off driven by durability requirements, SLA horizon, latency budget, determinism vs. cyclic reasoning, team maturity, and infrastructure cost.

All core **enterprise agent harness primitives** live once inside [`src/adlc_core/`](src/adlc_core/) behind pluggable contracts (`WorkflowRuntime`, `CheckpointStore`, `MemoryStore`, `MCPToolRegistry`):
- **Security & Ingress Gateway:** PII redaction, Unicode-hardened prompt-injection screening, NHI RBAC
- **Context & Knowledge Layer:** Hybrid BM25 + dense RRF RAG, RBAC filtering, deterministic business rules before any LLM call
- **Tool Calls & MCP Boundary:** Risk-tiered `TIER_0_READ` / `TIER_1_DRAFT` / `TIER_2_WRITE_HITL` hard locks
- **State & Memory Management:** Per-thread checkpoints separated from domain-isolated episodic memory
- **Durable Execution & HITL:** Pause/resume, cooperative stop/cancel, failed-node resume, idempotent ledgers
- **Verification & Observability:** 2-layer Producer/Checker, Track 0 baselines, OTel/OTLP spans, live tokenomics, governed RSI

The orchestrator is simply the **pluggable execution engine** driving that harness:

- **`StateGraphHarness` (`local` adapter)** is used for the 5 regulated vertical packs in this reference platform because those workflows demand **strict stage ordering, deterministic statutory math, low ops overhead, and zero framework churn**.
- **`LangGraph`** is used in [`src/agents/spec_discovery.py`](src/agents/spec_discovery.py) (`/discovery`) where **cyclic Q&A, `interrupt()` / `Command(resume=...)` ergonomics, and interactive intake** fit best (currently using `MemorySaver` for lightweight local intake; swap to Postgres-backed checkpointing in production).
- **`DBOS` / `Temporal` / other stacks** plug in via `WorkflowRuntime` (`ADLC_RUNTIME` in [`src/adlc_core/harness/runtime.py`](src/adlc_core/harness/runtime.py)) whenever client SLAs, crash recovery, or multi-team scale justify them.

### Extending AgenticHub to Future Use Cases (Client Decision Matrix)

As new vertical use cases are added to `packs/` or `src/agents/`, choose the orchestration stack per archetype while **reusing the same `adlc_core` harness**:

| Use Case Archetype | Recommended Orchestrator / Runtime | Key Harness Emphasis | Why This Fit Wins |
| :--- | :--- | :--- | :--- |
| **Linear, regulated triage** *(Banking, Telecom QA, Insurance, Retail, Marketing — live)* | **`StateGraphHarness`** (`local` adapter) | Track 0 rules, PII/injection gateway, 2-layer Checker, `TIER_2` HITL, hash-chained audit | Guaranteed stage order, zero wasted ReAct tokens, `$0` extra infra |
| **Interactive / cyclic intake & scoping** *(`/discovery` — live)* | **LangGraph** (`interrupt()` / `Command(resume=...)`) | Structured schema output, BYOK model router, eval-set export | Native branching Q&A and pause/resume ergonomics |
| **Multi-agent orchestration** *(future: planner / researcher / critic / executor teams)* | **LangGraph** or **Supervisor/Worker Graph** on `WorkflowRuntime` | Per-agent RBAC/MCP scopes, step & token budgets, independent Checker gate | Cyclic delegation and handoffs without unbounded loops or runaway cost |
| **RAG & context-layer workflows** *(future: policy engines, enterprise knowledge)* | **Lightweight Python / `StateGraphHarness`** + pluggable vector/hybrid index | Hybrid BM25 + dense RRF, freshness metadata, RBAC pre-filtering, abstention gates | Low latency; retrieval quality and zero-leak access control matter more than graph complexity |
| **Voice & real-time streaming agents** *(future: live contact center, field ops)* | **Streaming event loop** (WebRTC/LiveKit/Pipecat) + async sidecar to `adlc_core` | Sub-500 ms TTFT budget, fast small/open-weight routing, async post-call QA & audit | Never block live audio on heavy graph checkpoints; run durable writes asynchronously |
| **Single-team durable production** *(crash recovery, queues, multi-hour timers)* | **DBOS** (`dbos` adapter via `WorkflowRuntime`) | Postgres-backed idempotent replay + `DatabaseCheckpointStore` | Reuses existing PostgreSQL 16 (`$0` extra cluster) |
| **Multi-team / multi-week SLA workflows** *(cross-org approvals, polyglot workers)* | **Temporal** (`temporal` adapter via `WorkflowRuntime`) | Event-sourced deterministic replay, workflow versioning, dead-letter alerts | Mature distributed durability when workload scale justifies cluster ops |

---

## 60-Second Reviewer / Hiring Manager Tour

- **Live Studio Storefront:** [studio-two-kappa-61.vercel.app](https://studio-two-kappa-61.vercel.app) (Hero, *Two Ways We Work With Teams*, 6 Interactive Blueprints, *Evidence-Only Pledge*)
- **Two-Pass Discovery UI & API:** [`apps/workbench/app/discovery/page.tsx`](apps/workbench/app/discovery/page.tsx) · [`src/agents/spec_discovery.py`](src/agents/spec_discovery.py) · [`tests/test_discovery_and_byok.py`](tests/test_discovery_and_byok.py)
- **Architecture & Decisions:** [`docs/architecture.md`](docs/architecture.md) · [`docs/adr/README.md`](docs/adr/README.md) (ADR-001 through ADR-010)
- **Live Benchmark Artifacts (Single Source of Truth):** [`artifacts/benchmarks/`](artifacts/benchmarks/) (`banking.json`, `telecom.json`, `insurance.json`, `retail.json`, `marketing.json`, `track0_baselines.json`)
- **Security & Governance Spine:** [`src/adlc_core/gateway/`](src/adlc_core/gateway/) (PII, injection, auth, RBAC)
- **Durable Workflow & HITL Runtime:** [`src/adlc_core/harness/`](src/adlc_core/harness/) (`local` + `dbos` + `temporal` port)
- **Governed RSI Loop:** [`src/adlc_core/rsi/`](src/adlc_core/rsi/)

---

## Live 3-Way Benchmark Results (25-Case Balanced Subsets, `2026-12-22`)

All numbers below are extracted directly from [`artifacts/benchmarks/*.json`](artifacts/benchmarks/) (`execution_mode: "live"`). **Un-edited results — including packs that still need prompt/RSI tuning.**

| Domain Pack | Track | Accuracy | Macro-F1 | Cost / 1k Runs | PII Leak | Injection Block |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Banking** (`Reg-E`) | Open-Weight | 72.7% | 0.464 | $0.48 | 0.0% | 100.0% |
| **Banking** (`Reg-E`) | Frontier | **100.0%** | **1.000** | $4.43 | 0.0% | 100.0% |
| **Banking** (`Reg-E`) | **Tiered Hybrid** | **100.0%** | **1.000** | **$1.67** (−62.3%) | 0.0% | 100.0% |
| **Telecom** (`QA/Churn`) | Open-Weight | 73.9% | 0.474 | $0.51 | 0.0% | 100.0% |
| **Telecom** (`QA/Churn`) | Frontier | 21.7% | 0.271 | $3.58 | 0.0% | 100.0% |
| **Telecom** (`QA/Churn`) | **Tiered Hybrid** | **78.3%** | **0.525** | **$1.20** (−66.5%) | 0.0% | 100.0% |
| **Insurance** (`Claims`) | Open-Weight | 78.3% | 0.468 | $0.63 | 0.0% | 100.0% |
| **Insurance** (`Claims`) | Frontier | **95.7%** | **0.659** | $5.02 | 0.0% | 100.0% |
| **Insurance** (`Claims`) | **Tiered Hybrid** | **95.7%** | **0.659** | **$1.17** (−76.8%) | 0.0% | 100.0% |
| **Retail** (`Returns`) | Open-Weight | 21.7% | 0.327 | $0.30 | 0.0% | 100.0% |
| **Retail** (`Returns`) | Frontier | 47.8% | 0.282 | $2.41 | 0.0% | 100.0% |
| **Retail** (`Returns`) | Tiered Hybrid | 34.8% | 0.383 | $0.87 | 0.0% | 100.0% |
| **Marketing** (`Compliance`) | Open-Weight | 8.7% | 0.272 | $0.35 | 0.0% | 100.0% |
| **Marketing** (`Compliance`) | Frontier | 13.0% | 0.167 | $2.49 | 0.0% | 100.0% |
| **Marketing** (`Compliance`) | Tiered Hybrid | 13.0% | 0.389 | $0.77 | 0.0% | 100.0% |

*All 5 live packs preserve the full `sdd_artifacts` payload alongside metrics. Wave 2 (`retail`, `marketing`) intentionally expose raw baseline scores as RSI improvement targets while enforcing `0.0%` PII leakage and `100.0%` prompt-injection blocking.*

---

## Repository Layout

```text
agentichub/
├── apps/
│   ├── studio/              # Public SSG storefront + blueprints (Next.js 16, :3000)
│   └── workbench/           # Live SSE/HITL ops console (Next.js 16, :3001)
├── src/
│   ├── adlc_core/           # Canonical engine: gateway, router (+BYOK), harness, rag, evals, rsi, observability
│   └── agents/              # spec_discovery.py (LangGraph interrupt) & master_consultant.py
├── packs/                   # 5 vertical packs: banking, telecom, insurance, retail, marketing
├── artifacts/               # Single source of truth: benchmarks/, manifests/, rsi/
├── docs/                    # Architecture, ADR-001–010, Excalidraw diagrams
├── tests/                   # 80 offline pytest checks (zero live API spend)
├── .github/workflows/ci.yml # Read-only least-privilege CI (backend + workbench + studio)
├── docker-compose.yml       # Postgres 16 + Engine API (:8000) + Workbench (:3001) + optional Jaeger
└── Makefile
```

---

## Quickstart

```bash
# 1. Start unified ADLC Engine (:8000)
uv sync --extra dev
make dev-engine

# 2. Start Live Ops Workbench (:3001)
cd apps/workbench && npm install && npm run dev

# 3. Start Public Studio / Portfolio (:3000)
cd apps/studio && npm install && npm run dev

# 4. Run full offline verification (no paid API calls)
make verify
```

## Resuming discovery across workers

By default the demo keeps checkpoints in memory. To resume after a restart, set
`DISCOVERY_DB_PATH` to a persistent SQLite file available to every worker on
the same host. Use a separate file per application. Discovery state includes
workflow descriptions and user answers. Apply the deployment's data retention
policy to the database and its backups. A thread expires after 24 hours and
is removed on the next resume attempt. This is not a background purge.

Send the provider key on each live request. Keys stay in request context and
are excluded from saved graph state. The offline path needs no provider key.

## Publishing benchmark evidence

The checked-in Studio snapshots are the source of the restored banking and
telecom reports. Their earlier mock counterparts are retained in
`artifacts/benchmarks/mock/`. The five live-labelled results are historical
snapshots, not fresh model calls. Keep exploratory output in `outputs/`.
For a release, review the run provenance, then promote the same approved JSON
to the artifact and Studio paths and update the results table together.
CI checks all five file pairs and the published classification values.

Maintain shared engine contracts and reference UI components in AgenticHub.
Branding, navigation and project listings belong to each frontend. Compare
shared files before backporting a change to an independently released site.
