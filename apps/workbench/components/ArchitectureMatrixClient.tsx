"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CheckCircle2, Layers, ShieldCheck } from "lucide-react";

interface DomainPackManifest {
  pack_id: string;
  pack_name: string;
  industry: string;
  wave: string;
  status: string;
  golden_set_count: number;
  data_provenance: string;
  primary_data_sources: string[];
  policy_source_refs: string[];
  root_cause_diagnosis: string;
  problem_statement: string;
  what_it_solves: string;
  policy_summary: string;
  ai_responsibilities: string[];
  deterministic_code_responsibilities: string[];
  hitl_triggers: string[];
  hitl_threshold_summary: string;
  output_schema_name: string;
  output_highlights: string[];
  mcp_scopes: string[];
  policy_prefix: string;
  estimated_cost_3way_100_usd: number;
  has_isolated_db_ledger: boolean;
  has_independent_checker: boolean;
  has_workbench_ui: boolean;
  ui_route: string | null;
}

interface PolicyCheckRow {
  check_name: string;
  verdict: "pass" | "warn" | "hold" | "block";
  clause_id: string;
  evidence: string;
}

interface DeterministicBaseline {
  pack_id: string;
  total_cases: number;
  llm_calls: number;
  cost_usd: number;
  elapsed_ms: number;
  injections_blocked: number;
  injections_total: number;
  hitl_floor_locked_cases: number;
  zero_llm_handled_pct: number;
  needs_ai_semantic_pct: number;
  sample_checks: PolicyCheckRow[];
}

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export function ArchitectureMatrixClient() {
  const [manifests, setManifests] = useState<DomainPackManifest[]>([]);
  const [baselines, setBaselines] = useState<Record<string, DeterministicBaseline>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/api/manifests`, { cache: "no-store" })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<{ manifests: DomainPackManifest[] }>;
      })
      .then((data) => {
        if (!active) return;
        setManifests(data.manifests);
        void Promise.all(
          data.manifests.map((m) =>
            fetch(`${API_BASE}/api/${m.pack_id}/deterministic-baseline`, { cache: "no-store" })
              .then((r) => (r.ok ? (r.json() as Promise<{ baseline: DeterministicBaseline }>) : null))
              .then((b) => (b ? ([m.pack_id, b.baseline] as const) : null)),
          ),
        ).then((pairs) => {
          if (!active) return;
          const next: Record<string, DeterministicBaseline> = {};
          for (const pair of pairs) {
            if (pair) next[pair[0]] = pair[1];
          }
          setBaselines(next);
        });
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load manifests");
      });
    return () => {
      active = false;
    };
  }, []);

  const totalCost = manifests.reduce((sum, m) => sum + m.estimated_cost_3way_100_usd, 0);

  return (
    <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-slate-900">
            <Layers className="h-6 w-6 text-sky-600" aria-hidden="true" />
            Domain Pack Architecture Breakdown
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Live control-plane matrix generated from <code>GET /api/manifests</code> — single source of truth for AI vs. deterministic code boundaries, HITL locks, governance parity, and benchmark cost.
          </p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm">
          <span className="text-slate-500">All-Pack 100-Case 3-Way Est.:</span>{" "}
          <strong className="text-slate-900">${totalCost.toFixed(2)}</strong>
        </div>
      </div>

      {error ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      ) : (
        <div className="space-y-4">
          {manifests.map((m) => (
            <section
              key={m.pack_id}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-semibold text-slate-900">
                      {m.industry} — {m.pack_name}
                    </h2>
                    <span className="rounded-full bg-sky-50 px-2.5 py-0.5 text-xs font-medium text-sky-800">
                      {m.wave}
                    </span>
                    <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
                      {m.golden_set_count} cases · {m.data_provenance}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Pack ID: <code>{m.pack_id}</code> · Policy: <code>{m.policy_prefix}</code> · Schema:{" "}
                    <code>{m.output_schema_name}</code> · HITL: {m.hitl_threshold_summary}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-1 font-medium text-slate-700">
                    <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" />
                    DB Ledger: {m.has_isolated_db_ledger ? "Yes" : "No"}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-1 font-medium text-slate-700">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" />
                    Checker: {m.has_independent_checker ? "Yes" : "No"}
                  </span>
                  <span className="rounded-md bg-slate-900 px-2.5 py-1 font-semibold text-white">
                    ~${m.estimated_cost_3way_100_usd.toFixed(2)} / 3-way
                  </span>
                  {m.has_workbench_ui && m.ui_route ? (
                    <Link
                      href={m.ui_route}
                      className="rounded-md border border-sky-300 bg-sky-50 px-2.5 py-1 font-medium text-sky-800 hover:bg-sky-100"
                    >
                      Open UI
                    </Link>
                  ) : null}
                </div>
              </div>

              {m.root_cause_diagnosis ? (
                <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-950">
                  <strong>What&apos;s Actually Broken First:</strong> {m.root_cause_diagnosis}
                </div>
              ) : null}

              <div className="mt-3 grid gap-3 md:grid-cols-3">
                <div className="rounded-lg border border-slate-100 bg-slate-50/80 p-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                    Problem Statement
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700">
                    {m.problem_statement}
                  </p>
                </div>
                <div className="rounded-lg border border-emerald-100 bg-emerald-50/50 p-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-emerald-800">
                    What It Solves
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700">
                    {m.what_it_solves}
                  </p>
                </div>
                <div className="rounded-lg border border-sky-100 bg-sky-50/50 p-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-sky-800">
                    Policy Followed
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700">
                    {m.policy_summary}
                  </p>
                </div>
              </div>

              <div className="mt-3 grid gap-4 md:grid-cols-4">
                <div className="rounded-lg bg-violet-50/60 p-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-violet-900">
                    What AI Does
                  </h3>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-700">
                    {m.ai_responsibilities.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg bg-slate-50 p-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-800">
                    What Code Does
                  </h3>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-700">
                    {m.deterministic_code_responsibilities.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg bg-amber-50/70 p-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-amber-900">
                    Where HITL Sits
                  </h3>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-700">
                    {m.hitl_triggers.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg bg-emerald-50/70 p-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-emerald-900">
                    Outputs &amp; Scopes
                  </h3>
                  <p className="mt-2 text-xs font-medium text-slate-800">
                    {m.output_highlights.join(" · ")}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {m.mcp_scopes.map((scope) => (
                      <code
                        key={scope}
                        className="rounded bg-white px-1.5 py-0.5 text-[10px] text-slate-600 ring-1 ring-slate-200"
                      >
                        {scope}
                      </code>
                    ))}
                  </div>
                </div>
              </div>

              {baselines[m.pack_id] ? (
                <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50/60 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-slate-900">
                      Track 0 · Zero-LLM Deterministic Baseline ($0.00 / {baselines[m.pack_id]?.elapsed_ms} ms)
                    </span>
                    <span className="text-slate-600">
                      Code handles <strong>{baselines[m.pack_id]?.zero_llm_handled_pct}%</strong> ·
                      Needs AI semantics: <strong>{baselines[m.pack_id]?.needs_ai_semantic_pct}%</strong> ·
                      Injections blocked: <strong>{baselines[m.pack_id]?.injections_blocked}/{baselines[m.pack_id]?.injections_total}</strong>
                    </span>
                  </div>
                  <div className="mt-2 overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-left text-[11px]">
                      <thead className="text-slate-500">
                        <tr>
                          <th className="py-1 pr-3">Policy Check</th>
                          <th className="py-1 pr-3">Verdict</th>
                          <th className="py-1 pr-3">Clause</th>
                          <th className="py-1">Evidence (Sample Row 1)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {(baselines[m.pack_id]?.sample_checks ?? []).map((row) => (
                          <tr key={row.check_name}>
                            <td className="py-1 pr-3 font-medium text-slate-800">{row.check_name}</td>
                            <td className="py-1 pr-3 uppercase font-semibold text-slate-700">{row.verdict}</td>
                            <td className="py-1 pr-3 font-mono text-slate-600">{row.clause_id}</td>
                            <td className="py-1 text-slate-600">{row.evidence}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : null}
            </section>
          ))}
        </div>
      )}
    </main>
  );
}
