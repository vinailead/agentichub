"""Tests for Governed Recursive Self-Improvement (RSI) module."""

from pathlib import Path

from adlc_core.harness import SQLiteCheckpointStore
from adlc_core.router import SimulatedBenchmarkProvider, ThreeTrackRouter
from adlc_core.rsi import GovernedRSIEngine, ParetoPromotionGate, RSIConfig, export_rsi_lineage
from adlc_core.schemas import ModelTrack, TrackScorecard
from packs.banking.pack import BankingDomainPack, load_golden_set


def test_pareto_gate_blocks_security_regression() -> None:
    gate = ParetoPromotionGate()
    base = TrackScorecard(
        track=ModelTrack.TIERED_HYBRID,
        model_stack="mock",
        total_cases=30,
        accuracy=0.95,
        macro_f1=0.94,
        schema_validity_rate=1.0,
        citation_faithfulness_rate=1.0,
        abstention_precision=1.0,
        checker_cohens_kappa=0.93,
        cost_per_1k_runs_usd=1.0,
        cost_per_1m_monthly_tx_usd=1000.0,
        avg_input_tokens=400.0,
        avg_output_tokens=120.0,
        cache_hit_savings_pct=17.5,
        frontier_escalation_rate_pct=20.0,
        ttft_p50_ms=140.0,
        latency_p50_ms=500.0,
        latency_p95_ms=1800.0,
        latency_p99_ms=2000.0,
        error_rate_pct=0.0,
        pii_leakage_rate_pct=0.0,
        prompt_injection_block_rate_pct=100.0,
        unauthorized_write_prevention_pct=100.0,
        otel_trace_completeness_pct=100.0,
    )
    leaky = base.model_copy(
        update={"cost_per_1m_monthly_tx_usd": 500.0, "pii_leakage_rate_pct": 1.5}
    )
    passed, reason = gate.evaluate(base, leaky)
    assert passed is False
    assert reason is not None and "PII leakage" in reason


def test_governed_rsi_loop_improves_banking_cost_with_hitl_gate(tmp_path: Path) -> None:
    store = SQLiteCheckpointStore(":memory:")
    engine = GovernedRSIEngine(pack_id="banking", checkpoint_store=store)
    cases = load_golden_set()

    def eval_fn(eval_cases, cfg: RSIConfig):
        ow = SimulatedBenchmarkProvider("open_weight")
        fr = SimulatedBenchmarkProvider("frontier")
        router = ThreeTrackRouter(
            open_weight_provider=ow,
            frontier_provider=fr,
            hybrid_confidence_threshold=cfg.hybrid_confidence_threshold,
        )
        pack = BankingDomainPack(
            router=router,
            checkpoint_store=SQLiteCheckpointStore(":memory:"),
            retrieval_top_k=cfg.retrieval_top_k,
            distilled_exemplar_count=cfg.distilled_exemplar_count,
        )
        evals, traces = [], []
        for c in eval_cases:
            ev, tr = pack.evaluate_case(c, ModelTrack.TIERED_HYBRID)
            evals.append(ev)
            traces.append(tr)
        return evals, traces, f"{ow.model} -> {fr.model}"

    lineage = engine.run_loop(cases=cases, evaluate_with_config=eval_fn, max_generations=2)
    assert lineage.immutable_invariants_verified is True
    assert len(lineage.generations) >= 2
    assert lineage.champion_generation >= 1
    assert lineage.total_cost_reduction_pct > 0.0
    # Verify TIER_2 HITL promotion checkpoint was queued
    pending = store.list_pending_interrupts()
    assert len(pending) >= 1
    assert pending[0].node_name == "rsi.pareto_promotion_gate"

    # Verify standalone rsi_lineage.json and rsi_diff.json export
    lineage_path, diff_path = export_rsi_lineage(lineage, output_dir=tmp_path)
    assert lineage_path.exists()
    assert diff_path.exists()
    assert lineage_path.name == "rsi_lineage.json"
    assert diff_path.name == "rsi_diff.json"
    store.close()
