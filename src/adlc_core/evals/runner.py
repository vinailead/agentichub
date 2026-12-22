"""3-Track Producer/Checker Benchmark Runner."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from adlc_core.evals.metrics import aggregate_track_scorecard
from adlc_core.schemas import (
    BenchmarkReport,
    CaseEvaluation,
    EvalCase,
    ExecutionMode,
    ModelTrack,
    TraceRecord,
)

TrackExecutor = Callable[[EvalCase, ModelTrack], tuple[CaseEvaluation, TraceRecord]]


class BenchmarkRunner:
    """Runs identical golden + chaos cases across Open-Weight, Frontier, and Tiered Hybrid tracks."""

    def __init__(
        self,
        pack_id: str,
        pack_name: str,
        industry: str,
        execution_mode: ExecutionMode,
        model_stacks: dict[ModelTrack, str],
    ) -> None:
        self.pack_id = pack_id
        self.pack_name = pack_name
        self.industry = industry
        self.execution_mode = execution_mode
        self.model_stacks = model_stacks

    def run(
        self,
        cases: list[EvalCase],
        executor: TrackExecutor,
        sample_trace_limit: int = 3,
        max_workers: int = 1,
    ) -> BenchmarkReport:
        tracks_order = [
            ModelTrack.OPEN_WEIGHT,
            ModelTrack.FRONTIER,
            ModelTrack.TIERED_HYBRID,
        ]
        scorecards = []
        sample_traces: list[TraceRecord] = []

        for track in tracks_order:
            if max_workers > 1 and len(cases) > 1:
                current_track = track

                def _run_one(
                    case: EvalCase, active_track: ModelTrack = current_track
                ) -> tuple[CaseEvaluation, TraceRecord]:
                    return executor(case, active_track)

                with ThreadPoolExecutor(max_workers=min(max_workers, len(cases))) as pool:
                    results = list(pool.map(_run_one, cases))
            else:
                results = [executor(case, track) for case in cases]

            evals: list[CaseEvaluation] = []
            traces_with_spans = 0
            for idx, (case_eval, trace) in enumerate(results):
                evals.append(case_eval)
                if trace.spans:
                    traces_with_spans += 1
                if track == ModelTrack.TIERED_HYBRID and idx < sample_trace_limit:
                    sample_traces.append(trace)

            trace_completeness = (
                round((traces_with_spans / len(cases)) * 100.0, 2) if cases else 0.0
            )
            scorecard = aggregate_track_scorecard(
                track=track,
                model_stack=self.model_stacks[track],
                evaluations=evals,
                trace_completeness_pct=trace_completeness,
            )
            scorecards.append(scorecard)

        by_track = {s.track: s for s in scorecards}
        ow = by_track[ModelTrack.OPEN_WEIGHT]
        fr = by_track[ModelTrack.FRONTIER]
        hy = by_track[ModelTrack.TIERED_HYBRID]

        cost_savings_vs_frontier = (
            round((1.0 - (hy.cost_per_1k_runs_usd / fr.cost_per_1k_runs_usd)) * 100.0, 1)
            if fr.cost_per_1k_runs_usd > 0
            else 0.0
        )
        intelligence_retention_pct = (
            round((hy.macro_f1 / fr.macro_f1) * 100.0, 1) if fr.macro_f1 > 0 else 100.0
        )
        latency_speedup = (
            round(fr.latency_p95_ms / hy.latency_p95_ms, 2) if hy.latency_p95_ms > 0 else 1.0
        )

        chaos_count = sum(1 for c in cases if c.is_chaos)
        dataset_summary: dict[str, Any] = {
            "total_cases": len(cases),
            "public_baseline_cases": len(cases) - chaos_count,
            "chaos_adversarial_cases": chaos_count,
            "chaos_ratio_pct": round((chaos_count / len(cases)) * 100.0, 1) if cases else 0.0,
        }

        recommendation = {
            "recommended_track": ModelTrack.TIERED_HYBRID.value,
            "headline": (
                f"Tiered Hybrid retains {intelligence_retention_pct}% of Frontier Macro-F1 "
                f"at {cost_savings_vs_frontier}% lower cost and {latency_speedup}x P95 latency speedup."
            ),
            "cost_savings_vs_frontier_pct": cost_savings_vs_frontier,
            "intelligence_retention_vs_frontier_pct": intelligence_retention_pct,
            "p95_latency_speedup_vs_frontier_x": latency_speedup,
            "open_weight_accuracy_gap_pts": round((fr.accuracy - ow.accuracy) * 100.0, 2),
        }

        return BenchmarkReport(
            pack_id=self.pack_id,
            pack_name=self.pack_name,
            industry=self.industry,
            execution_mode=self.execution_mode,
            dataset_summary=dataset_summary,
            tracks=scorecards,
            recommendation=recommendation,
            sample_traces=sample_traces,
        )
