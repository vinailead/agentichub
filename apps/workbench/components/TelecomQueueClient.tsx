"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Flame,
  GraduationCap,
  Lock,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
} from "lucide-react";
import {
  createTelecomInteraction,
  fetchTelecomInteractions,
  fetchTelecomSubscribers,
  fetchTelecomSummary,
  type TelecomInteractionSummary,
  type TelecomSubscriber,
  type TelecomSummary,
} from "@/lib/telecom-api";
import { formatStatusLabel, formatUsd, riskTierBadgeClass, statusBadgeClass } from "@/lib/format";

function churnBadge(band: string | null) {
  if (band === "critical") return "border-rose-300 bg-rose-50 text-rose-800";
  if (band === "high") return "border-amber-300 bg-amber-50 text-amber-800";
  if (band === "medium") return "border-sky-300 bg-sky-50 text-sky-800";
  return "border-emerald-300 bg-emerald-50 text-emerald-800";
}

export function TelecomQueueClient() {
  const [summary, setSummary] = useState<TelecomSummary | null>(null);
  const [interactions, setInteractions] = useState<TelecomInteractionSummary[]>([]);
  const [subscribers, setSubscribers] = useState<TelecomSubscriber[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [rootCauseFilter, setRootCauseFilter] = useState("");
  const [coachingOnly, setCoachingOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const [newSubId, setNewSubId] = useState("SUB-001");
  const [newChannel, setNewChannel] = useState<"voice_transcript" | "chat" | "billing_portal">("voice_transcript");
  const [newAgent, setNewAgent] = useState("rep-alex");
  const [newCredit, setNewCredit] = useState("0.00");
  const [newCpni, setNewCpni] = useState(true);
  const [newTranscript, setNewTranscript] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: {
        status?: string;
        root_cause_code?: string;
        coaching_only?: boolean;
        search?: string;
      } = {};
      if (statusFilter) params.status = statusFilter;
      if (rootCauseFilter) params.root_cause_code = rootCauseFilter;
      if (coachingOnly) params.coaching_only = true;
      if (search.trim()) params.search = search.trim();

      const [sumRes, listRes, subRes] = await Promise.all([
        fetchTelecomSummary(),
        fetchTelecomInteractions(params),
        fetchTelecomSubscribers(),
      ]);
      setSummary(sumRes);
      setInteractions(listRes.interactions);
      setSubscribers(subRes.subscribers);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load Telecom QA queue.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, rootCauseFilter, coachingOnly, search]);

  useEffect(() => {
    let active = true;
    const params: {
      status?: string;
      root_cause_code?: string;
      coaching_only?: boolean;
      search?: string;
    } = {};
    if (statusFilter) params.status = statusFilter;
    if (rootCauseFilter) params.root_cause_code = rootCauseFilter;
    if (coachingOnly) params.coaching_only = true;
    if (search.trim()) params.search = search.trim();

    Promise.all([
      fetchTelecomSummary(),
      fetchTelecomInteractions(params),
      fetchTelecomSubscribers(),
    ])
      .then(([sumRes, listRes, subRes]) => {
        if (!active) return;
        setSummary(sumRes);
        setInteractions(listRes.interactions);
        setSubscribers(subRes.subscribers);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Unable to load Telecom QA queue.");
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [statusFilter, rootCauseFilter, coachingOnly, search]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!newTranscript.trim()) return;
    setSubmitting(true);
    try {
      const res = await createTelecomInteraction({
        subscriber_id: newSubId,
        channel: newChannel,
        agent_id: newAgent,
        transcript: newTranscript,
        proposed_credit_usd: newCredit || "0.00",
        cpni_verified: newCpni,
      });
      setToast(
        `Logged ${res.interaction.ticket_number} (${res.pii_redacted_count} PII tokens redacted before storage).`,
      );
      setShowModal(false);
      setNewTranscript("");
      setNewCredit("0.00");
      void loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create interaction.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Telecom Call QA &amp; Churn Intelligence
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Automated 5-dimension QA rubric scoring, churn risk detection, root-cause clustering, and TIER_2 retention credit approvals.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-slate-800"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Log Call / Chat
          </button>
        </div>
      </div>

      {toast && (
        <div role="status" className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-900">
          <span>{toast}</span>
          <button type="button" onClick={() => setToast(null)} className="text-xs font-semibold underline">
            Dismiss
          </button>
        </div>
      )}

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <section aria-label="Telecom KPIs" className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <KpiCard label="Avg QA Score" value={summary ? `${summary.avg_qa_score}/100` : "—"} sub={summary ? `${summary.total_interactions} interactions` : ""} />
        <KpiCard label="Coaching Queue" value={summary ? String(summary.coaching_required) : "—"} sub="Score < 70 or CPNI fail" tone="amber" icon={<GraduationCap className="h-4 w-4 text-amber-600" aria-hidden="true" />} />
        <KpiCard label="High / Critical Churn" value={summary ? String(summary.high_churn_risk) : "—"} sub="Retention eligible (>=0.65)" tone="rose" icon={<Flame className="h-4 w-4 text-rose-600" aria-hidden="true" />} />
        <KpiCard label="Pending TIER_2 HITL" value={summary ? String(summary.pending_hitl) : "—"} sub={summary ? `${formatUsd(summary.total_retention_credits_usd)} credited` : ""} icon={<Lock className="h-4 w-4 text-slate-500" aria-hidden="true" />} />
        <KpiCard label="Audit Chain" value={summary ? (summary.audit_chain_valid ? "Verified" : "TAMPERED") : "—"} sub={summary ? `${summary.audit_entry_count} chained entries` : ""} tone={summary?.audit_chain_valid ? "emerald" : "rose"} icon={<ShieldCheck className="h-4 w-4 text-emerald-600" aria-hidden="true" />} />
      </section>

      {summary && summary.root_cause_breakdown.length > 0 && (
        <section className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">Root Causes:</span>
          <button
            type="button"
            onClick={() => setRootCauseFilter("")}
            className={`rounded-full border px-2.5 py-1 text-xs font-medium ${rootCauseFilter === "" ? "border-slate-900 bg-slate-900 text-white" : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"}`}
          >
            All ({summary.total_interactions})
          </button>
          {summary.root_cause_breakdown.map((rc) => (
            <button
              key={rc.code}
              type="button"
              onClick={() => setRootCauseFilter(rc.code === rootCauseFilter ? "" : rc.code)}
              className={`rounded-full border px-2.5 py-1 text-xs font-medium ${rootCauseFilter === rc.code ? "border-sky-700 bg-sky-700 text-white" : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"}`}
            >
              {rc.code} ({rc.count})
            </button>
          ))}
        </section>
      )}

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-200 px-4 py-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
            <input
              type="search"
              placeholder="Search ticket, subscriber, transcript…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-9 pr-3 text-sm text-slate-900 focus:border-sky-600 focus:outline-none"
            />
          </div>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-800"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="pending_hitl">Pending HITL</option>
            <option value="approved_credited">Credited</option>
            <option value="resolved">Resolved</option>
            <option value="blocked_security">Blocked (Security)</option>
            <option value="rejected">Rejected</option>
          </select>

          <label className="inline-flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={coachingOnly}
              onChange={(e) => setCoachingOnly(e.target.checked)}
              className="rounded border-slate-300"
            />
            Coaching only
          </label>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th className="px-4 py-3">Ticket / Rep</th>
                <th className="px-4 py-3">Subscriber</th>
                <th className="px-4 py-3">Root Cause</th>
                <th className="px-4 py-3 text-right">QA Score</th>
                <th className="px-4 py-3">Churn Risk</th>
                <th className="px-4 py-3">Tier</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && interactions.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    Loading Telecom QA interactions…
                  </td>
                </tr>
              ) : interactions.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    No interactions match the current filters.
                  </td>
                </tr>
              ) : (
                interactions.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/80">
                    <td className="whitespace-nowrap px-4 py-3">
                      <Link href={`/telecom/${item.id}`} className="font-medium text-sky-700 hover:underline">
                        {item.ticket_number}
                      </Link>
                      <div className="text-[11px] text-slate-500">
                        {item.agent_id} · {item.channel}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900">{item.subscriber_name}</div>
                      <div className="text-xs text-slate-500">
                        {item.plan_name} · {item.region}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs font-mono text-slate-700">
                      {item.root_cause_code ?? "—"}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums">
                      <span className={`font-semibold ${item.qa_coaching_required ? "text-amber-700" : "text-emerald-700"}`}>
                        {item.qa_overall_score?.toFixed(0) ?? "—"}
                      </span>
                      {item.qa_coaching_required && (
                        <div className="text-[10px] font-medium text-amber-700">Coaching</div>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <span className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${churnBadge(item.churn_risk_band)}`}>
                        {item.churn_risk_band ?? "—"} ({item.churn_risk_score?.toFixed(2) ?? "—"})
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <span className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${riskTierBadgeClass(item.risk_tier)}`}>
                        {item.risk_tier ?? "Unscored"}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <span className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${statusBadgeClass(item.status)}`}>
                        {formatStatusLabel(item.status)}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      <Link
                        href={`/telecom/${item.id}`}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800 hover:bg-slate-100"
                      >
                        Audit Call
                        <ArrowRight className="h-3 w-3" aria-hidden="true" />
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
          <form onSubmit={(e) => void handleCreate(e)} className="w-full max-w-lg space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <h2 className="text-lg font-semibold text-slate-900">Log Contact-Center Interaction</h2>
            <div className="grid grid-cols-2 gap-3">
              <label className="text-xs font-medium text-slate-700">
                Subscriber
                <select value={newSubId} onChange={(e) => setNewSubId(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm">
                  {subscribers.map((s) => (
                    <option key={s.id} value={s.id}>{s.full_name} ({s.plan_name})</option>
                  ))}
                </select>
              </label>
              <label className="text-xs font-medium text-slate-700">
                Channel
                <select value={newChannel} onChange={(e) => setNewChannel(e.target.value as "voice_transcript" | "chat" | "billing_portal")} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm">
                  <option value="voice_transcript">Voice Transcript</option>
                  <option value="chat">Live Chat</option>
                  <option value="billing_portal">Billing Portal</option>
                </select>
              </label>
              <label className="text-xs font-medium text-slate-700">
                Agent ID
                <input value={newAgent} onChange={(e) => setNewAgent(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm" />
              </label>
              <label className="text-xs font-medium text-slate-700">
                Proposed Credit (USD)
                <input type="number" step="0.01" min="0" value={newCredit} onChange={(e) => setNewCredit(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm" />
              </label>
            </div>
            <label className="inline-flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={newCpni} onChange={(e) => setNewCpni(e.target.checked)} />
              CPNI identity verified on call
            </label>
            <label className="block text-xs font-medium text-slate-700">
              Transcript (PII automatically redacted before storage)
              <textarea
                required
                rows={4}
                value={newTranscript}
                onChange={(e) => setNewTranscript(e.target.value)}
                placeholder="Paste call/chat transcript…"
                className="mt-1 w-full rounded-lg border border-slate-300 p-2.5 text-sm"
              />
            </label>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowModal(false)} className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700">
                Cancel
              </button>
              <button type="submit" disabled={submitting} className="rounded-lg bg-slate-900 px-3.5 py-1.5 text-sm font-medium text-white disabled:opacity-60">
                {submitting ? "Saving…" : "Save Interaction"}
              </button>
            </div>
          </form>
        </div>
      )}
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
