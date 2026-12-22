"""Governed RSI artifact exporter: standalone rsi_lineage.json and versioned config diff."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel

from adlc_core.schemas import RSILineage


class RSIPromotionDiff(BaseModel):
    """Structured diff between baseline Gen 0 and the promoted champion generation."""

    pack_id: str
    baseline_generation: int = 0
    champion_generation: int
    immutable_invariants_verified: bool
    total_cost_reduction_pct: float
    total_f1_gain: float
    applied_mutations: list[dict[str, Any]]
    requires_hitl_approval: bool


def build_rsi_diff(lineage: RSILineage) -> RSIPromotionDiff:
    """Build a versioned promotion diff from Gen 0 to the current champion generation."""
    by_gen = {g.generation: g for g in lineage.generations}
    chain: list[dict[str, Any]] = []
    cur = by_gen.get(lineage.champion_generation)
    while cur is not None and cur.parent_generation is not None:
        for mut in cur.mutations:
            chain.append(
                {
                    "generation": cur.generation,
                    "mutation_id": mut.mutation_id,
                    "surface": mut.surface,
                    "before_value": mut.before_value,
                    "after_value": mut.after_value,
                    "description": mut.description,
                }
            )
        cur = by_gen.get(cur.parent_generation)
    chain.reverse()

    return RSIPromotionDiff(
        pack_id=lineage.pack_id,
        champion_generation=lineage.champion_generation,
        immutable_invariants_verified=lineage.immutable_invariants_verified,
        total_cost_reduction_pct=lineage.total_cost_reduction_pct,
        total_f1_gain=lineage.total_f1_gain,
        applied_mutations=chain,
        requires_hitl_approval=lineage.champion_generation > 0,
    )


def export_rsi_lineage(
    lineage: RSILineage,
    output_dir: Path | str = Path("outputs/rsi"),
) -> tuple[Path, Path]:
    """
    Validate and write standalone `rsi_lineage.json` and `rsi_diff.json` for a domain pack.

    Returns (lineage_path, diff_path).
    """
    validated = RSILineage.model_validate(lineage.model_dump())
    pack_dir = Path(output_dir) / validated.pack_id
    pack_dir.mkdir(parents=True, exist_ok=True)

    lineage_path = pack_dir / "rsi_lineage.json"
    lineage_path.write_text(validated.model_dump_json(indent=2) + "\n", encoding="utf-8")

    diff = build_rsi_diff(validated)
    diff_path = pack_dir / "rsi_diff.json"
    diff_path.write_text(diff.model_dump_json(indent=2) + "\n", encoding="utf-8")

    return lineage_path, diff_path
