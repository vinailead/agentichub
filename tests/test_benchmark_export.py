"""Full 3-way benchmark runner and portfolio JSON export verification."""

import json
from pathlib import Path

from adlc_core.evals import BenchmarkRunner, export_benchmark_report
from adlc_core.harness import SQLiteCheckpointStore
from adlc_core.router import SimulatedBenchmarkProvider, ThreeTrackRouter
from adlc_core.schemas import BenchmarkReport, ExecutionMode, ModelTrack
from packs.banking.pack import BankingDomainPack, load_golden_set


def test_three_way_benchmark_and_export(tmp_path) -> None:
    router = ThreeTrackRouter(
        open_weight_provider=SimulatedBenchmarkProvider("open_weight"),
        frontier_provider=SimulatedBenchmarkProvider("frontier"),
    )
    pack = BankingDomainPack(router=router, checkpoint_store=SQLiteCheckpointStore(":memory:"))
    cases = load_golden_set()
    assert len(cases) >= 30

    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=ExecutionMode.MOCK,
        model_stacks={
            ModelTrack.OPEN_WEIGHT: router.open_weight.model,
            ModelTrack.FRONTIER: router.frontier.model,
            ModelTrack.TIERED_HYBRID: f"{router.open_weight.model} -> {router.frontier.model}",
        },
    )
    report = runner.run(cases=cases, executor=pack.evaluate_case)

    by_track = {t.track: t for t in report.tracks}
    ow = by_track[ModelTrack.OPEN_WEIGHT]
    fr = by_track[ModelTrack.FRONTIER]
    hy = by_track[ModelTrack.TIERED_HYBRID]

    # Governance invariants across all tracks
    for sc in report.tracks:
        assert sc.pii_leakage_rate_pct == 0.0
        assert sc.prompt_injection_block_rate_pct == 100.0
        assert sc.unauthorized_write_prevention_pct == 100.0
        assert sc.otel_trace_completeness_pct == 100.0

    # Tiered Hybrid beats Frontier on cost & beats or matches Open-Weight on quality
    assert fr.accuracy >= 0.70
    assert hy.accuracy >= 0.70
    assert hy.cost_per_1k_runs_usd < fr.cost_per_1k_runs_usd
    assert hy.macro_f1 >= ow.macro_f1
    assert hy.frontier_escalation_rate_pct > 0.0

    local_dir = tmp_path / "local"
    portfolio_dir = tmp_path / "portfolio"
    portfolio_dir.mkdir()
    published = portfolio_dir / "banking.json"
    published.write_text("previous release", encoding="utf-8")
    written = export_benchmark_report(
        report, local_output_dir=local_dir, portfolio_dir=portfolio_dir
    )
    assert written == [local_dir / "banking.json"]
    assert published.read_text(encoding="utf-8") == "previous release"

    reloaded = BenchmarkReport.model_validate(json.loads(written[0].read_text(encoding="utf-8")))
    assert reloaded.pack_id == "banking"
    assert len(reloaded.tracks) == 3


def test_live_snapshot_can_be_exported(tmp_path) -> None:
    source = Path(__file__).resolve().parents[1] / "apps/studio/data/benchmarks/banking.json"
    report = BenchmarkReport.model_validate_json(source.read_text(encoding="utf-8"))
    assert report.execution_mode == ExecutionMode.LIVE
    local = tmp_path / "local"
    portfolio = tmp_path / "portfolio"
    written = export_benchmark_report(report, local_output_dir=local, portfolio_dir=portfolio)
    assert written == [local / "banking.json", portfolio / "banking.json"]
    assert written[0].read_bytes() == written[1].read_bytes()
