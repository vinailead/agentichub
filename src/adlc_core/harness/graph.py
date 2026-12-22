"""Durable StateGraph execution harness with HITL interrupt(), OTel spans, and live event hooks."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from adlc_core.harness.checkpoints import CheckpointStore
from adlc_core.observability.tracer import TraceCollector
from adlc_core.schemas import GraphEvent, HITLInterrupt, RiskTier

logger = logging.getLogger(__name__)


class HITLInterruptSignal(Exception):
    """Raised by a node to pause graph execution and persist a HITL approval gate."""

    def __init__(self, risk_tier: RiskTier, reason: str, proposed_action: dict[str, Any]) -> None:
        super().__init__(reason)
        self.risk_tier = risk_tier
        self.reason = reason
        self.proposed_action = proposed_action


NodeFn = Callable[[dict[str, Any], TraceCollector], dict[str, Any]]
EventCallback = Callable[[GraphEvent], None]
EventSummarizer = Callable[[str, dict[str, Any]], dict[str, Any]]


def _emit(callback: EventCallback | None, event: GraphEvent) -> None:
    if callback is None:
        return
    try:
        callback(event)
    except (RuntimeError, ValueError, TypeError) as exc:
        logger.warning("Graph event callback failed for %s: %s", event.event_type, exc)


class StateGraphHarness:
    """Lightweight durable StateGraph runner with checkpoint/interrupt/resume and SSE event emission."""

    def __init__(
        self,
        pack_id: str,
        nodes: list[tuple[str, NodeFn]],
        checkpoint_store: CheckpointStore,
        event_summarizer: EventSummarizer | None = None,
    ) -> None:
        self.pack_id = pack_id
        self.nodes = nodes
        self.checkpoint_store = checkpoint_store
        self.event_summarizer = event_summarizer
        self._cancel_lock = threading.RLock()
        self._cancelled_threads: set[str] = set()

    def request_cancel(self, thread_id: str) -> None:
        """Signals cooperative cancellation for an in-flight thread (checked between nodes)."""
        with self._cancel_lock:
            self._cancelled_threads.add(thread_id)
        existing = self.checkpoint_store.load_checkpoint(thread_id)
        if existing is not None:
            self.checkpoint_store.save_checkpoint(
                thread_id=thread_id,
                pack_id=self.pack_id,
                current_node=str(existing["current_node"]),
                status="cancelled",
                state={**dict(existing["state"]), "status": "cancelled"},
            )

    def is_cancelled(self, thread_id: str) -> bool:
        with self._cancel_lock:
            if thread_id in self._cancelled_threads:
                return True
        existing = self.checkpoint_store.load_checkpoint(thread_id)
        return bool(existing is not None and existing.get("status") == "cancelled")

    def clear_cancel(self, thread_id: str) -> None:
        with self._cancel_lock:
            self._cancelled_threads.discard(thread_id)

    def run_parallel_branches(
        self,
        *,
        branches: list[tuple[str, NodeFn]],
        state: dict[str, Any],
        tracer: TraceCollector,
        max_workers: int | None = None,
    ) -> dict[str, Any]:
        """Executes independent read-only stage branches concurrently and merges new/changed keys."""
        if not branches:
            return state
        baseline = dict(state)
        merged = dict(state)
        workers = min(max_workers or len(branches), len(branches))

        def _exec(branch: tuple[str, NodeFn]) -> tuple[str, dict[str, Any]]:
            name, fn = branch
            snapshot = dict(baseline)
            with tracer.span(f"parallel.{name}"):
                result = fn(snapshot, tracer)
            return name, result

        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(_exec, branch) for branch in branches]
            for fut in futures:
                _branch_name, result = fut.result()
                for key, value in result.items():
                    if key not in baseline or baseline[key] != value:
                        merged[key] = value
        return merged

    def _summarize(self, node_name: str, state: dict[str, Any]) -> dict[str, Any]:
        if self.event_summarizer is None:
            return {}
        return self.event_summarizer(node_name, state)

    def run(
        self,
        thread_id: str,
        initial_state: dict[str, Any],
        tracer: TraceCollector,
        start_from_node: str | None = None,
        on_event: EventCallback | None = None,
    ) -> dict[str, Any]:
        state = dict(initial_state)
        state["thread_id"] = thread_id

        _emit(
            on_event,
            GraphEvent(
                event_type="run_started",
                thread_id=thread_id,
                payload={
                    "pack_id": self.pack_id,
                    "start_from_node": start_from_node,
                    "node_names": [name for name, _ in self.nodes],
                },
            ),
        )

        started = start_from_node is None
        for node_name, node_fn in self.nodes:
            if not started:
                if node_name == start_from_node:
                    started = True
                else:
                    continue

            if self.is_cancelled(thread_id):
                state["status"] = "cancelled"
                state["cancelled_before_node"] = node_name
                self.checkpoint_store.save_checkpoint(
                    thread_id=thread_id,
                    pack_id=self.pack_id,
                    current_node=node_name,
                    status="cancelled",
                    state=state,
                )
                _emit(
                    on_event,
                    GraphEvent(
                        event_type="run_completed",
                        thread_id=thread_id,
                        node_name=node_name,
                        payload={"status": "cancelled", "cancelled_before_node": node_name},
                    ),
                )
                return state

            t0 = time.perf_counter()
            _emit(
                on_event,
                GraphEvent(
                    event_type="node_started",
                    thread_id=thread_id,
                    node_name=node_name,
                ),
            )
            with tracer.span(
                f"node.{node_name}", attributes={"thread_id": thread_id}
            ) as span_attrs:
                try:
                    state = node_fn(state, tracer)
                    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    if state.get("blocked"):
                        span_attrs["status"] = "BLOCKED"
                        self.checkpoint_store.save_checkpoint(
                            thread_id=thread_id,
                            pack_id=self.pack_id,
                            current_node=node_name,
                            status="blocked",
                            state=state,
                        )
                        _emit(
                            on_event,
                            GraphEvent(
                                event_type="node_blocked",
                                thread_id=thread_id,
                                node_name=node_name,
                                duration_ms=elapsed_ms,
                                payload={
                                    "reason": state.get(
                                        "block_reason", "Blocked by security gateway"
                                    ),
                                    **self._summarize(node_name, state),
                                },
                            ),
                        )
                        return state

                    self.checkpoint_store.save_checkpoint(
                        thread_id=thread_id,
                        pack_id=self.pack_id,
                        current_node=node_name,
                        status="running",
                        state=state,
                    )
                    _emit(
                        on_event,
                        GraphEvent(
                            event_type="node_completed",
                            thread_id=thread_id,
                            node_name=node_name,
                            duration_ms=elapsed_ms,
                            payload=self._summarize(node_name, state),
                        ),
                    )
                except HITLInterruptSignal as sig:
                    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    span_attrs["hitl_interrupted"] = True
                    span_attrs["risk_tier"] = sig.risk_tier.value
                    state["status"] = "interrupted_hitl"
                    state["hitl_reason"] = sig.reason
                    state["proposed_action"] = sig.proposed_action
                    self.checkpoint_store.save_checkpoint(
                        thread_id=thread_id,
                        pack_id=self.pack_id,
                        current_node=node_name,
                        status="interrupted",
                        state=state,
                    )
                    self.checkpoint_store.save_interrupt(
                        HITLInterrupt(
                            thread_id=thread_id,
                            node_name=node_name,
                            risk_tier=sig.risk_tier,
                            reason=sig.reason,
                            proposed_action=sig.proposed_action,
                        )
                    )
                    _emit(
                        on_event,
                        GraphEvent(
                            event_type="hitl_paused",
                            thread_id=thread_id,
                            node_name=node_name,
                            duration_ms=elapsed_ms,
                            payload={
                                "risk_tier": sig.risk_tier.value,
                                "reason": sig.reason,
                                "proposed_action": sig.proposed_action,
                            },
                        ),
                    )
                    return state
                except Exception as exc:
                    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    failed_state = {
                        **state,
                        "status": "failed",
                        "failed_node": node_name,
                        "error_type": type(exc).__name__,
                        "error_message": str(exc),
                    }
                    self.checkpoint_store.save_checkpoint(
                        thread_id=thread_id,
                        pack_id=self.pack_id,
                        current_node=node_name,
                        status="failed",
                        state=failed_state,
                    )
                    _emit(
                        on_event,
                        GraphEvent(
                            event_type="run_error",
                            thread_id=thread_id,
                            node_name=node_name,
                            duration_ms=elapsed_ms,
                            payload={
                                "error_type": type(exc).__name__,
                                "message": str(exc),
                                "failed_node": node_name,
                            },
                        ),
                    )
                    raise

        state["status"] = "completed"
        self.checkpoint_store.save_checkpoint(
            thread_id=thread_id,
            pack_id=self.pack_id,
            current_node=self.nodes[-1][0],
            status="completed",
            state=state,
        )
        _emit(
            on_event,
            GraphEvent(
                event_type="run_completed",
                thread_id=thread_id,
                node_name=self.nodes[-1][0],
                payload={"status": "completed"},
            ),
        )
        return state

    def resume(
        self,
        thread_id: str,
        approved: bool,
        reviewer: str,
        tracer: TraceCollector,
        review_note: str = "",
        on_event: EventCallback | None = None,
    ) -> dict[str, Any]:
        ckpt = self.checkpoint_store.load_checkpoint(thread_id)
        if not ckpt:
            raise KeyError(f"No checkpoint found for thread_id '{thread_id}'")

        self.checkpoint_store.resolve_interrupt(
            thread_id=thread_id,
            approved=approved,
            reviewer=reviewer,
            review_note=review_note,
        )

        state: dict[str, Any] = dict(ckpt["state"])
        state["hitl_approved"] = approved
        state["hitl_reviewer"] = reviewer
        state["hitl_review_note"] = review_note

        if not approved:
            state["status"] = "rejected_by_hitl"
            self.checkpoint_store.save_checkpoint(
                thread_id=thread_id,
                pack_id=self.pack_id,
                current_node=ckpt["current_node"],
                status="rejected",
                state=state,
            )
            _emit(
                on_event,
                GraphEvent(
                    event_type="run_completed",
                    thread_id=thread_id,
                    node_name=ckpt["current_node"],
                    payload={"status": "rejected_by_hitl"},
                ),
            )
            return state

        return self.run(
            thread_id=thread_id,
            initial_state=state,
            tracer=tracer,
            start_from_node=ckpt["current_node"],
            on_event=on_event,
        )
