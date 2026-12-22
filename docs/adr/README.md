# Architecture Decision Records — Banking Dispute Handler

Concise engineering ADRs documenting each major architectural choice, the strongest rejected alternative, and the concrete trade-offs accepted.

---

## ADR-001: SQLAlchemy 2.0 Sync Engine with `Numeric(12, 2)` + `Decimal` and Idempotent Ledger

- **Status:** Accepted
- **Decision:** Use SQLAlchemy 2.0 ORM (`Mapped[...]` + `DeclarativeBase`) with `Numeric(12, 2)` columns mapped to Python `Decimal`, Alembic migrations, PostgreSQL 16 in production (`docker-compose.yml`), and SQLite (WAL mode + `PRAGMA foreign_keys=ON`) for zero-friction local dev and tests. Ledger credits require a unique `idempotency_key` inside a single atomic transaction.
- **Strongest Alternative:** Async SQLAlchemy (`asyncpg` + `aiosqlite`) or raw SQL strings.
- **Why Chosen:** Financial dispute workflows are I/O-bound on LLM HTTP calls (seconds), not DB queries (sub-millisecond). Sync SQLAlchemy avoids dual sync/async driver bugs (especially `sqlite` vs `psycopg`), keeps FastAPI worker-thread execution deterministic, guarantees exact base-10 arithmetic (zero floating-point rounding drift), and ensures duplicate HITL clicks never double-credit an account.
- **Trade-off:** SSE endpoints bridge sync graph execution from a worker thread to `asyncio.Queue`; acceptable up to hundreds of concurrent analysts.

---

## ADR-002: Hybrid Policy RAG (BM25 + `EmbeddingProvider` Protocol + RRF `k=60`)

- **Status:** Accepted
- **Decision:** Implement pure-Python Okapi BM25 (`k1=1.5`, `b=0.75`) fused via Reciprocal Rank Fusion (`k=60`) with a pluggable `EmbeddingProvider` Protocol. Provide `FastEmbedProvider` (ONNX `BAAI/bge-small-en-v1.5`, optional `[rag]` extra) and `CharNgramDenseProvider` (deterministic 384-dim signed feature-hashing word + char 3..5-gram vectors via `blake2b`, zero network dependency).
- **Strongest Alternative:** External vector DB (Qdrant/pgvector) with OpenRouter/OpenAI embeddings API.
- **Why Chosen:** The 12 CFR Part 1005 corpus is ~25 authoritative clauses. Adding a vector DB service or per-query embedding API call adds latency, cost, failure modes, and VPC egress risk with negligible recall gain over in-process BM25 + dense RRF. Keeping `EmbeddingProvider` as a `Protocol` allows swapping in `fastembed` ONNX in airgapped production with zero retriever changes.
- **Trade-off:** `CharNgramDenseProvider` handles morphology and lexical overlap well but lacks deep cross-synonym semantics compared to `FastEmbedProvider`; production deployments should install `.[rag]` and set `SENTINEL_EMBEDDER=fastembed`.

---

## ADR-003: Typed 6-Stage StateGraph + Two-Layer Independent Compliance Checker

- **Status:** Accepted
- **Decision:** Execute disputes through a deterministic 6-stage `StateGraphHarness` (the `local` adapter of the `WorkflowRuntime` port in ADR-009): `security_gateway` → `investigate_core_banking` → `retrieve_reg_e_policy` → `compute_statutory_rules` → `producer_and_checker` → `hitl_gate_and_ledger_post`. Delegate all date/business-day/liability math to pure Python (`statutory.py`). Persist `failed` checkpoints on unexpected exceptions so analysts can resume directly from the failed node via `POST /api/banking/disputes/{id}/resume`. Verify Producer outputs with Layer 1 deterministic policy checks plus optional Layer 2 adversarial Checker LLM (no Producer CoT). Any `"block"` finding forces `TIER_2` HITL escalation.
- **Strongest Alternative:** Open-ended ReAct tool-calling agent loop or full LangGraph dependency.
- **Why Chosen:** Regulated banking workflows require guaranteed stage ordering, auditable statutory math (never LLM arithmetic), and predictable cost/latency bounds. ReAct loops can skip security gates or loop unboundedly. Keeping our own minimal `StateGraphHarness` avoids heavy framework churn while preserving checkpoint/interrupt/resume semantics.
- **Trade-off:** Less flexible for exploratory ad-hoc queries; ideal for deterministic compliance pipelines.

---

## ADR-004: Defense-in-Depth Security Gateway & Hash-Chained Audit Log

- **Status:** Accepted
- **Decision:** Layer six independent controls: (1) PII redaction before persistence or LLM calls, (2) Unicode NFKC + zero-width char stripping in `PromptInjectionGuard`, (3) `<untrusted_customer_narrative>` delimiter isolation in prompts, (4) separator-stripped digit-sequence PII leak detection (`123456789` caught from `123-45-6789`), (5) `NHIPolicyEnforcer` hard-locked at the `MCPToolRegistry.invoke()` boundary, and (6) SHA-256 hash-chained append-only `AuditLog` (`prev_hash` → `entry_hash`) with `/api/banking/audit/verify`.
- **Strongest Alternative:** Prompt-only safety instructions + standard mutable log table.
- **Why Chosen:** Prompt instructions are advisory and bypassable via indirect injection or obfuscation. Enforcing invariants in deterministic code at the tool, DB, and output boundaries ensures fail-closed behavior even if an LLM is compromised. Hash chaining makes post-hoc tampering detectable during compliance audits.
- **Trade-off:** Small CPU cost per redaction/hash check (<1 ms); zero meaningful UX impact.

---

## ADR-005: Live Model Calibration, Honest Telemetry & Bounded Benchmark Concurrency

- **Status:** Accepted
- **Decision:** Scope `abstain=true` strictly to disputed charges/freezes with missing/conflicting Reg-E facts (separating routine `general_deposit_inquiry` `TIER_0` requests), provide an explicit confidence rubric, calibrate default `hybrid_confidence_threshold=0.78` with high-value `TIER_2` escalation (`>= $1,000` and confidence `< max(threshold, 0.80)`), validate open-weight JSON against the pack's Pydantic contract inside `ThreeTrackRouter.route(..., response_validator=...)` so syntactically valid yet schema-invalid outputs escalate to Frontier instead of failing silently, replace hardcoded cache savings with real `cached_input_tokens` accounting, and parallelize both the main benchmark and RSI evaluations with bounded `ThreadPoolExecutor(max_workers=5)` for live API runs.
- **Strongest Alternative:** High static threshold (`0.82`), `json.loads()`-only escalation checks, sequential execution, and placeholder telemetry constants.
- **Why Chosen:** Empirical live OpenRouter runs revealed three real failure modes: (1) `gpt-4o` over-abstaining on short `TIER_0` inquiries, (2) `llama-3.3-70b-instruct` clustering at `0.78–0.80` confidence (91.3% escalation), and (3) valid JSON responses missing required fields / enums slipping past `json.loads()` in Tiered Hybrid (dropping schema validity from 100% to 91.3% and Macro-F1 from ~0.93 to 0.597). Prompt calibration fixed escalation (`91.3% → 8.7%`, 84.5% cost savings vs Frontier), and `response_validator` closes the schema-slip gap deterministically. Honest metrics (real cache savings) prevent misleading scorecards.
- **Trade-off:** Concurrent benchmark threads share a single `SQLiteCheckpointStore` when run in-process, which requires `RLock` + WAL mode (implemented in `checkpoints.py`).

---

## ADR-006: Server-Sent Events (SSE) for Live Agent Execution Streaming

- **Status:** Accepted
- **Decision:** Stream 6-stage graph events via FastAPI `StreamingResponse` (`text/event-stream`) backed by a worker thread pushing `GraphEvent` objects into an `asyncio.Queue` via `loop.call_soon_threadsafe`. Parse client-side via `fetch` + `ReadableStream` + `AbortController` + strict Zod validation.
- **Strongest Alternative:** WebSockets or client polling.
- **Why Chosen:** Agent execution streaming is strictly server-to-client unidirectional per investigation run. SSE works over standard HTTP/1.1 & HTTP/2, traverses enterprise proxies cleanly, supports clean `AbortController` cancellation, and avoids WebSocket connection-state lifecycle bugs. Polling wastes requests and hides real-time node transitions.
- **Trade-off:** Unidirectional channel; human HITL approvals use explicit idempotent `POST` requests (which is preferable for mutating financial actions anyway).

---

## ADR-007: Strict TypeScript + Zod Discriminated Unions + Native HTML Primitives

- **Status:** Accepted
- **Decision:** Build the standalone Banking Dispute Handler Operations Workbench (`web/`, port `3001`) with Next.js 16, React 19, Tailwind v4, `strict: true`, `noUncheckedIndexedAccess: true`, `exactOptionalPropertyTypes: true`, and `noImplicitReturns: true`. Validate every REST response and SSE event frame with Zod discriminated unions (`web/lib/contracts.ts`). Use native `<dialog>` (`showModal()`), semantic `<table>`, and `aria-live="polite"` regions.
- **Strongest Alternative:** Untyped fetch wrappers with `as Type` assertions and heavy component libraries.
- **Why Chosen:** Runtime API/SSE drift between Python and TypeScript is a primary source of silent UI bugs. Zod validation fails loudly at the network boundary. Native `<dialog>` gives focus trapping, Escape dismissal, and top-layer backdrop for free without third-party modal bugs.
- **Trade-off:** Slightly more upfront schema code, offset by eliminating runtime `undefined` crashes and unsafe casts.

---

## ADR-008: Verification Pyramid (Static Analysis + Financial/Security/SSE/UI Tests)

- **Status:** Accepted
- **Decision:** Enforce automated gates across every layer in `.github/workflows/ci.yml`: `ruff check` (`E,F,I,UP,B,SIM,BLE,S,RUF,DTZ`), `ruff format --check` (144 files), `mypy src packs` (88 files, strict defs), `pytest` (**80 offline tests**: statutory calendar boundaries, hybrid RAG recall, Unicode/PII security hardening, atomic ledger idempotency, hash-chain tamper detection, Independent Checker enforcement, OTLP/HTTP JSON export, `WorkflowRuntime` port & failed-node resume, FastAPI+SSE integration, concurrent benchmark safety, Two-Pass Discovery & BYOK endpoints, master consultant routing, and benchmark export isolation), `apps/workbench` (`tsc --noEmit`, `eslint`, `vitest run` 8 tests, `next build`), and `apps/studio` (`eslint`, `vitest run` 35 tests, `next build`).
- **Strongest Alternative:** Happy-path demo scripts and manual browser checks.
- **Why Chosen:** In regulated fintech software, correctness bugs in business-day math, double-posted credits, leaked SSNs, or bypassed HITL gates are unacceptable. Fast deterministic tests catch regressions on every change.
- **Trade-off:** Longer CI step (~15–30s total); negligible compared to incident cost.

---

## ADR-009: Pluggable `WorkflowRuntime` Port (Hexagonal Architecture: Local / DBOS / Temporal)

- **Status:** Accepted
- **Decision:** Separate **control-plane durability** (crash recovery, retries, multi-day HITL signals, SLA timers, deploy versioning) from **AI/agent node logic** behind a minimal `@runtime_checkable` `WorkflowRuntime` Protocol (`src/adlc_core/harness/runtime.py`) and factory `build_workflow_runtime()` driven by `ADLC_RUNTIME`. Keep Domain Pack nodes as pure, JSON-serializable, idempotent Python functions written once, and activate execution adapters progressively by use case:
  1. **`local` (Implemented, default):** `StateGraphHarness` + SQLite checkpoint store (`$0`, zero extra infra, instant `pytest`/CLI).
  2. **`dbos` (Planned optional adapter):** Open-source Postgres-backed durable execution reusing the existing PostgreSQL 16 container (`$0` extra infra; crash recovery, durable sleeps, queues for single-team production).
  3. **`temporal` (Planned optional adapter):** Open-source MIT self-hosted (optional Compose profile) or Temporal Cloud for high-scale, multi-team, polyglot, or multi-week SLA orchestration requiring event-sourced deterministic replay.
- **Strongest Alternative:** Adopting **LangGraph** as both agent framework and checkpointer, or mandating a self-hosted **Temporal cluster** for every workflow from day one.
- **Why Chosen:** LangGraph excels at cyclic conversational agent graphs and token streaming, but checkpoint-per-node is not full event-sourced durability (no native multi-day SLA timers or workflow-code versioning across deploys). Mandating Temporal for single-person/low-volume workflows adds cluster ops and determinism boilerplate without proportional value ("building a bus for one passenger"). The `WorkflowRuntime` port fails loudly with `NotImplementedError` if an unimplemented optional tier is requested (never silently downgrading durability).
- **Trade-off:** Domain Pack steps must remain stateless, JSON-serializable, and idempotent so they remain portable across adapters.

> **Disclaimer on Multi-Stack Coexistence (`StateGraphHarness` + `LangGraph` + `DBOS`/`Temporal`):**
> `agentichub` intentionally does **not** mandate a single orchestrator across every workload. `StateGraphHarness` drives the 5 regulated vertical packs for guaranteed stage ordering, deterministic statutory math, and minimal ops overhead, while `src/agents/spec_discovery.py` uses **LangGraph** (`interrupt()` / `Command(resume=...)`) where interactive multi-turn clarification fits better. Future expansion archetypes (multi-agent orchestration, context-layer/RAG pipelines, real-time voice agents, long-SLA workflows) select their runtime **per use case** while sharing the same `adlc_core` harness primitives (gateway, MCP risk tiers, state/memory isolation, HITL, evals, and OTel observability). See the **Client Decision Matrix** in [`README.md`](../../README.md#extending-agentichub-to-future-use-cases-client-decision-matrix).


---

## ADR-010: Harness v2 — Parallel Branches, Cooperative Stop/Cancel, Isolated Episodic Memory & Live Tokenomics

- **Date:** 2026-12-21
- **Status:** Accepted
- **Context:** Scaling across Wave 1 (Banking, Telecom, Insurance) and Wave 2 (Retail, Marketing) requires enterprise-grade harness capabilities — concurrent read-only fan-out, safe mid-run cancellation, cross-thread customer memory, and live per-domain token/cost tracking — without prematurely introducing heavy distributed orchestrators (Temporal/Kafka).
- **Decision:**
  1. **Parallel Read-Only Branches (`StateGraphHarness.run_parallel_branches`):** Execute independent stages (e.g., policy retrieval + deterministic scoring) concurrently via `ThreadPoolExecutor`, merging only mutated keys and emitting child `parallel.<name>` OTel spans.
  2. **Cooperative Stop / Cancel (`POST /api/{pack_id}/threads/{thread_id}/stop`):** Persist `cancelled` status on `CheckpointStore` and check before each node execution, preserving deterministic checkpoints instead of killing threads mid-write.
  3. **Domain-Isolated Episodic Memory (`MemoryStore` / `DatabaseMemoryStore`):** Separate cross-thread entity recall (`adlc_memory_episodes`, strictly partitioned by `(pack_id, entity_id)`) from per-thread workflow checkpoints.
  4. **Per-Domain Live Tokenomics (`TokenomicsLedger` / `GET /api/{pack_id}/tokenomics`):** Record every run's tokens, cache hits, USD cost, latency, and escalation flag into `adlc_token_ledger` with daily budget checks (`check_budget`).
- **Trade-offs & Scaling Path:**
  - Keeps single-repo local + Supabase Postgres footprint minimal and debuggable.
  - All new primitives sit behind clean `Protocol`/SQLAlchemy boundaries; if scale demands durable multi-node workflows or external MCP server fleets, `WorkflowRuntime` (ADR-009) and `MemoryStore` swap to DBOS/Temporal/pgvector without rewriting Domain Pack logic.
