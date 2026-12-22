# How We Built This — Reflections, Trade-offs & Decisions

Most engineering docs only show the final diagram, as if every decision was obvious from day one. This file is the honest version: **how we questioned assumptions, compared alternatives, admitted what was missing, and chose what fit the job without lowering our standards.**

---

## Our Working Principle

Every step gets three questions before we accept it:
1. **What problem does this actually solve right now?** (Not what sounds impressive on a slide.)
2. **What are we giving up, or what could still break?** (Honest trade-offs, no hand-waving.)
3. **Is there a simpler standard way that keeps our options open later?**

---

## 1. Don't Build a Bus for One Passenger (LangGraph vs. Temporal vs. Custom)

**The question:** We wanted real production capability—crash recovery, checkpoints, pause/resume for human approvals—not a fragile demo. Should we use LangGraph? Temporal? Something else?

**What we challenged:**
- **Blindly using LangGraph:** Popular for agents, great for looping conversations and token streaming. But a node snapshot checkpointer is *not* the same as full crash recovery, multi-day SLA timers, or safely updating running workflows during a deploy.
- **Blindly running Temporal on day one:** Temporal is the gold standard for durable execution—and its open-source version is free to self-host. But operating a Temporal cluster for a single-person, cash-constrained lab adds real complexity and overhead when we only have a few workflows. (And Temporal Cloud costs money.)

**What we chose instead:**
We separated **how a step runs** from **what the step does** ([ADR-009](adr/README.md#adr-009-pluggable-workflowruntime-port-hexagonal-architecture-local--dbos--temporal)):
- Wrote one small `WorkflowRuntime` contract (`run` / `resume`).
- Kept our domain steps as plain, testable Python functions.
- Picked adapters by need via `ADLC_RUNTIME`:
  - `local` (default): Our lightweight `StateGraphHarness` + SQLite checkpoints — `$0`, zero extra infrastructure, instant tests.
  - `dbos` (when a Postgres-backed app needs crash recovery & timers): Open-source, runs inside the Postgres 16 we already have — `$0` extra services.
  - `temporal` (when scale/multi-team SLAs truly justify it): Drop in later without rewriting the banking, RAG, security, or ledger logic.

**Honest check:** If someone asks for `dbos` or `temporal` before we build those adapters, the code **fails loudly** instead of quietly falling back to `local`. Pretending durability exists when it doesn't is worse than not having it.

---

## 2. Observability Without Heavy Baggage (OTLP to Jaeger)

**The gap we caught:** `docker-compose.yml` had a Jaeger container ready to receive traces on port `4318`, yet our tracer only kept spans in memory. That looked complete on paper, not in practice.

**The choice:** Instead of pulling in the full `opentelemetry-sdk` + gRPC/protobuf dependency tree just to send traces, we added ~90 lines converting our spans directly to Jaeger's standard **OTLP/HTTP JSON** endpoint using `httpx` (already installed).

**Honest trade-off:** It fails open so a down Jaeger instance never blocks a customer dispute. Today it sends synchronously with a short timeout; under heavy production traffic, we'd move it to a background batch queue.

---

## 3. Failover & Seeing Inside Every Step (Driven by Real Friction)

**What triggered it:** While testing live against OpenRouter, a `403 Forbidden` stopped a run mid-way. Looking at the UI, two real gaps stood out:
1. You couldn't click a stage or trace span to see *why* it made a decision or what failed.
2. When a step failed, the server didn't save a `failed` checkpoint—so you had to start over from Stage 1 instead of picking up where it stopped.

**What we changed:**
- On any unexpected error, the harness now saves a `failed` checkpoint with `failed_node`, and the API exposes `POST /api/banking/disputes/{id}/resume` so an analyst (or retry) resumes right at the failed node without re-running earlier steps.
- In the UI, every stage card and trace span is now expandable to show structured details—**strictly redacted and safe** (policy citations, model used, token counts, cost, Checker findings, errors; never raw PII or hidden secrets).

**Why it matters:** In regulated banking, a dropped API call or a closed laptop shouldn't wipe out an investigation, and analysts need to inspect the evidence behind every automated step.

---

## 4. Keep Docs, Specs & Defaults Honest With the Code

**What we caught during review:**
- `packs/banking/plan.md` still described an old 5-stage BM25 flow even though the code was a 6-stage hybrid-RAG + 2-layer Checker pipeline.
- `spec.md` and `eval_rubric.yaml` disagreed on release gates (`99%` vs `98%` schema validity, `95%` vs `90%` citations, latency missing from the rubric).
- `RSIConfig` still defaulted to `0.82` confidence after ADR-005 calibrated the router to `0.78`.
- The RSI docs promised standalone `rsi_lineage.json` and diff files, while they were only embedded inside `banking.json`.
- There was no CI file enforcing the checks described in ADR-008.

**The choice:** Fix every one of those mismatches directly instead of leaving "good enough" documentation behind. Stale specs erode trust faster than missing features.

---

## 5. Be Honest About Benchmarks & Mock Numbers

**What we noticed:** Earlier mock runs in `outputs/benchmarks/banking.json` showed a `0.7091` Macro-F1 that failed our own `0.85` gate. In `agentichub`, all 5 packs now carry **25-case live OpenRouter reports** inside `artifacts/benchmarks/` (preserving full `sdd_artifacts`), including honest lower baselines on Wave 2 (`retail`, `marketing`) kept visible as RSI improvement targets.

**The choice:** Keep transient test exports in gitignored `outputs/benchmarks/`, don't massage thresholds to make weak scores look green, and never confuse mock runs with live proof. Full 100-case live 3-way refreshes remain explicitly deferred until ready to spend the API budget.

---

## Takeaways for Future Waves

- **Separate durability from business logic** so every new industry pack stays portable across `local`, `dbos`, and `temporal`.
- **Treat gaps caught during real testing as first-class work** (like the 403 failover and trace inspection), not footnotes.
- **Keep one source of truth** across specs, rubrics, defaults, ADRs, and CI—whenever code moves ahead, update the docs in the same commit.
- **Never hide weak spots behind mock metrics**—document what passed, what failed, and what is intentionally deferred.
