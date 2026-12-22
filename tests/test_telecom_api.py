"""End-to-end API, SSE, idempotent ledger, and hash-chained audit tests for Telecom."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from adlc_core.api import create_app


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'telecom_test.sqlite'}",
        checkpoint_db_path=str(tmp_path / "ckpt.sqlite"),
        seed_db=True,
    )
    return TestClient(app)


def test_telecom_summary_and_list(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        s = client.get("/api/telecom/summary")
        assert s.status_code == 200
        body = s.json()
        assert body["total_interactions"] == 12
        assert body["audit_chain_valid"] is True
        assert body["coaching_required"] >= 1
        assert body["high_churn_risk"] >= 1
        assert len(body["root_cause_breakdown"]) >= 3

        lst = client.get("/api/telecom/interactions")
        assert lst.status_code == 200
        assert lst.json()["total"] == 12

        coaching = client.get("/api/telecom/interactions?coaching_only=true")
        assert coaching.status_code == 200
        assert all(i["qa_coaching_required"] for i in coaching.json()["interactions"])


def test_telecom_create_stream_and_hitl_idempotency(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        created = client.post(
            "/api/telecom/interactions",
            json={
                "subscriber_id": "SUB-001",
                "channel": "voice_transcript",
                "agent_id": "rep-qa",
                "transcript": "My SSN is 123-45-6789. Ready to port out unless you apply a $90 loyalty credit.",
                "proposed_credit_usd": "90.00",
                "cpni_verified": True,
            },
        )
        assert created.status_code == 201
        assert created.json()["pii_redacted_count"] >= 1
        inter_id = created.json()["interaction"]["id"]
        assert "123-45-6789" not in created.json()["interaction"]["transcript_preview"]

        stream = client.get(
            f"/api/telecom/interactions/{inter_id}/stream?track=tiered_hybrid&mode=mock"
        )
        assert stream.status_code == 200
        assert "hitl_paused" in stream.text

        dossier = client.get(f"/api/telecom/interactions/{inter_id}")
        assert dossier.status_code == 200
        assert dossier.json()["interaction"]["status"] == "pending_hitl"

        approve = client.post(
            f"/api/telecom/interactions/{inter_id}/hitl",
            json={
                "approved": True,
                "reviewer": "qa_lead",
                "review_note": "Approved retention offer",
                "idempotency_key": "tel-idem-001",
                "mode": "mock",
            },
        )
        assert approve.status_code == 200
        assert approve.json()["status"] == "approved_credited"
        assert approve.json()["idempotent_replay"] is False
        ref = approve.json()["ledger_ref"]

        replay = client.post(
            f"/api/telecom/interactions/{inter_id}/hitl",
            json={
                "approved": True,
                "reviewer": "qa_lead",
                "review_note": "Duplicate click",
                "idempotency_key": "tel-idem-001",
                "mode": "mock",
            },
        )
        assert replay.status_code == 200
        assert replay.json()["idempotent_replay"] is True
        assert replay.json()["ledger_ref"] == ref

        verify = client.get("/api/telecom/audit/verify")
        assert verify.status_code == 200
        assert verify.json()["valid"] is True
        assert verify.json()["checked_entries"] >= 3

        audit = client.get("/api/telecom/audit")
        assert audit.status_code == 200
        assert len(audit.json()["recent_traces"]) >= 1

        bench_run = client.post(
            "/api/telecom/benchmarks/run",
            json={
                "mode": "mock",
                "limit": 15,
                "include_rsi": True,
                "export_to_portfolio": False,
            },
        )
        assert bench_run.status_code == 200
        assert bench_run.json()["pack_id"] == "telecom"
        assert len(bench_run.json()["tracks"]) == 3

        latest = client.get("/api/telecom/benchmarks/latest")
        assert latest.status_code == 200
        assert latest.json()["pack_id"] == "telecom"
