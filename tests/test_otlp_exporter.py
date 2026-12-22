"""Tests for OTLP/HTTP JSON trace serialization and fail-open Jaeger export."""

from __future__ import annotations

from unittest.mock import patch

import httpx

from adlc_core.observability import TraceCollector, export_trace_otlp, trace_to_otlp_payload
from adlc_core.schemas import ModelTrack


def test_trace_to_otlp_payload_structure() -> None:
    collector = TraceCollector(
        pack_id="banking", thread_id="thr-otlp-1", track=ModelTrack.TIERED_HYBRID
    )
    with (
        collector.span("node.security_gateway", {"pii_count": 2, "blocked": False}),
        collector.span("gateway.redact", {"confidence": 0.99}),
    ):
        pass
    trace = collector.finalize(export_otlp=False)

    payload = trace_to_otlp_payload(trace, service_name="banking-test")
    resource_spans = payload["resourceSpans"]
    assert len(resource_spans) == 1
    spans = resource_spans[0]["scopeSpans"][0]["spans"]
    assert len(spans) == 2

    by_name = {s["name"]: s for s in spans}
    assert by_name["gateway.redact"]["parentSpanId"] == by_name["node.security_gateway"]["spanId"]
    assert by_name["node.security_gateway"]["traceId"] == trace.trace_id
    assert int(by_name["node.security_gateway"]["endTimeUnixNano"]) >= int(
        by_name["node.security_gateway"]["startTimeUnixNano"]
    )


def test_export_trace_otlp_noop_when_unconfigured(monkeypatch) -> None:
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    collector = TraceCollector(
        pack_id="banking", thread_id="thr-otlp-2", track=ModelTrack.OPEN_WEIGHT
    )
    trace = collector.finalize(export_otlp=False)
    assert export_trace_otlp(trace) is False


def test_export_trace_otlp_posts_and_fails_open() -> None:
    collector = TraceCollector(pack_id="banking", thread_id="thr-otlp-3", track=ModelTrack.FRONTIER)
    with collector.span("node.test"):
        pass
    trace = collector.finalize(export_otlp=False)

    mock_resp = httpx.Response(200, request=httpx.Request("POST", "http://jaeger:4318/v1/traces"))
    with patch("adlc_core.observability.tracer.httpx.post", return_value=mock_resp) as post_mock:
        assert export_trace_otlp(trace, endpoint="http://jaeger:4318") is True
        post_mock.assert_called_once()
        assert post_mock.call_args.args[0] == "http://jaeger:4318/v1/traces"

    with patch(
        "adlc_core.observability.tracer.httpx.post",
        side_effect=httpx.ConnectError("collector down"),
    ):
        assert export_trace_otlp(trace, endpoint="http://jaeger:4318") is False
