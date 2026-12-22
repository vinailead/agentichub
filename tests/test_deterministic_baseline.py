"""Tests for Track 0: Deterministic-Only ($0.00) baseline and policy check evidence table."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from adlc_core.api import create_app
from adlc_core.evals.deterministic_baseline import run_deterministic_baseline


def test_deterministic_baseline_all_five_packs() -> None:
    for pack_id in ("banking", "telecom", "insurance", "retail", "marketing"):
        report = run_deterministic_baseline(pack_id)
        assert report.total_cases == 100
        assert report.llm_calls == 0
        assert report.cost_usd == 0.0
        assert report.injections_blocked == report.injections_total
        assert len(report.sample_checks) == 3


def test_deterministic_baseline_api_and_root_cause_diagnosis(tmp_path: Path) -> None:
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'baseline.db'}",
        checkpoint_db_path=str(tmp_path / "baseline_ckpt.sqlite"),
        seed_db=False,
    )
    with TestClient(app) as client:
        manifests = client.get("/api/manifests").json()["manifests"]
        for m in manifests:
            assert m["root_cause_diagnosis"]

        res = client.get("/api/insurance/deterministic-baseline")
        assert res.status_code == 200
        b = res.json()["baseline"]
        assert b["cost_usd"] == 0.0
        assert b["llm_calls"] == 0
        assert b["total_cases"] == 100

        missing = client.get("/api/unknown/deterministic-baseline")
        assert missing.status_code == 404
