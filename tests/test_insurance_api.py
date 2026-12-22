"""API, SSE, idempotent payout ledger, and audit chain tests for the Insurance pack."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from adlc_core.api import create_app


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'insurance_test.db'}",
        checkpoint_db_path=str(tmp_path / "insurance_ckpt.sqlite"),
        seed_db=True,
    )
    return TestClient(app)


def test_insurance_claims_sse_hitl_idempotency_and_audit(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        res = client.get("/api/insurance/claims")
        assert res.status_code == 200
        claims = res.json()["claims"]
        assert len(claims) >= 6

        # Run a high-value auto claim (clm-101: $2400 loss - $500 ded = $1900 >= $1000 -> TIER_2 HITL)
        with client.stream(
            "POST",
            "/api/insurance/claims/clm-101/run",
            json={"track": "tiered_hybrid", "mode": "mock"},
        ) as sse:
            assert sse.status_code == 200
            body = "".join(sse.iter_text())
            assert "run_complete" in body

        detail = client.get("/api/insurance/claims/clm-101").json()["claim"]
        assert detail["status"] == "interrupted_hitl"
        assert detail["risk_tier"] == "TIER_2"
        assert detail["recommended_payout_usd"] == 1900.0

        # Idempotent HITL payout approval
        hitl1 = client.post(
            "/api/insurance/claims/clm-101/hitl",
            json={
                "approved": True,
                "reviewer": "adj-jane",
                "review_note": "Approved hail payout",
                "idempotency_key": "idem-clm-101-test",
            },
        )
        assert hitl1.status_code == 200
        assert hitl1.json()["status"] == "disbursed"
        assert hitl1.json()["replayed"] is False

        hitl2 = client.post(
            "/api/insurance/claims/clm-101/hitl",
            json={
                "approved": True,
                "reviewer": "adj-jane",
                "review_note": "Duplicate click",
                "idempotency_key": "idem-clm-101-test",
            },
        )
        assert hitl2.status_code == 200
        assert hitl2.json()["replayed"] is True
        assert hitl2.json()["payout"]["ledger_ref"] == hitl1.json()["payout"]["ledger_ref"]

        # Verify hash-chained audit trail & Harness v2 tokenomics/memory endpoints
        verify = client.get("/api/insurance/audit/verify").json()
        assert verify["valid"] is True
        assert verify["total_entries"] >= 3

        tok = client.get("/api/insurance/tokenomics").json()
        assert tok["pack_id"] == "insurance"
        assert tok["total_runs"] >= 1

        mem = client.get("/api/insurance/memory/POL-AUTO-1001").json()
        assert mem["pack_id"] == "insurance"
        assert len(mem["episodes"]) >= 1
