# Enterprise ADLC Core Engine — Architecture

This document describes the reusable **ADLC Core Engine** (`src/adlc_core/`) that powers all 5 vertical Domain Packs: **Banking**, **Telecom**, **Insurance**, **Retail**, and **Digital Marketing**.

> **Editable Excalidraw Diagram:** Open [diagrams/adlc_core_engine.excalidraw](diagrams/adlc_core_engine.excalidraw) in [excalidraw.com](https://excalidraw.com) or the VS Code Excalidraw extension.

---

## 1. End-to-End Execution Flow (GitHub-Native Mermaid)

```mermaid
flowchart LR
    IN["Incoming Case\n(REST / SSE / CLI)"] --> GW["1. Security Gateway\nPII Redact + Injection\n+ NHI RBAC"]
    GW --> H["2. Harness v2\nStateGraph + Parallel\nBranches + Checkpoints"]
    H --> R["3. 3-Track Router\nOpen-Weight | Frontier\n| Tiered Hybrid + Caching"]
    R --> CHK["4. Independent Checker\nCitation / Math / PII\nTIER_2 HITL Lock"]
    CHK --> MCP["5. MCP Tool Dispatch\nScope & Approval Gate"]
    H --> OBS["6. Observability\nOTel Spans + OTLP\n+ Tokenomics Ledger"]
    CHK --> EV["7. Evals & Governed RSI\n3-Way Benchmark\n+ Promoter"]
```

---

## 2. Core Engine Subsystems (`src/adlc_core/`)

| Subsystem | Key Modules | Responsibility |
| :--- | :--- | :--- |
| **Contracts & Registry** | `schemas.py`, `manifest.py` | Pydantic v2 contracts (`RiskTier`, `ModelTrack`, `LLMRequest`/`LLMResponse` with prompt caching) and the `DomainPackManifest` single source of truth (`GET /api/manifests`). |
| **API Control Plane** | `api.py` | FastAPI server mounting all 5 Domain Pack routers plus `/api/manifests`, `/api/{pack_id}/tokenomics`, `/api/{pack_id}/memory/{entity_id}`, and cooperative `POST /api/{pack_id}/threads/{thread_id}/stop`. |
| **Security Gateway** | `gateway/pii.py`, `gateway/injection.py`, `gateway/rbac.py` | Pre-LLM PII/PHI/CPNI redaction, Unicode NFKC + zero-width prompt-injection blocking, and `NHIPolicyEnforcer` enforcing least-privilege scopes & `TIER_2` HITL gates. |
| **Harness v2** | `harness/graph.py`, `harness/runtime.py`, `harness/checkpoints.py`, `harness/memory.py`, `harness/mcp.py` | `StateGraphHarness` behind the pluggable `WorkflowRuntime` port (local / DBOS / Temporal), parallel read-only branches, SQLite/Postgres checkpoints with failed-node resume, cooperative stop/cancel, domain-isolated episodic memory (`(pack_id, entity_id)`), and `MCPToolRegistry`. |
| **3-Track Model Router** | `router/router.py`, `router/providers.py`, `router/pricing.py` | Routes Open-Weight, Frontier, or Tiered Hybrid with `response_validator` escalation; supports OpenRouter/OpenAI/Anthropic/Gemini/Simulated providers with prompt caching (`cache_control`, `cache_ttl`, `cached_prefix`, `ADLC_PROMPT_CACHING`) and real `cached_input_tokens` cost accounting. |
| **Observability** | `observability/tracer.py`, `observability/tokenomics.py` | OTel-compatible `TraceCollector` with opt-in OTLP/HTTP JSON export to Jaeger, plus live per-domain `TokenomicsLedger` (`adlc_token_ledger`) with daily USD budget circuit breaker. |
| **Evals & Benchmarking** | `evals/runner.py`, `evals/metrics.py`, `evals/exporter.py` | Bounded-concurrency 3-way `BenchmarkRunner`, scorecard aggregator (Macro-F1, faithfulness, PII leak, unauthorized write prevention, P50/P95/P99 latency, $/1k), and portfolio JSON exporter. |
| **Governed RSI** | `rsi/engine.py`, `rsi/harvester.py`, `rsi/proposer.py`, `rsi/gate.py`, `rsi/promoter.py` | Harvests failures/escalations, proposes prompt/threshold improvements, gates against safety regressions, and emits `rsi_lineage.json` / `rsi_diff.json`. |

---

## 3. Domain Packs Summary (Problem, Outcome & Policy)

All 5 packs share the engine above, expose isolated hash-chained audit ledgers, independent compliance checkers, and 100-case golden sets (80 baseline + 20% chaos). View the live matrix at `http://localhost:3001/architecture` (backed by `GET /api/manifests`).

| Domain Pack | Plain-English Problem Statement | What It Solves | Policy / Regulation Followed | UI Route |
| :--- | :--- | :--- | :--- | :--- |
| **Banking** (`banking`) | Banks receive high volumes of card and ACH dispute complaints where analysts must manually check statutory deadlines, liability rules, and PII before issuing credits. | Automates safe triage, business-day deadline math, and draft notices while keeping every credit or denial locked behind human approval and an audit chain. | 12 CFR Part 1005 (Regulation E) & CFPB consumer dispute rules | `/` |
| **Telecom** (`telecom`) | Telecom carriers can only manually QA 1-3% of support calls, missing silent churn drivers, billing disputes, outage patterns, and caller verification gaps. | Scores 100% of transcripts on a weighted QA rubric, flags churn risk and root causes, and gates retention credits or cancellations behind supervisor approval. | FCC Truth-in-Billing, CPNI privacy rules & TCPA consent disclosures | `/telecom` |
| **Insurance** (`insurance`) | Insurance adjusters spend days manually reviewing First Notice of Loss packets to verify coverage clauses, calculate deductibles, and spot potential fraud. | Triages auto, property, health, and liability claims with exact Decimal payout math and SIU fraud scoring while locking payouts >= $1,000 behind adjuster sign-off. | ISO HO-3 / Personal Auto policy templates, CUAD clauses & SIU governance | `/insurance` |
| **Retail** (`retail`) | Retailers face high volumes of damaged-item claims, lost shipments, returns abuse (wardrobing/empty boxes), chargebacks, and conflicting product catalog attributes. | Resolves routine inquiries and computes exact net refunds and returns-fraud risk automatically while holding refunds >= $250, fraud alerts, and chargebacks for humans. | Retail returns, refund ceiling, catalog accuracy & chargeback policy | `/packs/retail` |
| **Digital Marketing** (`marketing`) | Marketing teams launch ads and influencer posts quickly, risking regulatory fines from unsubstantiated claims, missing `#ad` disclosures, or unsafe brand placements. | Screens ad copy and briefs for FTC/ASA compliance and ROAS anomalies automatically while pausing high-spend (>= $10k) or high-risk campaigns for legal/brand review. | FTC/ASA advertising guidelines, Endorsement `#ad` rules & brand safety | `/packs/marketing` |

Retail and Digital Marketing share the single manifest-driven workbench (`/packs/[packId]`) so future packs (#6+) get an interactive UI automatically without duplicating frontend pages.
