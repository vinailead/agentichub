"""OpenTelemetry-compatible span collector, token/cost/latency ledger, and OTLP/HTTP JSON exporter."""

from __future__ import annotations

import logging
import os
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

import httpx

from adlc_core.schemas import LLMResponse, ModelTrack, TraceRecord, TraceSpan

logger = logging.getLogger(__name__)


def _iso_to_unix_nano(iso_ts: str) -> str:
    dt = datetime.fromisoformat(iso_ts)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return str(int(dt.timestamp() * 1_000_000_000))


def _to_otlp_value(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    return {"stringValue": str(value)}


def trace_to_otlp_payload(
    trace: TraceRecord,
    service_name: str = "enterprise-adlc-lab",
) -> dict[str, Any]:
    """Convert an internal TraceRecord into an OTLP/HTTP JSON ExportTraceServiceRequest payload."""
    otlp_spans: list[dict[str, Any]] = []
    for sp in trace.spans:
        attrs = [
            {"key": k, "value": _to_otlp_value(v)}
            for k, v in sp.attributes.items()
            if v is not None
        ]
        attrs.append({"key": "adlc.pack", "value": {"stringValue": trace.pack}})
        attrs.append({"key": "adlc.track", "value": {"stringValue": trace.track.value}})
        attrs.append({"key": "adlc.thread_id", "value": {"stringValue": trace.thread_id}})

        status_code = 2 if sp.status == "ERROR" else 1
        span_obj: dict[str, Any] = {
            "traceId": sp.trace_id,
            "spanId": sp.span_id,
            "name": sp.name,
            "kind": 1,  # SPAN_KIND_INTERNAL
            "startTimeUnixNano": _iso_to_unix_nano(sp.start_time_iso),
            "endTimeUnixNano": _iso_to_unix_nano(sp.end_time_iso),
            "attributes": attrs,
            "status": {"code": status_code, "message": sp.status},
        }
        if sp.parent_span_id:
            span_obj["parentSpanId"] = sp.parent_span_id
        otlp_spans.append(span_obj)

    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": service_name}},
                        {"key": "adlc.pack", "value": {"stringValue": trace.pack}},
                        {
                            "key": "adlc.total_cost_usd",
                            "value": {"doubleValue": trace.total_cost_usd},
                        },
                        {
                            "key": "adlc.total_input_tokens",
                            "value": {"intValue": str(trace.total_input_tokens)},
                        },
                        {
                            "key": "adlc.total_output_tokens",
                            "value": {"intValue": str(trace.total_output_tokens)},
                        },
                    ]
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "adlc_core.observability", "version": "1.0.0"},
                        "spans": otlp_spans,
                    }
                ],
            }
        ]
    }


def export_trace_otlp(
    trace: TraceRecord,
    endpoint: str | None = None,
    timeout_s: float = 2.0,
) -> bool:
    """
    Export a TraceRecord to an OTLP/HTTP JSON collector (e.g., Jaeger on port 4318).

    Fails open with a warning so observability outages never interrupt dispute processing.
    Returns True if the collector accepted the batch (HTTP 2xx), False otherwise.
    """
    base_url = (
        endpoint if endpoint is not None else os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    ).strip()
    if not base_url:
        return False
    url = (
        base_url
        if base_url.rstrip("/").endswith("/v1/traces")
        else f"{base_url.rstrip('/')}/v1/traces"
    )
    service_name = os.getenv("OTEL_SERVICE_NAME", "enterprise-adlc-lab")
    payload = trace_to_otlp_payload(trace, service_name=service_name)
    try:
        resp = httpx.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=timeout_s,
        )
        if resp.is_success:
            return True
        logger.warning(
            "OTLP trace export returned HTTP %s for trace %s", resp.status_code, trace.trace_id
        )
        return False
    except httpx.HTTPError as exc:
        logger.warning("OTLP trace export failed for trace %s: %s", trace.trace_id, exc)
        return False


class TraceCollector:
    """Collects nested OTel-compatible spans, token counts, and USD cost per execution thread."""

    def __init__(self, pack_id: str, thread_id: str, track: ModelTrack) -> None:
        self.trace_id = uuid.uuid4().hex
        self.thread_id = thread_id
        self.pack_id = pack_id
        self.track = track
        self._spans: list[TraceSpan] = []
        self._stack: list[str] = []
        self._t0 = time.perf_counter()
        self.total_cost_usd = 0.0
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    @contextmanager
    def span(self, name: str, attributes: dict[str, Any] | None = None) -> Iterator[dict[str, Any]]:
        span_id = uuid.uuid4().hex[:16]
        parent_id = self._stack[-1] if self._stack else None
        self._stack.append(span_id)
        attrs: dict[str, Any] = dict(attributes or {})
        start_iso = datetime.now(UTC).isoformat()
        t0 = time.perf_counter()
        status = "OK"
        try:
            yield attrs
        except Exception as exc:
            status = "ERROR"
            attrs["error.type"] = type(exc).__name__
            attrs["error.message"] = str(exc)
            raise
        finally:
            self._stack.pop()
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            end_iso = datetime.now(UTC).isoformat()
            if "status" in attrs:
                status = str(attrs.pop("status"))
            self._spans.append(
                TraceSpan(
                    span_id=span_id,
                    trace_id=self.trace_id,
                    parent_span_id=parent_id,
                    name=name,
                    start_time_iso=start_iso,
                    end_time_iso=end_iso,
                    duration_ms=elapsed_ms,
                    status=status,
                    attributes=attrs,
                )
            )

    def record_llm_usage(self, resp: LLMResponse) -> None:
        self.total_cost_usd = round(self.total_cost_usd + resp.cost_usd, 8)
        self.total_input_tokens += resp.input_tokens
        self.total_output_tokens += resp.output_tokens

    def finalize(self, *, export_otlp: bool = True) -> TraceRecord:
        total_ms = round((time.perf_counter() - self._t0) * 1000.0, 2)
        record = TraceRecord(
            trace_id=self.trace_id,
            thread_id=self.thread_id,
            pack=self.pack_id,
            track=self.track,
            total_duration_ms=total_ms,
            total_cost_usd=self.total_cost_usd,
            total_input_tokens=self.total_input_tokens,
            total_output_tokens=self.total_output_tokens,
            spans=list(self._spans),
        )
        if export_otlp and os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip():
            export_trace_otlp(record)
        return record
