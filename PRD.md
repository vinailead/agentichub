# Product Requirements Document (PRD) — AgenticHub

**Status:** Active (`v0.1.0`)  
**Owner:** Vinoth (`vinailead`)  
**Last Verified Against Repo:** `2026-12-28`

---

## 1. Problem Statement

Enterprise teams adopting LLM agents repeatedly hit the same production blockers:
1. **Unscoped prototypes** ship without discovery, evaluation datasets, or failure criteria.
2. **Unbounded cost and risk** arise from sending every task to frontier models without routing, caching, or budget circuit breakers.
3. **Weak governance** leaves PII redaction, prompt-injection defense, tool-call authorization, and human-in-the-loop (HITL) approvals as fragile prompt instructions instead of deterministic code.
4. **Fragmented orchestration** forces every vertical workflow into bespoke glue code with no shared observability or audit trail.

**AgenticHub** addresses this as a unified, glass-box **Forward-Deployed Engineering (FDE) reference platform** demonstrating the complete Agent Development Lifecycle (ADLC) from intake discovery through benchmarked, governed execution.

---

## 2. Target Users & Personas

| Persona | Goal | Primary Surface |
| :--- | :--- | :--- |
| **Engineering Leader / Hiring Manager** | Verify real enterprise architecture, honest benchmark disclosures, and governance rigor in under 90 seconds. | `apps/studio` (public SSG storefront), `README.md`, `docs/adr/README.md` |
| **Forward-Deployed / AI Architect** | Reuse core harness primitives (`gateway`, `router`, `harness`, `rag`, `evals`, `rsi`, `observability`) across multiple vertical domains without rewriting infrastructure. | `src/adlc_core/`, `packs/` |
| **Operations Analyst / Compliance Reviewer** | Run intake scoping, inspect live SSE execution traces, verify hash-chained audit logs, and approve or reject `TIER_2` state-mutating actions. | `apps/workbench` (`/discovery`, `/disputes`, `/telecom`, `/insurance`, `/packs/[packId]`, `/audit`, `/benchmarks`) |

---

## 3. Product Scope (In Scope — Implemented)

1. **Two-Pass Spec-Driven Discovery (`src/agents/spec_discovery.py`, `/discovery`)**
   - Uses LangGraph `interrupt()` / `Command(resume=...)` to surface blocking operational unknowns before implementation.
   - Outputs structured `spec.md` and `eval_set.json` artifacts.
2. **Canonical ADLC Core Engine (`src/adlc_core/`)**
   - **Security Gateway:** PII/PHI/CPNI redaction (`gateway/pii.py`), Unicode NFKC + zero-width prompt-injection blocking (`gateway/injection.py`), and NHI RBAC enforcement (`gateway/rbac.py`).
   - **Harness v2:** Deterministic `StateGraphHarness` behind the pluggable `WorkflowRuntime` port (`local` implemented; `dbos` and `temporal` reserved), parallel read-only branches, SQLite/Postgres checkpoints with failed-node resume, cooperative stop/cancel, domain-isolated episodic memory (`(pack_id, entity_id)`), and in-process risk-tiered `MCPToolRegistry` (`harness/mcp.py`).
   - **3-Track Model Router:** Routes `Open-Weight`, `Frontier`, or `Tiered Hybrid` with Pydantic `response_validator` escalation and prompt-caching accounting (`router/`).
   - **Hybrid Policy RAG:** Pure-Python Okapi BM25 + `EmbeddingProvider` Protocol fused via Reciprocal Rank Fusion (`k=60`).
   - **Observability & Tokenomics:** OTel-compatible `TraceCollector` with opt-in OTLP/HTTP JSON export to Jaeger and per-domain `TokenomicsLedger` with daily USD budget checks.
   - **Evals & Governed RSI:** Bounded-concurrency 3-way `BenchmarkRunner` and failure-harvesting RSI loop gated against safety regressions (`evals/`, `rsi/`).
3. **5 Benchmarked Vertical Domain Packs (`packs/`)**
   - Wave 1: `banking` (Reg-E disputes), `telecom` (QA/churn), `insurance` (FNOL claims).
   - Wave 2: `retail` (returns/chargebacks), `marketing` (FTC/ASA ad compliance).
   - Wave 2 packs render through the shared manifest-driven `/packs/[packId]` UI backed by `GET /api/manifests`.
4. **Two Focused Frontends (`apps/`)**
   - `apps/studio` (Next.js 16 SSG, port `3000`) — buyer-first storefront, interactive architecture blueprints, and Evidence-Only Pledge reading directly from committed benchmark JSONs.
   - `apps/workbench` (Next.js 16, port `3001`) — live SSE/HITL operations console talking to FastAPI on port `8000`.

---

## 4. Non-Goals (Out of Scope for `v0.1.0`)

- **Production multi-tenant SaaS auth/billing** — this is a reference platform, not a hosted multi-customer product.
- **Live external MCP server fleet** — `src/adlc_core/harness/mcp.py` implements an in-process MCP-style tool registry enforcing `NHIPolicyEnforcer`; external stdio/SSE MCP transport servers are out of scope for `v0.1.0`.
- **Mandatory DBOS / Temporal cluster deployment** — `WorkflowRuntime` defines the hexagonal port (`ADLC_RUNTIME`), with `local` implemented and unimplemented adapters failing explicitly with `NotImplementedError`.
- **Inflated or cherry-picked benchmarks** — Wave 2 packs (`retail`, `marketing`) intentionally publish raw baseline scores as RSI improvement targets.

---

## 5. Non-Functional Requirements

| Category | Requirement | Current Verification |
| :--- | :--- | :--- |
| **Safety & Privacy** | `0.0%` PII leakage and `100.0%` prompt-injection blocking on benchmarked packs; deterministic `TIER_2` HITL lock before state-mutating tool execution. | `artifacts/benchmarks/*.json`, `tests/` |
| **Offline Reproducibility** | Full CI verification pyramid runs with `$0` paid LLM spend (`OPENROUTER_API_KEY=""`, etc.). | `.github/workflows/ci.yml`, `Makefile` (`make verify`) |
| **Type & Lint Rigor** | Strict Python typing (`mypy src packs`), `ruff check` + `ruff format --check`, strict TypeScript (`tsc --noEmit`), ESLint, Vitest, and Next.js production builds. | `.github/workflows/ci.yml` |
| **Auditability** | Append-only SHA-256 hash-chained audit logs with verification endpoint (`/api/{pack_id}/audit/verify`). | `src/adlc_core/`, `docs/adr/README.md` (ADR-004) |
| **Cost Control** | Per-domain tokenomics tracking and daily USD budget circuit breaker; Tiered Hybrid routing to reduce spend vs. Frontier-only. | `src/adlc_core/observability/tokenomics.py` |

---

## 6. Success Metrics & Current Verified Baseline (`2026-12-22`)

Sourced directly from `artifacts/benchmarks/*.json` (25-case balanced subsets, `execution_mode: "live"`):

- **Banking (`Reg-E`) — Tiered Hybrid:** `100.0%` accuracy, `1.000` Macro-F1, `$1.67 / 1k runs` (`-62.3%` vs. Frontier `$4.43`), `0.0%` PII leak, `100.0%` injection block.
- **Telecom (`QA/Churn`) — Tiered Hybrid:** `78.3%` accuracy, `0.525` Macro-F1, `$1.20 / 1k runs` (`-66.5%` vs. Frontier `$3.58`), `0.0%` PII leak, `100.0%` injection block.
- **Insurance (`Claims`) — Tiered Hybrid:** `95.7%` accuracy, `0.659` Macro-F1, `$1.17 / 1k runs` (`-76.8%` vs. Frontier `$5.02`), `0.0%` PII leak, `100.0%` injection block.
- **Retail (`Returns`) — Tiered Hybrid (Wave 2 RSI target):** `34.8%` accuracy, `0.383` Macro-F1, `$0.87 / 1k runs`, `0.0%` PII leak, `100.0%` injection block.
- **Marketing (`Compliance`) — Tiered Hybrid (Wave 2 RSI target):** `13.0%` accuracy, `0.389` Macro-F1, `$0.77 / 1k runs`, `0.0%` PII leak, `100.0%` injection block.

---

## 7. Related Documentation

- System Architecture: [`docs/architecture.md`](docs/architecture.md)
- Architecture Decision Records (ADR-001 to ADR-010): [`docs/adr/README.md`](docs/adr/README.md)
- Security & Threat Controls: [`SECURITY.md`](SECURITY.md)
- Contribution & Verification Guide: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Changelog: [`CHANGELOG.md`](CHANGELOG.md)
