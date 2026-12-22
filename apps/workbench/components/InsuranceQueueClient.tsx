"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ShieldAlert } from "lucide-react";
import { fetchInsuranceClaims, type InsuranceClaim } from "@/lib/insurance-api";

export function InsuranceQueueClient() {
  const [claims, setClaims] = useState<InsuranceClaim[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchInsuranceClaims()
      .then((rows) => {
        setClaims(rows);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load claims");
      })
      .finally(() => setLoading(false));
  }, []);

  const hitlCount = claims.filter((c) => c.status === "interrupted_hitl").length;
  const highSiu = claims.filter((c) => (c.siu_fraud_score ?? 0) >= 0.65).length;

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            FNOL &amp; Claims Coverage Queue
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Isolated Insurance domain with ISO/CUAD clause RAG, deterministic deductible math, SIU fraud scoring, and hard TIER_2 payout locks.
          </p>
        </div>
        <div className="flex gap-3 text-sm">
          <div className="rounded-lg border border-slate-200 bg-white px-4 py-2">
            <span className="text-slate-500">Claims:</span>{" "}
            <strong className="text-slate-900">{claims.length}</strong>
          </div>
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2">
            <span className="text-amber-700">Awaiting HITL:</span>{" "}
            <strong className="text-amber-900">{hitlCount}</strong>
          </div>
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2">
            <span className="text-rose-700">SIU Alerts:</span>{" "}
            <strong className="text-rose-900">{highSiu}</strong>
          </div>
        </div>
      </div>

      {error ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      ) : loading ? (
        <div className="rounded-lg border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Loading FNOL claims…
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th className="px-4 py-3">Claim</th>
                <th className="px-4 py-3">Policyholder</th>
                <th className="px-4 py-3">LOB</th>
                <th className="px-4 py-3">Est. Loss</th>
                <th className="px-4 py-3">Net Payout</th>
                <th className="px-4 py-3">SIU Risk</th>
                <th className="px-4 py-3">Tier / Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {claims.map((claim) => (
                <tr key={claim.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-900">{claim.claim_number}</td>
                  <td className="px-4 py-3 text-slate-700">
                    <div>{claim.policyholder_name}</div>
                    <div className="text-xs text-slate-400">{claim.policy_number}</div>
                  </td>
                  <td className="px-4 py-3 capitalize text-slate-600">{claim.line_of_business}</td>
                  <td className="px-4 py-3 tabular-nums text-slate-700">
                    ${claim.estimated_loss_usd.toLocaleString()}
                  </td>
                  <td className="px-4 py-3 tabular-nums font-medium text-slate-900">
                    ${claim.recommended_payout_usd.toLocaleString()}
                  </td>
                  <td className="px-4 py-3">
                    {claim.siu_fraud_score !== null ? (
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${
                          claim.siu_fraud_score >= 0.65
                            ? "bg-rose-100 text-rose-800"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {claim.siu_fraud_score >= 0.65 ? (
                          <ShieldAlert className="h-3 w-3" aria-hidden="true" />
                        ) : null}
                        {claim.siu_fraud_score.toFixed(2)} ({claim.siu_fraud_band})
                      </span>
                    ) : (
                      <span className="text-xs text-slate-400">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span className="inline-flex rounded-full bg-sky-50 px-2 py-0.5 text-xs font-medium text-sky-800">
                      {claim.risk_tier ?? "OPEN"} · {claim.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      href={`/insurance/${claim.id}`}
                      className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-700"
                    >
                      Inspect
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
