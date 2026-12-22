"""Pluggable WorkflowRuntime port (Hexagonal Architecture) for progressive execution tiers."""

from __future__ import annotations

import os
from typing import Any, Literal, Protocol, runtime_checkable

from adlc_core.harness.checkpoints import CheckpointStore
from adlc_core.harness.graph import (
    EventCallback,
    EventSummarizer,
    NodeFn,
    StateGraphHarness,
)
from adlc_core.observability.tracer import TraceCollector

RuntimeKind = Literal["local", "dbos", "temporal"]


@runtime_checkable
class WorkflowRuntime(Protocol):
    """
    Execution-engine port decoupling Domain Pack steps from durability infrastructure.

    Adapters:
      - `local`: `StateGraphHarness` + SQLite checkpoint store ($0, zero extra infra).
      - `dbos`: Postgres-backed durable execution (planned optional adapter, $0 extra infra).
      - `temporal`: Event-sourced durable execution for multi-team/long-SLA workloads
        (planned optional adapter; OSS self-hosted or Temporal Cloud).
    """

    pack_id: str

    def run(
        self,
        thread_id: str,
        initial_state: dict[str, Any],
        tracer: TraceCollector,
        start_from_node: str | None = None,
        on_event: EventCallback | None = None,
    ) -> dict[str, Any]: ...

    def resume(
        self,
        thread_id: str,
        approved: bool,
        reviewer: str,
        tracer: TraceCollector,
        review_note: str = "",
        on_event: EventCallback | None = None,
    ) -> dict[str, Any]: ...


class DBOSWorkflowRuntime:
    """Postgres/checkpoint-backed durable WorkflowRuntime adapter (ADR-009).

    Uses idempotent checkpoint replay via the injected `CheckpointStore` (e.g.
    `DatabaseCheckpointStore` on Postgres/Supabase). If the optional `dbos` SDK is
    installed, callers can additionally wrap steps in DBOS transactions; without it,
    durable node-level checkpointing guarantees crash-safe resume from the last
    completed node without silent downgrade to in-memory state.
    """

    def __init__(
        self,
        *,
        pack_id: str,
        nodes: list[tuple[str, NodeFn]],
        checkpoint_store: CheckpointStore,
        event_summarizer: EventSummarizer | None = None,
    ) -> None:
        self.pack_id = pack_id
        self.backend = "dbos_durable_checkpoint"
        self._inner = StateGraphHarness(
            pack_id=pack_id,
            nodes=nodes,
            checkpoint_store=checkpoint_store,
            event_summarizer=event_summarizer,
        )

    def run(
        self,
        thread_id: str,
        initial_state: dict[str, Any],
        tracer: TraceCollector,
        start_from_node: str | None = None,
        on_event: EventCallback | None = None,
    ) -> dict[str, Any]:
        # Durable replay: if no explicit start_from_node is supplied and a failed
        # checkpoint exists for this thread, resume automatically from `current_node`.
        resume_node = start_from_node
        if resume_node is None:
            existing = self._inner.checkpoint_store.load_checkpoint(thread_id)
            if existing is not None and existing.get("status") == "failed":
                resume_node = str(existing["current_node"])
        return self._inner.run(
            thread_id=thread_id,
            initial_state={**initial_state, "_runtime": self.backend},
            tracer=tracer,
            start_from_node=resume_node,
            on_event=on_event,
        )

    def resume(
        self,
        thread_id: str,
        approved: bool,
        reviewer: str,
        tracer: TraceCollector,
        review_note: str = "",
        on_event: EventCallback | None = None,
    ) -> dict[str, Any]:
        return self._inner.resume(
            thread_id=thread_id,
            approved=approved,
            reviewer=reviewer,
            tracer=tracer,
            review_note=review_note,
            on_event=on_event,
        )


def build_workflow_runtime(
    *,
    pack_id: str,
    nodes: list[tuple[str, NodeFn]],
    checkpoint_store: CheckpointStore,
    event_summarizer: EventSummarizer | None = None,
    runtime: RuntimeKind | str | None = None,
) -> WorkflowRuntime:
    """
    Instantiate a WorkflowRuntime adapter selected explicitly or via `ADLC_RUNTIME`.

    Supports `local` (`StateGraphHarness`) and `dbos` (`DBOSWorkflowRuntime`).
    Raises `NotImplementedError` for `temporal` until its worker profile is enabled.
    """
    selected = (
        (runtime if runtime is not None else os.getenv("ADLC_RUNTIME", "local")).strip().lower()
    )

    if selected == "local":
        return StateGraphHarness(
            pack_id=pack_id,
            nodes=nodes,
            checkpoint_store=checkpoint_store,
            event_summarizer=event_summarizer,
        )

    if selected == "dbos":
        return DBOSWorkflowRuntime(
            pack_id=pack_id,
            nodes=nodes,
            checkpoint_store=checkpoint_store,
            event_summarizer=event_summarizer,
        )

    if selected == "temporal":
        raise NotImplementedError(
            "ADLC_RUNTIME='temporal' adapter is not yet implemented in this repo. "
            "Use ADLC_RUNTIME='local' or 'dbos', or add the Temporal worker adapter "
            "and optional Compose profile per ADR-009."
        )

    raise ValueError(
        f"Unsupported ADLC_RUNTIME '{selected}'. Expected one of: 'local', 'dbos', 'temporal'."
    )
