"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, ShieldCheck } from "lucide-react";
import {
  fetchTelecomAuditLogs,
  verifyTelecomAuditChain,
  type TelecomAuditList,
} from "@/lib/telecom-api";

export function TelecomAuditClient() {
  const [data, setData] = useState<TelecomAuditList | null>(null);
  const [verifyMsg, setVerifyMsg] = useState<string | null>(null);
  const [verifyValid, setVerifyValid] = useState<boolean | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    fetchTelecomAuditLogs()
      .then((res) => {
        if (!active) return;
        setData(res);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load Telecom audit logs.");
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleVerify() {
    setError(null);
    try {
      const res = await verifyTelecomAuditChain();
      setVerifyValid(res.valid);
      setVerifyMsg(
        res.valid
          ? `Hash chain verified across ${res.checked_entries} Telecom audit entries.`
          : `TAMPER DETECTED: ${res.error ?? "hash mismatch"}`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Telecom Governance &amp; Audit Console
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Isolated SHA-256 hash-chained audit ledger and OpenTelemetry execution traces for the Telecom domain pack.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void handleVerify()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-slate-800"
        >
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          Verify Telecom Hash Chain
        </button>
      </div>

      {verifyMsg && (
        <div
          role="status"
          className={`flex items-center gap-2 rounded-lg border px-4 py-2.5 text-sm ${
            verifyValid
              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
              : "border-rose-200 bg-rose-50 text-rose-900"
          }`}
        >
          {verifyValid ? <CheckCircle2 className="h-4 w-4" /> : <AlertTriangle className="h-4 w-4" />}
          <span>{verifyMsg}</span>
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {loading && !data ? (
        <div className="py-10 text-center text-sm text-slate-500">Loading Telecom audit ledger…</div>
      ) : data ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <section className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-2">
            <div className="border-b border-slate-200 px-4 py-3 text-xs font-semibold uppercase tracking-wide text-slate-600">
              Hash-Chained Audit Ledger ({data.total} entries)
            </div>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-3 py-2">ID</th>
                  <th className="px-3 py-2">Action</th>
                  <th className="px-3 py-2">Actor</th>
                  <th className="px-3 py-2">Tier</th>
                  <th className="px-3 py-2">Hash</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.entries.map((entry) => (
                  <tr key={entry.id}>
                    <td className="px-3 py-2 tabular-nums text-slate-500">{entry.id}</td>
                    <td className="px-3 py-2 font-medium text-slate-900">
                      {entry.action}
                      {entry.interaction_id && (
                        <div className="text-[11px] font-normal">
                          <Link href={`/telecom/${entry.interaction_id}`} className="text-sky-700 hover:underline">
                            {entry.interaction_id}
                          </Link>
                        </div>
                      )}
                    </td>
                    <td className="px-3 py-2 text-slate-700">{entry.actor_id}</td>
                    <td className="px-3 py-2 text-slate-700">{entry.risk_tier}</td>
                    <td className="max-w-[160px] truncate px-3 py-2 font-mono text-[10px] text-slate-500">
                      {entry.entry_hash}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
              Recent Telecom Traces ({data.recent_traces.length})
            </h2>
            <div className="mt-3 space-y-2">
              {data.recent_traces.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Run a Telecom interaction to inspect OTel-compatible span trees here.
                </p>
              ) : (
                data.recent_traces.map((item) => (
                  <details key={item.interaction_id} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                    <summary className="cursor-pointer font-semibold text-slate-800">
                      {item.ticket_number} ({item.trace?.spans.length ?? 0} spans)
                    </summary>
                    {item.trace && (
                      <div className="mt-2 space-y-1">
                        {item.trace.spans.map((sp) => (
                          <div key={sp.span_id} className="rounded bg-white px-2 py-1 font-mono text-[10px] text-slate-700">
                            {sp.name} · {sp.duration_ms}ms · {sp.status}
                          </div>
                        ))}
                      </div>
                    )}
                  </details>
                ))
              )}
            </div>
          </section>
        </div>
      ) : null}
    </div>
  );
}
