"""Tests for ADLC Harness v2: parallel branches, cooperative stop/cancel, memory isolation, and live tokenomics."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from adlc_core.api import create_app
from adlc_core.harness import DatabaseMemoryStore, SQLiteCheckpointStore, StateGraphHarness
from adlc_core.observability import TokenomicsLedger, TraceCollector
from adlc_core.schemas import ModelTrack


def test_parallel_branches_merge_state() -> None:
    store = SQLiteCheckpointStore(":memory:")
    tracer = TraceCollector(pack_id="test", thread_id="t-par", track=ModelTrack.TIERED_HYBRID)

    def _branch_a(state: dict[str, Any], _t: TraceCollector) -> dict[str, Any]:
        return {**state, "from_a": 123}

    def _branch_b(state: dict[str, Any], _t: TraceCollector) -> dict[str, Any]:
        return {**state, "from_b": "ok"}

    harness = StateGraphHarness(pack_id="test", nodes=[], checkpoint_store=store)
    merged = harness.run_parallel_branches(
        branches=[("a", _branch_a), ("b", _branch_b)],
        state={"seed": True},
        tracer=tracer,
    )
    assert merged["seed"] is True
    assert merged["from_a"] == 123
    assert merged["from_b"] == "ok"
    rec = tracer.finalize(export_otlp=False)
    assert {s.name for s in rec.spans} == {"parallel.a", "parallel.b"}


def test_cooperative_cancel_stops_before_next_node() -> None:
    store = SQLiteCheckpointStore(":memory:")
    tracer = TraceCollector(pack_id="test", thread_id="t-stop", track=ModelTrack.TIERED_HYBRID)
    visited: list[str] = []

    def _node_1(state: dict[str, Any], _t: TraceCollector) -> dict[str, Any]:
        visited.append("n1")
        harness.request_cancel("t-stop")
        return state

    def _node_2(state: dict[str, Any], _t: TraceCollector) -> dict[str, Any]:
        visited.append("n2")
        return state

    harness = StateGraphHarness(
        pack_id="test",
        nodes=[("n1", _node_1), ("n2", _node_2)],
        checkpoint_store=store,
    )
    result = harness.run(thread_id="t-stop", initial_state={}, tracer=tracer)
    assert result["status"] == "cancelled"
    assert visited == ["n1"]
    ckpt = store.load_checkpoint("t-stop")
    assert ckpt is not None and ckpt["status"] == "cancelled"


def test_memory_store_strict_domain_isolation(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'mem.sqlite'}")
    mem = DatabaseMemoryStore(engine)
    mem.record_episode(
        pack_id="banking",
        entity_id="E-1",
        thread_id="tb-1",
        summary="Banking dispute resolved",
        outcome="resolved",
    )
    mem.record_episode(
        pack_id="telecom",
        entity_id="E-1",
        thread_id="tt-1",
        summary="Telecom retention credit",
        outcome="approved_credited",
    )
    b = mem.recall_entity(pack_id="banking", entity_id="E-1")
    t = mem.recall_entity(pack_id="telecom", entity_id="E-1")
    assert len(b) == 1 and b[0]["summary"] == "Banking dispute resolved"
    assert len(t) == 1 and t[0]["summary"] == "Telecom retention credit"
    engine.dispose()


def test_tokenomics_ledger_per_pack_and_budget(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'tok.sqlite'}")
    ledger = TokenomicsLedger(engine)
    ledger.record_run(
        pack_id="telecom",
        thread_id="tt-1",
        track="tiered_hybrid",
        model="meta-llama/llama-3.3-70b-instruct",
        input_tokens=1000,
        output_tokens=200,
        cached_input_tokens=250,
        cost_usd=0.002,
        latency_ms=300.0,
        escalated=True,
    )
    ledger.record_run(
        pack_id="banking",
        thread_id="tb-1",
        track="open_weight",
        model="meta-llama/llama-3.3-70b-instruct",
        input_tokens=500,
        output_tokens=100,
        cost_usd=0.0005,
        latency_ms=200.0,
        escalated=False,
    )
    tsum = ledger.get_summary(pack_id="telecom", daily_budget_usd=0.001)
    assert tsum["total_runs"] == 1
    assert tsum["cache_hit_savings_pct"] == 25.0
    assert tsum["frontier_escalation_rate_pct"] == 100.0
    assert tsum["budget_exceeded"] is True

    ok, spent = ledger.check_budget(pack_id="banking", max_daily_usd=1.0)
    assert ok is True and spent == 0.0005
    engine.dispose()


def test_generic_harness_api_endpoints(tmp_path: Path) -> None:
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'api_v2.sqlite'}",
        checkpoint_db_path=str(tmp_path / "ckpt.sqlite"),
        seed_db=True,
    )
    with TestClient(app) as client:
        stream = client.get(
            "/api/telecom/interactions/INT-2026-001/stream?track=tiered_hybrid&mode=mock"
        )
        assert stream.status_code == 200

        tok = client.get("/api/telecom/tokenomics")
        assert tok.status_code == 200
        assert tok.json()["total_runs"] == 1
        assert tok.json()["pack_id"] == "telecom"

        bank_tok = client.get("/api/banking/tokenomics")
        assert bank_tok.status_code == 200
        assert bank_tok.json()["total_runs"] == 0

        mem = client.get("/api/telecom/memory/SUB-001")
        assert mem.status_code == 200
        assert len(mem.json()["episodes"]) == 1

        dossier = client.get("/api/telecom/interactions/INT-2026-001")
        tid = dossier.json()["interaction"]["thread_id"]
        stopped = client.post(f"/api/telecom/threads/{tid}/stop")
        assert stopped.status_code == 200
        assert stopped.json()["status"] == "cancelled"
