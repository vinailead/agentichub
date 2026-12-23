"""Verify the snapshots consumed by Studio against the published release."""

import json
from pathlib import Path

import pytest


@pytest.mark.parametrize("pack", ["banking", "telecom", "insurance", "retail", "marketing"])
def test_release_evidence(pack: str) -> None:
    root = Path(__file__).resolve().parents[1]
    filename = f"{pack}.json"
    source = root / "artifacts/benchmarks" / filename
    studio = root / "apps/studio/data/benchmarks" / filename
    assert source.read_bytes() == studio.read_bytes()
    data = json.loads(source.read_text(encoding="utf-8"))
    assert data["pack_id"] == pack
    assert data["execution_mode"] == "live"
    assert data["dataset_summary"]["total_cases"] == 25
    rows = [
        row.replace("**", "").split("|")
        for row in (root / "README.md").read_text(encoding="utf-8").splitlines()
        if row.lower().startswith(f"| **{pack}**")
    ]
    assert len(rows) == len(data["tracks"]) == 3
    for row, track in zip(rows, data["tracks"], strict=True):
        assert row[2].strip().lower().replace("-", "_").replace(" ", "_") == track["track"]
        assert row[3].strip() == f"{track['accuracy']:.1%}"
        assert row[4].strip() == f"{track['macro_f1']:.3f}"
