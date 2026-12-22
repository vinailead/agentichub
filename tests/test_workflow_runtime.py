"""Tests for the pluggable WorkflowRuntime port and factory (ADR-009)."""

from __future__ import annotations

import pytest

from adlc_core.harness import (
    HITLInterruptSignal,
    SQLiteCheckpointStore,
    StateGraphHarness,
    WorkflowRuntime,
    build_workflow_runtime,
)
from adlc_core.observability import TraceCollector
from adlc_core.schemas import ModelTrack, RiskTier


def _step_one(state: dict[str, object], _tracer: TraceCollector) -> dict[str, object]:
    return {**state, "step_one": True}


def _step_hitl(state: dict[str, object], _tracer: TraceCollector) -> dict[str, object]:
    if not state.get("hitl_approved"):
        raise HITLInterruptSignal(
            risk_tier=RiskTier.TIER_2,
            reason="Requires human approval",
            proposed_action={"action": "credit"},
        )
    return {**state, "executed": True}


def test_local_runtime_satisfies_protocol_and_handles_hitl() -> None:
    store = SQLiteCheckpointStore(":memory:")
    runtime = build_workflow_runtime(
        pack_id="test-pack",
        nodes=[("one", _step_one), ("hitl", _step_hitl)],
        checkpoint_store=store,
        runtime="local",
    )
    assert isinstance(runtime, WorkflowRuntime)
    assert isinstance(runtime, StateGraphHarness)

    tracer = TraceCollector(
        pack_id="test-pack", thread_id="thr-rt-1", track=ModelTrack.TIERED_HYBRID
    )
    paused = runtime.run(thread_id="thr-rt-1", initial_state={}, tracer=tracer)
    assert paused["status"] == "interrupted_hitl"

    resumed = runtime.resume(
        thread_id="thr-rt-1",
        approved=True,
        reviewer="analyst",
        tracer=tracer,
    )
    assert resumed["status"] == "completed"
    assert resumed["executed"] is True
    store.close()


@pytest.mark.parametrize("tier", ["temporal"])
def test_unimplemented_durable_tiers_fail_explicitly(tier: str) -> None:
    store = SQLiteCheckpointStore(":memory:")
    with pytest.raises(NotImplementedError, match=tier):
        build_workflow_runtime(
            pack_id="test-pack",
            nodes=[("one", _step_one)],
            checkpoint_store=store,
            runtime=tier,
        )
    store.close()


def test_dbos_runtime_satisfies_protocol_and_replays_failed_checkpoint() -> None:
    store = SQLiteCheckpointStore(":memory:")
    runtime = build_workflow_runtime(
        pack_id="test-pack",
        nodes=[("one", _step_one), ("hitl", _step_hitl)],
        checkpoint_store=store,
        runtime="dbos",
    )
    assert isinstance(runtime, WorkflowRuntime)
    tracer = TraceCollector(
        pack_id="test-pack", thread_id="thr-dbos-1", track=ModelTrack.TIERED_HYBRID
    )
    paused = runtime.run(thread_id="thr-dbos-1", initial_state={}, tracer=tracer)
    assert paused["status"] == "interrupted_hitl"
    assert paused["_runtime"] == "dbos_durable_checkpoint"
    store.close()


def test_invalid_runtime_raises_value_error() -> None:
    store = SQLiteCheckpointStore(":memory:")
    with pytest.raises(ValueError, match="Unsupported ADLC_RUNTIME"):
        build_workflow_runtime(
            pack_id="test-pack",
            nodes=[("one", _step_one)],
            checkpoint_store=store,
            runtime="unknown",
        )
    store.close()


def test_failed_node_persists_checkpoint_and_resumes() -> None:
    store = SQLiteCheckpointStore(":memory:")
    calls = {"one": 0, "flaky": 0}

    def step_one(state: dict[str, object], _tracer: TraceCollector) -> dict[str, object]:
        calls["one"] += 1
        return {**state, "step_one": True}

    def step_flaky(state: dict[str, object], _tracer: TraceCollector) -> dict[str, object]:
        calls["flaky"] += 1
        if calls["flaky"] == 1:
            raise RuntimeError("transient upstream 403")
        return {**state, "step_two": True}

    runtime = build_workflow_runtime(
        pack_id="test-pack",
        nodes=[("one", step_one), ("flaky", step_flaky)],
        checkpoint_store=store,
        runtime="local",
    )
    tracer = TraceCollector(
        pack_id="test-pack", thread_id="thr-fail-1", track=ModelTrack.TIERED_HYBRID
    )
    with pytest.raises(RuntimeError, match="transient upstream 403"):
        runtime.run(thread_id="thr-fail-1", initial_state={}, tracer=tracer)

    ckpt = store.load_checkpoint("thr-fail-1")
    assert ckpt is not None
    assert ckpt["status"] == "failed"
    assert ckpt["current_node"] == "flaky"
    assert ckpt["state"]["failed_node"] == "flaky"

    resumed = runtime.run(
        thread_id="thr-fail-1",
        initial_state=dict(ckpt["state"]),
        tracer=tracer,
        start_from_node=str(ckpt["current_node"]),
    )
    assert resumed["status"] == "completed"
    assert resumed["step_two"] is True
    assert calls["one"] == 1  # step_one was NOT re-run
    assert calls["flaky"] == 2
    store.close()
