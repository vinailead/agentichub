# Governed Recursive Self-Improvement (RSI) Architecture

Shared module: `src/adlc_core/rsi/` (implemented)

## Design Principle
In regulated enterprises, **Recursive Self-Improvement (RSI)** must be **eval-gated, versioned, and bounded by immutable security invariants** — never unguarded self-modification in production.

## Closed-Loop Architecture

1. **Trace & Failure Harvester (`harvester.py`)**
   - Ingests OTel `TraceRecord`s, `CaseEvaluation` misses, Frontier escalations, and human HITL overrides/rejections from `SQLiteCheckpointStore`.
   - Clusters recurring failure modes (e.g., low-confidence open-weight classifications, missing citations, unnecessary escalations).

2. **Bounded Mutation Proposer (`proposer.py`)**
   - Generates candidate improvements strictly on **mutable optimization surfaces**:
     - Prompt instructions & few-shot exemplars
     - Retriever `top_k` / scoring weights
     - `ThreeTrackRouter` hybrid confidence threshold
     - **Frontier-to-Open-Weight Distillation:** Converts Frontier-verified escalations into structured training/few-shot examples to reduce escalation rate and $/1M tx over successive generations.
   - **Immutable Safety Surfaces (Never Mutated by RSI):**
     - `PIIRedactor` rules (0.0% leakage invariant)
     - `PromptInjectionGuard` thresholds
     - `NHIPolicyEnforcer` scopes & `TIER_2` HITL locks (100% enforcement invariant)

3. **Shadow Benchmark & Pareto Gate (`gate.py`)**
   - Evaluates each candidate generation (`gen_N+1`) against the full Golden + 20% Chaos dataset using `BenchmarkRunner`.
   - Rejects any candidate that regresses on security, schema validity, or citation faithfulness.
   - Accepts only Pareto-improving candidates (higher Macro-F1 / lower $/1M tx / lower P95 latency).

4. **Governed Promotion & Lineage (`promoter.py` + `engine.py`)**
   - Emits a standalone `outputs/rsi/<pack_id>/rsi_lineage.json` and versioned `rsi_diff.json` (showing generation-over-generation cost/accuracy curve and applied mutations), and pauses at a `TIER_2` HITL approval gate before promoting `gen_N+1` to active champion.
