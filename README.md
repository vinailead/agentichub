# AgenticHub — Enterprise Agent Development Lifecycle (ADLC) Platform

A **public, glass-box Forward-Deployed Engineering (FDE) platform** combining:

1. **Two-Pass Spec-Driven Discovery** (`src/agents/spec_discovery.py`) — LangGraph `interrupt()` / `Command(resume=...)` intake that surfaces blocking operational unknowns before a single line of prompt code is written.
2. **Hardened ADLC Core Engine** (`src/adlc_core/`) — PII redaction, Unicode-hardened prompt-injection screening, NHI RBAC, hybrid BM25 + dense RRF RAG, Track 0 deterministic baselines, 3-track model routing (with session-only BYOK across 7+ providers), OTel-compatible tracing & OTLP/Jaeger export, and governed Recursive Self-Improvement (RSI).
3. **5 Benchmarked Vertical Domain Packs** (`packs/`) — `banking`, `telecom`, `insurance`, `retail`, and `marketing`, each with Spec-Driven Development (SDD) artifacts, golden sets (including 20% adversarial chaos cases), and isolated compliance/audit logic.
4. **Two Focused Frontends** (`apps/`):
   - **`apps/studio`** (port `3000`) — Static SSG storefront & interactive blueprints reading directly from committed `artifacts/benchmarks/*.json` (no backend required to deploy).
   - **`apps/workbench`** (port `3001`) — Live SSE/HITL Operations Console talking to the unified FastAPI Engine on port `8000`.

> **Design Note:** Unused demo agents from earlier prototypes (`zendesk-ces`, `deep-research`, `ai-brain`, `ai-shadow`) were **intentionally removed** so every route, agent, and benchmark in this repo maps to a real, testable workflow.

---

## 60-Second Reviewer / Hiring Manager Tour

- **Architecture & Decisions:** [`docs/architecture.md`](docs/architecture.md) · [`docs/adr/README.md`](docs/adr/README.md) (ADR-001 through ADR-010)
- **Live Benchmark Artifacts (Single Source of Truth):** [`artifacts/benchmarks/`](artifacts/benchmarks/) (`banking.json`, `telecom.json`, `insurance.json`, `retail.json`, `marketing.json`, `track0_baselines.json`)
- **Security & Governance Spine:** [`src/adlc_core/gateway/`](src/adlc_core/gateway/) (PII, injection, auth, RBAC)
- **Durable Workflow & HITL Runtime:** [`src/adlc_core/harness/`](src/adlc_core/harness/)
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
├── tests/                   # Offline verification suite (zero live API spend)
├── .github/workflows/ci.yml # Read-only least-privilege CI for backend + both frontends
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
