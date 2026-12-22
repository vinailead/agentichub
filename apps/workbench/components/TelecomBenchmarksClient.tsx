"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, FlaskConical, Play, UploadCloud } from "lucide-react";
import {
  fetchPackTokenomics,
  fetchTelecomLatestBenchmark,
  runTelecomBenchmark,
  type TokenomicsSummary,
} from "@/lib/telecom-api";
import type { BenchmarkReport, ExecutionMode } from "@/lib/contracts";
import { formatUsd } from "@/lib/format";

export function TelecomBenchmarksClient() {
  const [report, setReport] = useState<BenchmarkReport | null>(null);
  const [tokenomics, setTokenomics] = useState<TokenomicsSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [mode, setMode] = useState<ExecutionMode>("mock");
  const [limit, setLimit] = useState(30);
  const [includeRsi, setIncludeRsi] = useState(true);
  const [exportPortfolio, setExportPortfolio] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([fetchTelecomLatestBenchmark(), fetchPackTokenomics("telecom")])
      .then(([data, tok]) => {
        if (!active) return;
        setReport(data);
        setTokenomics(tok);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "No Telecom benchmark report yet.");
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleRun() {
    setRunning(true);
    setError(null);
    setNotice(null);
    try {
      const next = await runTelecomBenchmark({
        mode,
        limit,
        include_rsi: includeRsi,
        export_to_portfolio: exportPortfolio,
      });
      setReport(next);
      setNotice(
        exportPortfolio
          ? "Telecom benchmark complete and exported to vinoth-portfolio."
          : "Telecom benchmark complete (saved to outputs/benchmarks/telecom.json).",
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Telecom benchmark failed.");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Telecom Model &amp; RSI Lab
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Isolated 3-way evaluation (Open-Weight vs. Frontier vs. Tiered Hybrid) and Governed RSI lineage for Contact-Center Call QA &amp; Churn Intelligence.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select value={mode} onChange={(e) => setMode(e.target.value as ExecutionMode)} className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm">
            <option value="mock">Mock (Deterministic)</option>
            <option value="live">Live (OpenRouter)</option>
          </select>
          <select value={limit} onChange={(e) => setLimit(Number(e.target.value))} className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm">
            <option value={20}>20 cases</option>
            <option value={30}>30 cases</option>
            <option value={50}>50 cases</option>
            <option value={100}>100 cases</option>
          </select>
          <label className="inline-flex items-center gap-1.5 text-xs text-slate-700">
            <input type="checkbox" checked={includeRsi} onChange={(e) => setIncludeRsi(e.target.checked)} />
            RSI
          </label>
          <label className="inline-flex items-center gap-1.5 text-xs text-slate-700">
            <input type="checkbox" checked={exportPortfolio} onChange={(e) => setExportPortfolio(e.target.checked)} />
            <UploadCloud className="h-3.5 w-3.5" aria-hidden="true" />
            Export to portfolio
          </label>
          <button
            type="button"
            disabled={running}
            onClick={() => void handleRun()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {running ? "Running…" : "Run Telecom Benchmark"}
          </button>
        </div>
      </div>

      {notice && (
        <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-900">
          {notice}
        </div>
      )}
      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {tokenomics && (
        <section aria-label="Live Telecom Tokenomics" className="grid grid-cols-2 gap-3 lg:grid-cols-5">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Live Runs</div>
            <div className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">{tokenomics.total_runs}</div>
            <div className="text-xs text-slate-500">Avg {tokenomics.avg_latency_ms} ms</div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Tokens Consumed</div>
            <div className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">
              {(tokenomics.total_input_tokens + tokenomics.total_output_tokens).toLocaleString()}
            </div>
            <div className="text-xs text-slate-500">Cache hit {tokenomics.cache_hit_savings_pct}%</div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Total Spend</div>
            <div className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">${tokenomics.total_cost_usd.toFixed(4)}</div>
            <div className="text-xs text-slate-500">Proj ${tokenomics.projected_cost_per_1m_usd.toFixed(2)}/1M</div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Escalation Rate</div>
            <div className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">{tokenomics.frontier_escalation_rate_pct}%</div>
            <div className="text-xs text-slate-500">To frontier model</div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Daily Budget</div>
            <div className={`mt-1 text-2xl font-semibold tabular-nums ${tokenomics.budget_exceeded ? "text-rose-700" : "text-emerald-700"}`}>
              ${tokenomics.budget_remaining_usd.toFixed(2)}
            </div>
            <div className="text-xs text-slate-500">of ${tokenomics.daily_budget_usd.toFixed(2)} left</div>
          </div>
        </section>
      )}

      {loading && !report ? (
        <div className="py-10 text-center text-sm text-slate-500">Loading Telecom benchmark report…</div>
      ) : report ? (
        <>
          <section className="rounded-xl border border-sky-200 bg-sky-50/60 p-5">
            <div className="flex items-center gap-2 text-sm font-semibold text-sky-900">
              <FlaskConical className="h-4 w-4" aria-hidden="true" />
              Pack: {report.pack_id} · Mode: {report.execution_mode} · Generated: {new Date(report.generated_at).toLocaleString()}
            </div>
            <p className="mt-1 text-sm text-slate-800">
              {String(report.recommendation.headline ?? "")}
            </p>
          </section>

          <section className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                <tr>
                  <th className="px-4 py-3">Track</th>
                  <th className="px-4 py-3">Model Stack</th>
                  <th className="px-4 py-3 text-right">Accuracy</th>
                  <th className="px-4 py-3 text-right">Macro-F1</th>
                  <th className="px-4 py-3 text-right">$/1M Tx</th>
                  <th className="px-4 py-3 text-right">P95 ms</th>
                  <th className="px-4 py-3 text-right">PII Leak %</th>
                  <th className="px-4 py-3 text-right">Trace %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {report.tracks.map((t) => (
                  <tr key={t.track}>
                    <td className="whitespace-nowrap px-4 py-3 font-semibold text-slate-900">{t.track}</td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">{t.model_stack}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{t.accuracy.toFixed(3)}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{t.macro_f1.toFixed(3)}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{formatUsd(String(t.cost_per_1m_monthly_tx_usd))}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{t.latency_p95_ms.toFixed(1)}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{t.pii_leakage_rate_pct.toFixed(1)}%</td>
                    <td className="px-4 py-3 text-right tabular-nums">{t.otel_trace_completeness_pct.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {report.rsi_lineage && (
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
                  Telecom RSI Lineage
                </h2>
                <span className="text-xs text-slate-600">
                  Champion Gen: <strong>{report.rsi_lineage.champion_generation}</strong> · Invariants Verified:{" "}
                  <strong>{report.rsi_lineage.immutable_invariants_verified ? "Yes" : "No"}</strong>
                </span>
              </div>
              <div className="mt-3 space-y-2">
                {report.rsi_lineage.generations.map((g) => (
                  <div key={g.generation} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-slate-900">
                        Generation {g.generation} {g.promoted ? "(Promoted)" : "(Rejected)"}
                      </span>
                      <span className="tabular-nums text-slate-600">
                        F1 {g.scorecard.macro_f1.toFixed(3)} · ${g.scorecard.cost_per_1m_monthly_tx_usd.toFixed(2)}/1M Tx
                      </span>
                    </div>
                    {g.rejection_reason && (
                      <div className="mt-1 text-amber-800">{g.rejection_reason}</div>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      ) : null}
    </div>
  );
}
