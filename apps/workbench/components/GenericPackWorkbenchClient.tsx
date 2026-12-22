"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Play, ShieldAlert, ShieldCheck } from "lucide-react";

interface DomainPackManifest {
  pack_id: string;
  pack_name: string;
  industry: string;
  wave: string;
  problem_statement: string;
  what_it_solves: string;
  policy_summary: string;
  ai_responsibilities: string[];
  deterministic_code_responsibilities: string[];
  hitl_triggers: string[];
  hitl_threshold_summary: string;
  estimated_cost_3way_100_usd: number;
}

interface SampleCase {
  case_id: string;
  source: string;
  expected_category: string;
  expected_risk_tier: string;
  input_payload: Record<string, unknown>;
}

interface AuditLogRow {
  id: number;
  case_id: string | null;
  action: string;
  risk_tier: string;
  entry_hash: string;
  created_at: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export function GenericPackWorkbenchClient({ packId }: { packId: string }) {
  const [manifest, setManifest] = useState<DomainPackManifest | null>(null);
  const [samples, setSamples] = useState<SampleCase[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogRow[]>([]);
  const [chainValid, setChainValid] = useState<{ valid: boolean; total_entries: number } | null>(null);
  const [tokenomics, setTokenomics] = useState<Record<string, unknown> | null>(null);
  const [runResult, setRunResult] = useState<Record<string, unknown> | null>(null);
  const [runningId, setRunningId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refreshAudit = useCallback(async () => {
    try {
      const [aRes, vRes, tRes] = await Promise.allSettled([
        fetch(`${API_BASE}/api/${packId}/audit`, { cache: "no-store" }),
        fetch(`${API_BASE}/api/${packId}/audit/verify`, { cache: "no-store" }),
        fetch(`${API_BASE}/api/${packId}/tokenomics`, { cache: "no-store" }),
      ]);
      if (aRes.status === "fulfilled" && aRes.value.ok) {
        const aData = (await aRes.value.json()) as { logs: AuditLogRow[] };
        setAuditLogs(aData.logs);
      }
      if (vRes.status === "fulfilled" && vRes.value.ok) {
        setChainValid((await vRes.value.json()) as { valid: boolean; total_entries: number });
      }
      if (tRes.status === "fulfilled" && tRes.value.ok) {
        setTokenomics((await tRes.value.json()) as Record<string, unknown>);
      }
    } catch {
      setError(`Unable to reach API at ${API_BASE} — ensure the FastAPI server (:8000) is running.`);
    }
  }, [packId]);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetch(`${API_BASE}/api/manifests/${packId}`, { cache: "no-store" }).then((r) => r.json() as Promise<{ manifest: DomainPackManifest }>),
      fetch(`${API_BASE}/api/${packId}/samples`, { cache: "no-store" }).then((r) => r.json() as Promise<{ samples: SampleCase[] }>),
    ])
      .then(([mData, sData]) => {
        if (!active) return;
        setManifest(mData.manifest);
        setSamples(sData.samples);
        void refreshAudit();
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load pack");
      });
    return () => {
      active = false;
    };
  }, [packId, refreshAudit]);

  const handleRunSample = async (sample: SampleCase) => {
    setRunningId(sample.case_id);
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        case_id: sample.case_id,
        ...sample.input_payload,
        track: "tiered_hybrid",
        mode: "mock",
      };
      const res = await fetch(`${API_BASE}/api/${packId}/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as Record<string, unknown>;
      setRunResult(data);
      await refreshAudit();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Execution failed");
    } finally {
      setRunningId(null);
    }
  };

  if (error && !manifest) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-8">
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      </main>
    );
  }

  if (!manifest) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-8 text-sm text-slate-500">
        Loading manifest-driven pack workbench…
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
                {manifest.industry} — {manifest.pack_name}
              </h1>
              <span className="rounded-full bg-sky-50 px-2.5 py-0.5 text-xs font-medium text-sky-800">
                {manifest.wave} · Manifest Workbench
              </span>
            </div>
            <p className="mt-2 text-xs text-slate-500">
              Policy: <strong className="text-slate-700">{manifest.policy_summary}</strong> · HITL:{" "}
              <strong className="text-slate-700">{manifest.hitl_threshold_summary}</strong>
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            {chainValid ? (
              <span
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 font-medium ${
                  chainValid.valid ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"
                }`}
              >
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                Audit Chain: {chainValid.valid ? `Valid (${chainValid.total_entries})` : "Broken"}
              </span>
            ) : null}
            <Link
              href="/architecture"
              className="rounded-md border border-slate-300 bg-white px-3 py-1 font-medium text-slate-700 hover:bg-slate-50"
            >
              View Matrix
            </Link>
          </div>
        </div>

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <div className="rounded-lg bg-slate-50 p-4">
            <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Problem Statement
            </h2>
            <p className="mt-1 text-sm text-slate-800">{manifest.problem_statement}</p>
          </div>
          <div className="rounded-lg bg-emerald-50/70 p-4">
            <h2 className="text-xs font-semibold uppercase tracking-wide text-emerald-800">
              What This Pack Solves
            </h2>
            <p className="mt-1 text-sm text-slate-800">{manifest.what_it_solves}</p>
          </div>
        </div>
      </div>

      {error ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
          {error}
        </div>
      ) : null}

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-semibold text-slate-900">
          Interactive Golden-Set Samples (<code>POST /api/{packId}/run</code>)
        </h2>
        <div className="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {samples.map((s) => (
            <div key={s.case_id} className="flex flex-col justify-between rounded-lg border border-slate-200 p-3">
              <div>
                <div className="flex items-center justify-between gap-2 text-xs">
                  <strong className="text-slate-900">{s.case_id}</strong>
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-medium text-slate-600">
                    {s.expected_risk_tier}
                  </span>
                </div>
                <p className="mt-1.5 line-clamp-3 text-xs text-slate-600">
                  {String(s.input_payload.narrative ?? s.input_payload.ad_copy ?? "")}
                </p>
              </div>
              <button
                type="button"
                disabled={runningId !== null}
                onClick={() => void handleRunSample(s)}
                className="mt-3 inline-flex items-center justify-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-700 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" aria-hidden="true" />
                {runningId === s.case_id ? "Running…" : "Run Pipeline"}
              </button>
            </div>
          ))}
        </div>
      </section>

      {runResult ? (
        <section className="rounded-xl border border-sky-200 bg-sky-50/40 p-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            {runResult.status === "interrupted_hitl" ? (
              <ShieldAlert className="h-4 w-4 text-amber-600" aria-hidden="true" />
            ) : (
              <CheckCircle2 className="h-4 w-4 text-emerald-600" aria-hidden="true" />
            )}
            Latest Run Result ({String(runResult.status)} · {String(runResult.effective_risk_tier)})
          </div>
          <pre className="mt-3 max-h-72 overflow-auto rounded-lg bg-slate-950 p-3 text-xs text-slate-200">
            {JSON.stringify(runResult, null, 2)}
          </pre>
        </section>
      ) : null}

      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">
            Live Tokenomics (<code>pack_id=&quot;{packId}&quot;</code>)
          </h2>
          <pre className="mt-3 overflow-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-800">
            {JSON.stringify(tokenomics ?? { note: "No runs recorded yet" }, null, 2)}
          </pre>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Recent Hash-Chained Audit Entries</h2>
          <div className="mt-3 overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-2 py-2">Case</th>
                  <th className="px-2 py-2">Tier</th>
                  <th className="px-2 py-2">Hash</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {auditLogs.slice(0, 6).map((row) => (
                  <tr key={row.id}>
                    <td className="px-2 py-1.5 font-medium text-slate-800">{row.case_id ?? "—"}</td>
                    <td className="px-2 py-1.5">{row.risk_tier}</td>
                    <td className="px-2 py-1.5 font-mono text-slate-500">
                      {row.entry_hash.slice(0, 14)}…
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </main>
  );
}
