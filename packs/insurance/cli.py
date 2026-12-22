"""CLI for the Insurance Domain Pack (`adlc-insurance`)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from adlc_core.evals import BenchmarkRunner
from adlc_core.router import ThreeTrackRouter
from adlc_core.schemas import ExecutionMode, ModelTrack
from packs.insurance.pack import InsuranceDomainPack, build_insurance_providers, load_golden_set

console = Console()


def _build_pack(mode: str) -> InsuranceDomainPack:
    ow, fr = build_insurance_providers(mode=mode)
    router = ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
    return InsuranceDomainPack(router=router)


def cmd_benchmark(args: argparse.Namespace) -> None:
    pack = _build_pack(args.mode)
    ow, fr = build_insurance_providers(mode=args.mode)
    cases = load_golden_set()[: args.limit]
    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=ExecutionMode(args.mode),
        model_stacks={
            ModelTrack.OPEN_WEIGHT: ow.model,
            ModelTrack.FRONTIER: fr.model,
            ModelTrack.TIERED_HYBRID: f"{ow.model} -> {fr.model}",
        },
    )
    report = runner.run(cases=cases, executor=pack.evaluate_case, max_workers=4)

    table = Table(title=f"Insurance 3-Way Benchmark ({args.mode}, n={len(cases)})")
    table.add_column("Track")
    table.add_column("Macro-F1")
    table.add_column("Citations")
    table.add_column("Cost/1k")
    table.add_column("P95 ms")
    for m in report.tracks:
        table.add_row(
            m.track.value,
            f"{m.macro_f1:.3f}",
            f"{m.citation_faithfulness_rate:.1%}",
            f"${m.cost_per_1k_runs_usd:.3f}",
            f"{m.latency_p95_ms:.0f}",
        )
    console.print(table)
    if args.export:
        out = Path("outputs/benchmarks/insurance.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        console.print(f"Exported benchmark report to {out}")


def cmd_demo(args: argparse.Namespace) -> None:
    pack = _build_pack(args.mode)
    cases = load_golden_set()
    case = next((c for c in cases if c.case_id == args.case_id), cases[0])
    state, trace = pack.run_case(
        case_id=case.case_id,
        input_payload=case.input_payload,
        track=ModelTrack(args.track),
    )
    console.print_json(
        json.dumps(
            {
                "case_id": case.case_id,
                "status": state.get("status"),
                "triage_output": state.get("triage_output"),
                "checker_verdict": state.get("checker_verdict"),
                "spans": len(trace.spans),
            },
            indent=2,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="adlc-insurance")
    sub = parser.add_subparsers(dest="command", required=True)

    p_bench = sub.add_parser("benchmark", help="Run 3-way Insurance FNOL benchmark")
    p_bench.add_argument("--mode", choices=["mock", "live"], default="mock")
    p_bench.add_argument("--limit", type=int, default=100)
    p_bench.add_argument("--export", action="store_true")
    p_bench.set_defaults(func=cmd_benchmark)

    p_demo = sub.add_parser("demo", help="Run a single Insurance FNOL case")
    p_demo.add_argument("--case-id", default="INS-002")
    p_demo.add_argument("--mode", choices=["mock", "live"], default="mock")
    p_demo.add_argument("--track", default=ModelTrack.TIERED_HYBRID.value)
    p_demo.set_defaults(func=cmd_demo)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
