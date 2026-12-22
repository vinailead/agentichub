"use client";

import { useEffect, useId, useState } from "react";
import { AlertTriangle, ChevronDown, ChevronRight, RefreshCw, ShieldCheck } from "lucide-react";
import { fetchAuditLogs, verifyAuditChain } from "@/lib/api";
import type { AuditListResponse, AuditVerifyResponse } from "@/lib/contracts";

export function AuditConsoleClient() {
  const captionId = useId();
  const [audit, setAudit] = useState<AuditListResponse | null>(null);
  const [verification, setVerification] = useState<AuditVerifyResponse | null>(null);
  const [expandedTrace, setExpandedTrace] = useState<string | null>(null);
  const [expandedSpan, setExpandedSpan] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [verifying, setVerifying] = useState<boolean>(false);

  useEffect(() => {
    let active = true;
    Promise.all([fetchAuditLogs(), verifyAuditChain()])
      .then(([logsRes, verRes]) => {
        if (!active) return;
        setAudit(logsRes);
        setVerification(verRes);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load audit console.");
      });
    return () => {
      active = false;
    };
  }, []);

  const handleVerify = async () => {
    setVerifying(true);
    try {
      const ver = await verifyAuditChain();
      setVerification(ver);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Integrity verification failed.");
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Governance &amp; OTel Audit Console
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Tamper-evident SHA-256 hash-chained audit ledger and OpenTelemetry execution span waterfall.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void handleVerify()}
          disabled={verifying}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${verifying ? "animate-spin" : ""}`} aria-hidden="true" />
          Verify Hash Chain
        </button>
      </div>

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {verification && (
        <div
          className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border px-4 py-3 text-sm ${
            verification.valid
              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
              : "border-rose-300 bg-rose-50 text-rose-900"
          }`}
        >
          <div className="flex items-center gap-2 font-medium">
            <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            <span>
              {verification.valid
                ? `Audit Ledger Verified — ${verification.checked_entries} immutable hash-chained entries intact`
                : `INTEGRITY FAILURE — ${verification.error ?? "Hash chain mismatch detected"}`}
            </span>
          </div>
          <span className="text-xs tabular-nums opacity-80">
            Checked {new Date(verification.verified_at).toLocaleTimeString()}
          </span>
        </div>
      )}

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div tabIndex={0} role="region" aria-labelledby={captionId} className="table-wrapper max-h-[420px]">
          <table className="w-full text-left text-xs">
            <caption id={captionId} className="sr-only">
              Immutable hash-chained compliance audit log
            </caption>
            <thead className="border-b border-slate-200 bg-slate-50 font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th className="px-4 py-2.5">ID</th>
                <th className="px-4 py-2.5">Action</th>
                <th className="px-4 py-2.5">Actor</th>
                <th className="px-4 py-2.5">Dispute</th>
                <th className="px-4 py-2.5">Tier</th>
                <th className="px-4 py-2.5">Entry Hash (SHA-256)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(audit?.entries ?? []).map((entry) => (
                <tr key={entry.id} className="hover:bg-slate-50">
                  <th scope="row" className="px-4 py-2 font-mono text-slate-600">#{entry.id}</th>
                  <td className="px-4 py-2 font-medium text-slate-900">{entry.action}</td>
                  <td className="px-4 py-2 text-slate-600">
                    {entry.actor_type}:{entry.actor_id}
                  </td>
                  <td className="px-4 py-2 font-mono text-slate-600">{entry.dispute_id ?? "—"}</td>
                  <td className="px-4 py-2">{entry.risk_tier}</td>
                  <td className="px-4 py-2 font-mono text-[11px] text-slate-500">
                    {entry.entry_hash.slice(0, 18)}…
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {audit && audit.recent_traces.length > 0 && (
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">Recent OTel Execution Traces</h2>
          <div className="mt-3 space-y-2">
            {audit.recent_traces.map((item) => {
              const trace = item.trace;
              if (!trace) return null;
              const isOpen = expandedTrace === trace.trace_id;
              const totalMs = Math.max(1, trace.total_duration_ms);
              return (
                <div key={trace.trace_id} className="rounded-lg border border-slate-200">
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => setExpandedTrace(isOpen ? null : trace.trace_id)}
                    className="flex w-full items-center justify-between px-3 py-2 text-left text-xs hover:bg-slate-50"
                  >
                    <span className="flex items-center gap-1.5 font-medium text-slate-900">
                      {isOpen ? (
                        <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                      ) : (
                        <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                      )}
                      {item.case_number} · {trace.track}
                    </span>
                    <span className="tabular-nums text-slate-500">
                      {trace.spans.length} spans · {trace.total_duration_ms.toFixed(0)} ms · $
                      {trace.total_cost_usd.toFixed(5)}
                    </span>
                  </button>
                  {isOpen && (
                    <div className="space-y-1.5 border-t border-slate-200 bg-slate-50 px-3 py-2">
                      {trace.spans.map((span) => {
                        const widthPct = Math.max(4, Math.min(100, (span.duration_ms / totalMs) * 100));
                        const spanOpen = expandedSpan === span.span_id;
                        return (
                          <div key={span.span_id} className="rounded border border-transparent hover:border-slate-200">
                            <button
                              type="button"
                              aria-expanded={spanOpen}
                              onClick={() => setExpandedSpan(spanOpen ? null : span.span_id)}
                              className="grid w-full grid-cols-12 items-center gap-2 rounded px-1.5 py-1 text-left text-[11px] hover:bg-white"
                            >
                              <span className="col-span-4 flex items-center gap-1 truncate font-mono text-slate-700">
                                {spanOpen ? (
                                  <ChevronDown className="h-3 w-3 shrink-0" aria-hidden="true" />
                                ) : (
                                  <ChevronRight className="h-3 w-3 shrink-0" aria-hidden="true" />
                                )}
                                <span className="truncate">{span.name}</span>
                              </span>
                              <div className="col-span-6 h-2 rounded-full bg-slate-200">
                                <div
                                  className={`h-2 rounded-full ${
                                    span.status === "BLOCKED" || span.status === "ERROR"
                                      ? "bg-rose-500"
                                      : "bg-sky-600"
                                  }`}
                                  style={{ width: `${widthPct}%` }}
                                />
                              </div>
                              <span className="col-span-2 text-right tabular-nums text-slate-600">
                                {span.duration_ms.toFixed(1)} ms
                              </span>
                            </button>
                            {spanOpen && (
                              <div className="mx-1.5 mb-1.5 rounded border border-slate-200 bg-white p-2 text-[11px] text-slate-700">
                                <div className="mb-1 flex flex-wrap gap-3 text-[10px] font-medium uppercase tracking-wide text-slate-500">
                                  <span>Status: {span.status}</span>
                                  <span>Span ID: {span.span_id}</span>
                                  {span.parent_span_id && <span>Parent: {span.parent_span_id}</span>}
                                </div>
                                <pre className="overflow-x-auto whitespace-pre-wrap break-words font-mono text-[10px] text-slate-800">
                                  {JSON.stringify(span.attributes, null, 2)}
                                </pre>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
