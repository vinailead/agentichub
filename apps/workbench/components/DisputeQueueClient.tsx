"use client";

import Link from "next/link";
import { useCallback, useEffect, useId, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  Lock,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
} from "lucide-react";
import { fetchAccounts, fetchDisputes, fetchSummary } from "@/lib/api";
import type {
  AccountPickerItem,
  DisputeSummary,
  SummaryResponse,
} from "@/lib/contracts";
import {
  formatCategoryLabel,
  formatSlaCountdown,
  formatStatusLabel,
  formatUsd,
  riskTierBadgeClass,
  statusBadgeClass,
} from "@/lib/format";
import { NewDisputeDialog } from "@/components/NewDisputeDialog";

export function DisputeQueueClient() {
  const captionId = useId();
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [disputes, setDisputes] = useState<DisputeSummary[]>([]);
  const [accounts, setAccounts] = useState<AccountPickerItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [tierFilter, setTierFilter] = useState<string>("");
  const [search, setSearch] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState<boolean>(false);
  const [toast, setToast] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const filters: { status?: string; risk_tier?: string; search?: string } = {};
      if (statusFilter) filters.status = statusFilter;
      if (tierFilter) filters.risk_tier = tierFilter;
      if (search.trim()) filters.search = search.trim();

      const [sumRes, listRes, acctRes] = await Promise.all([
        fetchSummary(),
        fetchDisputes(filters),
        fetchAccounts(),
      ]);
      setSummary(sumRes);
      setDisputes(listRes.disputes);
      setAccounts(acctRes.accounts);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to reach Banking Dispute Handler API on port 8000.",
      );
    } finally {
      setLoading(false);
    }
  }, [statusFilter, tierFilter, search]);

  useEffect(() => {
    let active = true;
    const filters: { status?: string; risk_tier?: string; search?: string } = {};
    if (statusFilter) filters.status = statusFilter;
    if (tierFilter) filters.risk_tier = tierFilter;
    if (search.trim()) filters.search = search.trim();

    Promise.all([fetchSummary(), fetchDisputes(filters), fetchAccounts()])
      .then(([sumRes, listRes, acctRes]) => {
        if (!active) return;
        setSummary(sumRes);
        setDisputes(listRes.disputes);
        setAccounts(acctRes.accounts);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(
          err instanceof Error
            ? err.message
            : "Unable to reach Banking Dispute Handler API on port 8000.",
        );
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [statusFilter, tierFilter, search]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Dispute Operations Queue
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Real-time Regulation E (12 CFR Part 1005) intake, statutory SLA tracking, and TIER_2 HITL approvals.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-sky-600"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setDialogOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            New Dispute Intake
          </button>
        </div>
      </div>

      {toast && (
        <div
          role="status"
          aria-live="polite"
          className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-900"
        >
          <span>{toast}</span>
          <button
            type="button"
            onClick={() => setToast(null)}
            className="text-xs font-semibold underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <section aria-label="Operational KPIs" className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <KpiCard
          label="Open Disputes"
          value={summary ? String(summary.open_disputes) : "—"}
          sub={summary ? `${summary.total_disputes} total cases` : ""}
        />
        <KpiCard
          label="Pending TIER_2 HITL"
          value={summary ? String(summary.pending_hitl) : "—"}
          sub="Awaiting human approval"
          tone="amber"
          icon={<Lock className="h-4 w-4 text-amber-600" aria-hidden="true" />}
        />
        <KpiCard
          label="SLA At-Risk (<=5d)"
          value={summary ? String(summary.sla_at_risk) : "—"}
          sub="Reg-E 10d/20d clock"
          tone={summary && summary.sla_at_risk > 0 ? "rose" : "neutral"}
          icon={<Clock className="h-4 w-4 text-rose-600" aria-hidden="true" />}
        />
        <KpiCard
          label="Provisional Credits"
          value={summary ? formatUsd(summary.total_provisional_credits_usd) : "—"}
          sub="Posted atomically"
        />
        <KpiCard
          label="Audit & PII Security"
          value={
            summary
              ? summary.audit_chain_valid
                ? "Verified"
                : "TAMPERED"
              : "—"
          }
          sub={
            summary
              ? `${summary.audit_entry_count} chained · ${summary.pii_leakage_rate_pct.toFixed(1)}% leak`
              : ""
          }
          tone={summary?.audit_chain_valid ? "emerald" : "rose"}
          icon={<ShieldCheck className="h-4 w-4 text-emerald-600" aria-hidden="true" />}
        />
      </section>

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-200 px-4 py-3">
          <div className="relative min-w-[220px] flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              type="search"
              aria-label="Search disputes"
              placeholder="Search case number, customer, narrative…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-9 pr-3 text-sm text-slate-900 focus:border-sky-600 focus:outline-none focus:ring-2 focus:ring-sky-600/20"
            />
          </div>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-800 focus:border-sky-600 focus:outline-none focus:ring-2 focus:ring-sky-600/20"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="pending_hitl">Pending HITL</option>
            <option value="approved_credited">Credited</option>
            <option value="escalated_cfpb">CFPB Escalated</option>
            <option value="resolved">Resolved</option>
            <option value="blocked_security">Blocked (Security)</option>
            <option value="rejected">Rejected</option>
          </select>

          <select
            aria-label="Filter by risk tier"
            value={tierFilter}
            onChange={(e) => setTierFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-800 focus:border-sky-600 focus:outline-none focus:ring-2 focus:ring-sky-600/20"
          >
            <option value="">All Risk Tiers</option>
            <option value="TIER_2">TIER_2 (HITL Write)</option>
            <option value="TIER_1">TIER_1 (Draft)</option>
            <option value="TIER_0">TIER_0 (Read-Only)</option>
          </select>
        </div>

        <div
          tabIndex={0}
          role="region"
          aria-labelledby={captionId}
          className="table-wrapper responsive-stack max-h-[600px]"
        >
          <table className="w-full text-left text-sm">
            <caption id={captionId} className="sr-only">
              Active and resolved Regulation E dispute cases
            </caption>
            <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th scope="col" className="px-4 py-3">Case</th>
                <th scope="col" className="px-4 py-3">Customer / Account</th>
                <th scope="col" className="px-4 py-3">Category</th>
                <th scope="col" className="px-4 py-3 text-right">Amount</th>
                <th scope="col" className="px-4 py-3">Tier</th>
                <th scope="col" className="px-4 py-3">Status</th>
                <th scope="col" className="px-4 py-3">Reg-E SLA</th>
                <th scope="col" className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && disputes.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    Loading dispute queue…
                  </td>
                </tr>
              ) : disputes.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    No disputes match the current filters.
                  </td>
                </tr>
              ) : (
                disputes.map((d) => {
                  const sla = formatSlaCountdown(d.sla_days_remaining);
                  return (
                    <tr key={d.id} className="hover:bg-slate-50/80">
                      <th scope="row" className="whitespace-nowrap bg-white px-4 py-3 font-medium text-slate-900">
                        <Link
                          href={`/disputes/${d.id}`}
                          className="text-sky-700 hover:underline focus-visible:outline-2 focus-visible:outline-sky-600"
                        >
                          {d.case_number}
                        </Link>
                        <div className="text-[11px] font-normal text-slate-500">{d.channel}</div>
                      </th>
                      <td data-label="Customer" className="px-4 py-3">
                        <div className="font-medium text-slate-900">{d.customer_name}</div>
                        <div className="text-xs tabular-nums text-slate-500">
                          ••••{d.account_last4} · Bal {formatUsd(d.account_balance_usd)}
                        </div>
                      </td>
                      <td data-label="Category" className="px-4 py-3 text-slate-700">
                        {formatCategoryLabel(d.category)}
                      </td>
                      <td data-label="Amount" className="whitespace-nowrap px-4 py-3 text-right font-medium tabular-nums text-slate-900">
                        {formatUsd(d.disputed_amount_usd)}
                      </td>
                      <td data-label="Tier" className="whitespace-nowrap px-4 py-3">
                        <span
                          className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${riskTierBadgeClass(d.risk_tier)}`}
                        >
                          {d.risk_tier ?? "Unscored"}
                        </span>
                      </td>
                      <td data-label="Status" className="whitespace-nowrap px-4 py-3">
                        <span
                          className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${statusBadgeClass(d.status)}`}
                        >
                          {formatStatusLabel(d.status)}
                        </span>
                      </td>
                      <td data-label="Reg-E SLA" className="whitespace-nowrap px-4 py-3 text-xs tabular-nums">
                        <span className={sla.urgent ? "font-semibold text-rose-700" : "text-slate-600"}>
                          {sla.label}
                        </span>
                      </td>
                      <td data-label="Action" className="whitespace-nowrap px-4 py-3 text-right">
                        <Link
                          href={`/disputes/${d.id}`}
                          className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800 hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-sky-600"
                        >
                          Work Case
                          <ArrowRight className="h-3 w-3" aria-hidden="true" />
                        </Link>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>

      <NewDisputeDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        accounts={accounts}
        onCreated={(created, piiCount) => {
          setToast(
            `Created ${created.case_number} (${piiCount} PII token${piiCount === 1 ? "" : "s"} redacted before storage).`,
          );
          void loadData();
        }}
      />
    </div>
  );
}

function KpiCard({
  label,
  value,
  sub,
  tone = "neutral",
  icon,
}: {
  label: string;
  value: string;
  sub: string;
  tone?: "neutral" | "amber" | "rose" | "emerald";
  icon?: React.ReactNode;
}) {
  const valueClass =
    tone === "amber"
      ? "text-amber-700"
      : tone === "rose"
        ? "text-rose-700"
        : tone === "emerald"
          ? "text-emerald-700"
          : "text-slate-900";

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</span>
        {icon}
      </div>
      <div className={`mt-2 text-2xl font-semibold tabular-nums ${valueClass}`}>{value}</div>
      {sub && <div className="mt-1 text-xs text-slate-500">{sub}</div>}
    </div>
  );
}
