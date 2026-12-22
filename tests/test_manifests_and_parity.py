"""Tests for DomainPackManifest registry and Wave 2 DB/checker parity."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from adlc_core.api import create_app
from packs.marketing.checker import run_marketing_checker
from packs.retail.checker import run_retail_checker


def test_retail_and_marketing_checkers_block_violations() -> None:
    r_verdict = run_retail_checker(
        triage_output={
            "risk_tier": "TIER_1",
            "requires_hitl": False,
            "policy_citations": ["FAKE-999"],
            "rationale": "Contact buyer@example.com",
            "recommended_action": "Refund",
        },
        retrieved_section_ids={"RET-ORD-101"},
        deterministic_bundle={"requires_hitl_floor": True},
    )
    assert r_verdict.approved is False
    assert r_verdict.citation_grounded is False
    assert r_verdict.risk_tier_compliant is False
    assert r_verdict.pii_clean is False

    m_verdict = run_marketing_checker(
        triage_output={
            "risk_tier": "TIER_1",
            "requires_hitl": False,
            "policy_citations": ["BAD-1"],
            "rationale": "SSN 123-45-6789",
            "recommended_action": "Publish",
        },
        retrieved_section_ids={"MKT-FTC-101"},
        deterministic_bundle={"requires_hitl_floor": True},
    )
    assert m_verdict.approved is False
    assert m_verdict.citation_grounded is False
    assert m_verdict.risk_tier_compliant is False
    assert m_verdict.pii_clean is False


def test_manifests_api_and_wave2_audit_chains(tmp_path: Path) -> None:
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'parity.db'}",
        checkpoint_db_path=str(tmp_path / "parity_ckpt.sqlite"),
        seed_db=False,
    )
    with TestClient(app) as client:
        res = client.get("/api/manifests")
        assert res.status_code == 200
        manifests = res.json()["manifests"]
        assert [m["pack_id"] for m in manifests] == [
            "banking",
            "telecom",
            "insurance",
            "retail",
            "marketing",
        ]
        for m in manifests:
            assert m["has_isolated_db_ledger"] is True
            assert m["has_independent_checker"] is True
            assert m["has_workbench_ui"] is True
            assert m["ui_route"]
            assert m["problem_statement"]
            assert m["what_it_solves"]
            assert m["policy_summary"]
            assert m["golden_set_count"] == 100

        one = client.get("/api/manifests/insurance")
        assert one.status_code == 200
        assert one.json()["manifest"]["industry"] == "Insurance"

        missing = client.get("/api/manifests/unknown")
        assert missing.status_code == 404

        r_run = client.post(
            "/api/retail/run",
            json={
                "narrative": "Package arrived crushed and wrong SKU shipped; refund $120.00.",
                "order_value_usd": 120.0,
            },
        )
        assert r_run.status_code == 200
        assert r_run.json()["checker_verdict"]["approved"] is True
        r_verify = client.get("/api/retail/audit/verify").json()
        assert r_verify["valid"] is True
        assert r_verify["total_entries"] == 1

        m_run = client.post(
            "/api/marketing/run",
            json={
                "ad_copy": "Spring sale: 15% off running shoes. #ad disclosed clearly.",
                "spend_usd": 2500.0,
            },
        )
        assert m_run.status_code == 200
        assert m_run.json()["checker_verdict"]["approved"] is True
        m_verify = client.get("/api/marketing/audit/verify").json()
        assert m_verify["valid"] is True
        assert m_verify["total_entries"] == 1
