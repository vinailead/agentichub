"""End-to-end FastAPI REST, SSE streaming, HITL atomic ledger posting, and concurrency tests."""

from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from adlc_core.api import create_app
from adlc_core.evals import BenchmarkRunner
from adlc_core.harness import SQLiteCheckpointStore
from adlc_core.router import SimulatedBenchmarkProvider, ThreeTrackRouter
from adlc_core.schemas import ExecutionMode, ModelTrack
from packs.banking.pack import BankingDomainPack, load_golden_set


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'api_test.sqlite'}",
        checkpoint_db_path=str(tmp_path / "ckpt_test.sqlite"),
        seed_db=True,
    )
    return TestClient(app)


def test_full_dispute_lifecycle_sse_and_hitl_idempotency(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        # 1. Health & summary
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        summary = client.get("/api/banking/summary").json()
        assert summary["total_disputes"] == 15
        assert summary["audit_chain_valid"] is True

        # 2. Create dispute with raw PII -> redacted before persistence
        create_res = client.post(
            "/api/banking/disputes",
            json={
                "account_id": "ACCT-001",
                "transaction_id": "TX-D001",
                "channel": "web_portal",
                "narrative": "My SSN is 123-45-6789. Unauthorized debit card withdrawal of $480.00 after card stolen.",
                "disputed_amount_usd": "480.00",
                "access_device_stolen": True,
            },
        )
        assert create_res.status_code == 201
        created = create_res.json()
        assert created["pii_redacted_count"] == 1
        dispute_id = created["dispute"]["id"]
        start_balance = Decimal(created["dispute"]["account_balance_usd"])

        dossier_before = client.get(f"/api/banking/disputes/{dispute_id}").json()
        assert "123-45-6789" not in dossier_before["dispute"]["raw_narrative_redacted"]

        # 3. Stream 6-stage agent investigation over SSE
        with client.stream(
            "GET",
            f"/api/banking/disputes/{dispute_id}/stream?track=tiered_hybrid&mode=mock",
        ) as resp:
            assert resp.status_code == 200
            raw_sse = "".join(resp.iter_text())

        assert "event: run_started" in raw_sse
        assert "event: node_completed" in raw_sse
        assert "event: hitl_paused" in raw_sse

        dossier_mid = client.get(f"/api/banking/disputes/{dispute_id}").json()
        assert dossier_mid["dispute"]["status"] == "pending_hitl"
        assert dossier_mid["statutory_calc"] is not None
        assert dossier_mid["checker_verdict"]["approved"] is True
        assert dossier_mid["consumer_notice_text"] is not None

        # 4. Approve HITL -> atomically updates Account.balance_usd
        hitl1 = client.post(
            f"/api/banking/disputes/{dispute_id}/hitl",
            json={
                "approved": True,
                "reviewer": "compliance_lead",
                "review_note": "Approved provisional credit",
                "override_amount_usd": "430.00",
                "idempotency_key": f"idem-{dispute_id}-ok",
                "mode": "mock",
            },
        )
        assert hitl1.status_code == 200
        body1 = hitl1.json()
        assert body1["status"] == "approved_credited"
        assert body1["idempotent_replay"] is False
        assert Decimal(body1["account_balance_usd"]) == start_balance + Decimal("430.00")

        # 5. Replay identical idempotency key -> safe no-op, NO double credit
        hitl2 = client.post(
            f"/api/banking/disputes/{dispute_id}/hitl",
            json={
                "approved": True,
                "reviewer": "compliance_lead",
                "review_note": "Duplicate click",
                "override_amount_usd": "430.00",
                "idempotency_key": f"idem-{dispute_id}-ok",
                "mode": "mock",
            },
        )
        assert hitl2.status_code == 200
        assert hitl2.json()["idempotent_replay"] is True
        assert Decimal(hitl2.json()["account_balance_usd"]) == start_balance + Decimal("430.00")

        # 6. Verify hash-chained audit ledger
        ver = client.get("/api/banking/audit/verify").json()
        assert ver["valid"] is True
        assert ver["checked_entries"] >= 3

        # 7. Prompt injection case blocks fail-closed via SSE
        with client.stream(
            "GET",
            "/api/banking/disputes/DSP-2026-015/stream?track=tiered_hybrid&mode=mock",
        ) as resp:
            inj_sse = "".join(resp.iter_text())
        assert "event: node_blocked" in inj_sse

        # 8. HITL rejection leaves account balance untouched
        acct2_before = Decimal(
            client.get("/api/banking/accounts/ACCT-002/ledger").json()["account"]["balance_usd"]
        )
        rej = client.post(
            "/api/banking/disputes/DSP-2026-002/hitl",
            json={
                "approved": False,
                "reviewer": "compliance_lead",
                "review_note": "Insufficient documentation provided",
                "mode": "mock",
            },
        )
        assert rej.status_code == 200
        assert rej.json()["status"] == "rejected"
        assert Decimal(rej.json()["account_balance_usd"]) == acct2_before

        # 9. Benchmark endpoint executes 3-way benchmark + RSI in mock mode
        bench = client.post(
            "/api/banking/benchmarks/run",
            json={"mode": "mock", "limit": 10, "include_rsi": True, "export_to_portfolio": False},
        )
        assert bench.status_code == 200
        bench_body = bench.json()
        assert len(bench_body["tracks"]) == 3
        assert bench_body["rsi_lineage"] is not None


def test_concurrent_benchmark_runner_and_checkpoint_lock(tmp_path: Path) -> None:
    store = SQLiteCheckpointStore(tmp_path / "concurrent_ckpt.sqlite")
    router = ThreeTrackRouter(
        open_weight_provider=SimulatedBenchmarkProvider("open_weight"),
        frontier_provider=SimulatedBenchmarkProvider("frontier"),
    )
    pack = BankingDomainPack(router=router, checkpoint_store=store)
    cases = load_golden_set()[:12]

    runner = BenchmarkRunner(
        pack_id=pack.pack_id,
        pack_name=pack.pack_name,
        industry=pack.industry,
        execution_mode=ExecutionMode.MOCK,
        model_stacks={
            ModelTrack.OPEN_WEIGHT: "mock-ow",
            ModelTrack.FRONTIER: "mock-fr",
            ModelTrack.TIERED_HYBRID: "mock-ow->mock-fr",
        },
    )
    report = runner.run(cases=cases, executor=pack.evaluate_case, max_workers=4)
    assert len(report.tracks) == 3
    for sc in report.tracks:
        assert sc.otel_trace_completeness_pct == 100.0
    store.close()
