"use client";

import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import {
  fetchInsuranceAudit,
  verifyInsuranceAuditChain,
  type InsuranceAuditResponse,
} from "@/lib/insurance-api";

export function InsuranceAuditClient() {
  const [audit, setAudit] = useState<InsuranceAuditResponse | null>(null);
  const [verify, setVerify] = useState<{ valid: boolean; total_entries: number; head_hash?: string } | null>(null);

  useEffect(() => {
    void fetchInsuranceAudit().then(setAudit);
    void verifyInsuranceAuditChain().then(setVerify);
  }, []);

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Insurance Governance &amp; Audit</h1>
          <p className="mt-1 text-sm text-slate-600">
            Immutable SHA-256 hash-chained audit trail and idempotent claim payout ledger.
          </p>
        </div>
        {verify ? (
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${
              verify.valid ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"
            }`}
          >
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            {verify.valid
              ? `Chain Valid · ${verify.total_entries} entries`
              : `Chain Broken`}
          </span>
        ) : null}
      </div>

      <section className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
          <thead className="bg-slate-50 font-semibold uppercase text-slate-600">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">Claim</th>
              <th className="px-4 py-3">Action</th>
              <th className="px-4 py-3">Actor</th>
              <th className="px-4 py-3">Tier</th>
              <th className="px-4 py-3">Entry Hash</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(audit?.logs ?? []).map((row) => (
              <tr key={row.id}>
                <td className="px-4 py-2 font-mono">{row.id}</td>
                <td className="px-4 py-2">{row.claim_id ?? "—"}</td>
                <td className="px-4 py-2 font-medium text-slate-900">{row.action}</td>
                <td className="px-4 py-2 text-slate-600">
                  {row.actor_type}:{row.actor_id}
                </td>
                <td className="px-4 py-2">{row.risk_tier}</td>
                <td className="px-4 py-2 font-mono text-slate-500">
                  {row.entry_hash.slice(0, 16)}…
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}
