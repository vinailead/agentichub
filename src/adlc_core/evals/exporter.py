"""Exports validated BenchmarkReport JSON artifacts into artifacts/benchmarks."""

from __future__ import annotations

import os
from pathlib import Path

from adlc_core.schemas import BenchmarkReport, ExecutionMode

DEFAULT_PORTFOLIO_BENCHMARK_DIR = Path(
    os.getenv(
        "PORTFOLIO_BENCHMARK_DIR",
        "artifacts/benchmarks",
    )
)


def export_benchmark_report(
    report: BenchmarkReport,
    local_output_dir: Path | str = Path("outputs/benchmarks"),
    portfolio_dir: Path | str | None = DEFAULT_PORTFOLIO_BENCHMARK_DIR,
) -> list[Path]:
    """Write a local report. Only live runs may update the secondary portfolio copy.

    Args:
        report: Validated benchmark report payload to serialize.
        local_output_dir: Transient (gitignored) output directory for test/local runs.
        portfolio_dir: Published benchmark directory (`artifacts/benchmarks` by default),
            or ``None`` to skip overwriting committed live benchmarks.

    Returns:
        List of written JSON file paths.
    """
    validated = BenchmarkReport.model_validate(report.model_dump())
    serialized = validated.model_dump_json(indent=2) + "\n"

    written: list[Path] = []
    local_dir = Path(local_output_dir)
    local_dir.mkdir(parents=True, exist_ok=True)
    local_path = local_dir / f"{validated.pack_id}.json"
    local_path.write_text(serialized, encoding="utf-8")
    written.append(local_path)

    if portfolio_dir is not None and validated.execution_mode == ExecutionMode.LIVE:
        target_dir = Path(portfolio_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / f"{validated.pack_id}.json"
        target_path.write_text(serialized, encoding="utf-8")
        written.append(target_path)

    return written
