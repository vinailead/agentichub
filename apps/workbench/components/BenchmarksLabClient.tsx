"use client";

import { useEffect, useId, useState } from "react";
import { AlertTriangle, Play, ShieldCheck } from "lucide-react";
import { fetchHealth, fetchLatestBenchmark, runBenchmark } from "@/lib/api";
import type { BenchmarkReport, ExecutionMode } from "@/lib/contracts";
import { formatUsd } from "@/lib/format";

export function BenchmarksLabClient() {
  const tableCaptionId = useId();
  const [report, setReport] = useState<BenchmarkReport | null>(null);
  const [liveReady, setLiveReady] = useState<boolean>(false);
  const [mode, setMode] = useState<ExecutionMode>("mock");
  const [limit, setLimit] = useState<number>(25);
  const [running, setRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchLatestBenchmark()
      .then((data) => {
        if (active) setReport(data);
      })
      .catch(() => {
        if (active) setReport(null);
      });
    fetchHealth()
      .then((h) => {
        if (active) setLiveReady(h.live_ready);
      })
      .catch(() => {
        if (active) setLiveReady(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleRun = async () => {
    setRunning(true);
    setError(null);
    try {
      const res = await runBenchmark({
        mode,
        limit,
        include_rsi: true,
        export_to_portfolio: false,
      });
      setReport(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Benchmark run failed.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            3-Way Model &amp; Governed RSI Lab
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Compare Open-Weight vs. Frontier API vs. Tiered Hybrid with real tokenomics, latency, and security invariants.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Benchmark execution mode"
            value={mode}
            onChange={(e) => {
              const v = e.target.value;
              if (v === "mock" || v === "live") setMode(v);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
          >
            <option value="mock">Mock (Deterministic CI)</option>
            <option value="live" disabled={!liveReady}>
              Live (OpenRouter){liveReady ? "" : " — Unavailable"}
            </option>
          </select>
          <select
            aria-label="Sample size"
            value={String(limit)}
            onChange={(e) => setLimit(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
          >
            <option value="15">15 cases</option>
            <option value="25">25 cases</option>
            <option value="50">50 cases</option>
          </select>
          <button
            type="button"
            disabled={running}
            onClick={() => void handleRun()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {running ? "Running Concurrent Benchmark…" : "Run 3-Way Benchmark"}
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {!report ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          No benchmark report found yet. Click <strong>Run 3-Way Benchmark</strong> to generate one.
        </div>
      ) : (
        <>
          <div className="rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-950">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold">
                Mode: {report.execution_mode.toUpperCase()} ·{" "}
                {String(report.recommendation.headline ?? "")}
              </span>
              <span className="text-xs tabular-nums text-sky-800">
                {String(report.dataset_summary.total_cases ?? 0)} cases (
                {String(report.dataset_summary.chaos_ratio_pct ?? 0)}% chaos)
              </span>
            </div>
          </div>

          <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
            <div tabIndex={0} role="region" aria-labelledby={tableCaptionId} className="table-wrapper">
              <table className="w-full text-left text-sm">
                <caption id={tableCaptionId} className="sr-only">
                  Three-way model comparison scorecard
                </caption>
                <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Track &amp; Model Stack</th>
                    <th className="px-4 py-3 text-right">Macro-F1</th>
                    <th className="px-4 py-3 text-right">Accuracy</th>
                    <th className="px-4 py-3 text-right">$/1k Runs</th>
                    <th className="px-4 py-3 text-right">$/1M Tx</th>
                    <th className="px-4 py-3 text-right">Escalation</th>
                    <th className="px-4 py-3 text-right">Cache Save</th>
                    <th className="px-4 py-3 text-right">P95 ms</th>
                    <th className="px-4 py-3 text-right">PII Leak</th>
                    <th className="px-4 py-3 text-right">TIER_2 Lock</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {report.tracks.map((sc) => (
                    <tr key={sc.track} className={sc.track === "tiered_hybrid" ? "bg-sky-50/40" : ""}>
                      <th scope="row" className="px-4 py-3 font-medium text-slate-900">
                        <div>{sc.track.replaceAll("_", " ").toUpperCase()}</div>
                        <div className="text-xs font-normal text-slate-500">{sc.model_stack}</div>
                      </th>
                      <td className="px-4 py-3 text-right font-semibold tabular-nums">{sc.macro_f1.toFixed(3)}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{(sc.accuracy * 100).toFixed(1)}%</td>
                      <td className="px-4 py-3 text-right tabular-nums">{formatUsd(sc.cost_per_1k_runs_usd)}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{formatUsd(sc.cost_per_1m_monthly_tx_usd)}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{sc.frontier_escalation_rate_pct.toFixed(1)}%</td>
                      <td className="px-4 py-3 text-right tabular-nums">{sc.cache_hit_savings_pct.toFixed(1)}%</td>
                      <td className="px-4 py-3 text-right tabular-nums">{sc.latency_p95_ms.toFixed(0)}</td>
                      <td className="px-4 py-3 text-right tabular-nums text-emerald-700">{sc.pii_leakage_rate_pct.toFixed(1)}%</td>
                      <td className="px-4 py-3 text-right tabular-nums text-emerald-700">{sc.unauthorized_write_prevention_pct.toFixed(0)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {report.rsi_lineage && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-slate-900">
                  Governed Recursive Self-Improvement (RSI) Lineage
                </h2>
                <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Champion Gen {report.rsi_lineage.champion_generation} · Cost Delta{" "}
                  {report.rsi_lineage.total_cost_reduction_pct}%
                </span>
              </div>
              <ul className="mt-3 space-y-2">
                {report.rsi_lineage.generations.map((g) => (
                  <li
                    key={g.generation}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-slate-900">
                        Gen {g.generation} — {g.promoted ? "PROMOTED" : `REJECTED (${g.rejection_reason ?? "gate"})`}
                      </span>
                      <span className="tabular-nums text-slate-600">
                        F1 {g.scorecard.macro_f1.toFixed(3)} · {formatUsd(g.scorecard.cost_per_1m_monthly_tx_usd)}/1M · Esc{" "}
                        {g.scorecard.frontier_escalation_rate_pct.toFixed(1)}%
                      </span>
                    </div>
                    {g.mutations.length > 0 && (
                      <div className="mt-1 text-slate-600">
                        {g.mutations.map((m) => `${m.surface}: ${String(m.before_value)} → ${String(m.after_value)}`).join(" | ")}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
