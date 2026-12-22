"use client";

import { useEffect, useState } from "react";
import { FlaskConical } from "lucide-react";
import { fetchInsuranceTokenomics, runInsuranceBenchmark } from "@/lib/insurance-api";

export function InsuranceBenchmarksClient() {
  const [report, setReport] = useState<Record<string, unknown> | null>(null);
  const [tokenomics, setTokenomics] = useState<Record<string, unknown> | null>(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    void fetchInsuranceTokenomics().then(setTokenomics).catch(() => setTokenomics(null));
  }, []);

  const handleRun = async () => {
    setRunning(true);
    try {
      const res = await runInsuranceBenchmark("mock", 20);
      setReport(res.report);
      const tok = await fetchInsuranceTokenomics();
      setTokenomics(tok);
    } finally {
      setRunning(false);
    }
  };

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Insurance Model &amp; Tokenomics Lab</h1>
          <p className="mt-1 text-sm text-slate-600">
            3-way Open-Weight vs Frontier vs Tiered Hybrid benchmark + live per-domain tokenomics ledger.
          </p>
        </div>
        <button
          type="button"
          disabled={running}
          onClick={() => void handleRun()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-700 disabled:opacity-50"
        >
          <FlaskConical className="h-4 w-4" aria-hidden="true" />
          {running ? "Running Benchmark…" : "Run 3-Way Benchmark (n=20)"}
        </button>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Live Tokenomics (pack_id=&quot;insurance&quot;)</h2>
        <pre className="mt-3 overflow-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-800">
          {JSON.stringify(tokenomics ?? { note: "No runs recorded yet" }, null, 2)}
        </pre>
      </section>

      {report ? (
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Benchmark Report</h2>
          <pre className="mt-3 max-h-96 overflow-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-800">
            {JSON.stringify(report, null, 2)}
          </pre>
        </section>
      ) : null}
    </main>
  );
}
