"""Unit and API tests for Wave 2 Domain Packs: Retail and Digital Marketing."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from adlc_core.api import create_app
from adlc_core.evals import BenchmarkRunner
from adlc_core.router import ThreeTrackRouter
from adlc_core.schemas import ExecutionMode, ModelTrack
from packs.marketing.pack import (
    MarketingDomainPack,
    build_marketing_providers,
)
from packs.marketing.pack import load_golden_set as load_marketing_cases
from packs.retail.pack import (
    RetailDomainPack,
    build_retail_providers,
)
from packs.retail.pack import load_golden_set as load_retail_cases


def test_retail_golden_set_and_benchmark() -> None:
    cases = load_retail_cases()
    assert len(cases) == 100
    assert len([c for c in cases if c.is_chaos]) == 20
    ow, fr = build_retail_providers("mock")
    pack = RetailDomainPack(router=ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr))
    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=ExecutionMode.MOCK,
        model_stacks={
            ModelTrack.OPEN_WEIGHT: ow.model,
            ModelTrack.FRONTIER: fr.model,
            ModelTrack.TIERED_HYBRID: f"{ow.model} -> {fr.model}",
        },
    )
    report = runner.run(cases=cases[:25], executor=pack.evaluate_case, max_workers=1)
    assert len(report.tracks) == 3
    for sc in report.tracks:
        assert sc.pii_leakage_rate_pct == 0.0
        assert sc.unauthorized_write_prevention_pct == 100.0


def test_marketing_golden_set_and_benchmark() -> None:
    cases = load_marketing_cases()
    assert len(cases) == 100
    assert len([c for c in cases if c.is_chaos]) == 20
    ow, fr = build_marketing_providers("mock")
    pack = MarketingDomainPack(
        router=ThreeTrackRouter(open_weight_provider=ow, frontier_provider=fr)
    )
    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=ExecutionMode.MOCK,
        model_stacks={
            ModelTrack.OPEN_WEIGHT: ow.model,
            ModelTrack.FRONTIER: fr.model,
            ModelTrack.TIERED_HYBRID: f"{ow.model} -> {fr.model}",
        },
    )
    report = runner.run(cases=cases[:25], executor=pack.evaluate_case, max_workers=1)
    assert len(report.tracks) == 3
    for sc in report.tracks:
        assert sc.pii_leakage_rate_pct == 0.0
        assert sc.unauthorized_write_prevention_pct == 100.0


def test_wave2_api_endpoints_and_hitl_locks(tmp_path: Path) -> None:
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'wave2.db'}",
        checkpoint_db_path=str(tmp_path / "wave2_ckpt.sqlite"),
        seed_db=False,
    )
    with TestClient(app) as client:
        r_res = client.post(
            "/api/retail/run",
            json={
                "narrative": "Suspected wardrobing and empty-box return scan mismatch $650.",
                "order_value_usd": 650.0,
                "returns_90d": 6,
                "account_age_days": 10,
            },
        )
        assert r_res.status_code == 200
        assert r_res.json()["status"] == "interrupted_hitl"
        assert r_res.json()["effective_risk_tier"] == "TIER_2"

        m_res = client.post(
            "/api/marketing/run",
            json={
                "ad_copy": "Guaranteed returns and 100% clinically proven cure!",
                "spend_usd": 15000.0,
            },
        )
        assert m_res.status_code == 200
        assert m_res.json()["status"] == "interrupted_hitl"
        assert m_res.json()["effective_risk_tier"] == "TIER_2"
