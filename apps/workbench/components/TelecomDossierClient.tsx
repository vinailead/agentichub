"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Lock,
  Play,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import {
  fetchTelecomDossier,
  stopPackThread,
  streamTelecomRun,
  submitTelecomHitl,
  type TelecomDossier,
} from "@/lib/telecom-api";
import type { ExecutionMode, GraphStreamEvent, ModelTrack } from "@/lib/contracts";
import { formatStatusLabel, formatUsd, riskTierBadgeClass, statusBadgeClass } from "@/lib/format";

const STAGES = [
  "security_gateway",
  "parallel_context_enrichment",
  "producer_triage",
  "independent_checker",
  "action_dispatch",
] as const;

export function TelecomDossierClient({ interactionId }: { interactionId: string }) {
  const [dossier, setDossier] = useState<TelecomDossier | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [events, setEvents] = useState<GraphStreamEvent[]>([]);
  const [running, setRunning] = useState(false);
  const [track, setTrack] = useState<ModelTrack>("tiered_hybrid");
  const [mode, setMode] = useState<ExecutionMode>("mock");
  const [reviewer, setReviewer] = useState("telecom_supervisor");
  const [reviewNote, setReviewNote] = useState("");
  const [hitlBusy, setHitlBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchTelecomDossier(interactionId);
      setDossier(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load interaction dossier.");
    } finally {
      setLoading(false);
    }
  }, [interactionId]);

  useEffect(() => {
    let active = true;
    fetchTelecomDossier(interactionId)
      .then((data) => {
        if (!active) return;
        setDossier(data);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load interaction dossier.");
        setLoading(false);
      });
    return () => {
      active = false;
      abortRef.current?.abort();
    };
  }, [interactionId]);

  async function handleRun() {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setEvents([]);
    setRunning(true);
    setError(null);
    setNotice(null);
    try {
      await streamTelecomRun(
        interactionId,
        { track, mode },
        (ev) => setEvents((prev) => [...prev, ev]),
        controller.signal,
      );
      await load();
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setError(err instanceof Error ? err.message : "SSE run failed.");
      }
    } finally {
      setRunning(false);
    }
  }

  async function handleStop() {
    abortRef.current?.abort();
    setRunning(false);
    const tid = events.at(-1)?.thread_id ?? dossier?.interaction.thread_id;
    if (!tid) return;
    try {
      await stopPackThread("telecom", tid);
      setNotice(`Stop requested for thread ${tid}.`);
      await load();
    } catch {
      // client-side abort already stopped the stream
    }
  }

  async function handleHitl(approved: boolean) {
    if (!dossier) return;
    setHitlBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await submitTelecomHitl(interactionId, {
        approved,
        reviewer: reviewer.trim() || "telecom_supervisor",
        review_note: reviewNote.trim(),
        idempotency_key: `ui-tel-${interactionId}-${approved ? "approve" : "reject"}-${Date.now()}`,
        mode,
      });
      setNotice(
        approved
          ? `Approved & posted retention credit ${formatUsd(res.credited_amount_usd ?? "0.00")} (ref: ${res.ledger_ref ?? "—"}).`
          : "Rejected retention credit / cancellation request.",
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "HITL action failed.");
    } finally {
      setHitlBusy(false);
    }
  }

  if (loading && !dossier) {
    return <div className="py-12 text-center text-sm text-slate-500">Loading Telecom Call QA dossier…</div>;
  }

  if (!dossier) {
    return (
      <div className="space-y-4 py-8">
        <Link href="/telecom" className="inline-flex items-center gap-1 text-sm text-sky-700 hover:underline">
          <ArrowLeft className="h-4 w-4" /> Back to Telecom Queue
        </Link>
        <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error ?? "Interaction not found."}
        </div>
      </div>
    );
  }

  const inter = dossier.interaction;
  const sub = dossier.subscriber;
  const canHitl = ["pending_hitl", "interrupted_hitl", "open"].includes(inter.status);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <Link href="/telecom" className="inline-flex items-center gap-1 text-xs font-medium text-sky-700 hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Telecom Call QA Queue
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-semibold text-slate-900">{inter.ticket_number}</h1>
            <span className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium ${riskTierBadgeClass(inter.risk_tier)}`}>
              {inter.risk_tier ?? "Unscored"}
            </span>
            <span className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusBadgeClass(inter.status)}`}>
              {formatStatusLabel(inter.status)}
            </span>
            <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-700">
              {inter.root_cause_code ?? "UNCLASSIFIED"}
            </span>
          </div>
          <p className="text-sm text-slate-600">
            {sub.full_name} ({sub.account_masked}) · {sub.plan_name} · {sub.contract_type} · {sub.tenure_months}m tenure · {sub.region}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select value={track} onChange={(e) => setTrack(e.target.value as ModelTrack)} className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm">
            <option value="tiered_hybrid">Tiered Hybrid</option>
            <option value="open_weight">Open-Weight</option>
            <option value="frontier">Frontier</option>
          </select>
          <select value={mode} onChange={(e) => setMode(e.target.value as ExecutionMode)} className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm">
            <option value="mock">Mock (Deterministic)</option>
            <option value="live">Live (OpenRouter)</option>
          </select>
          <button
            type="button"
            disabled={running}
            onClick={() => void handleRun()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {running ? "Running Pipeline…" : "Run 5-Stage QA"}
          </button>
          {running && (
            <button
              type="button"
              onClick={() => void handleStop()}
              className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-rose-50 px-3 py-1.5 text-sm font-medium text-rose-800 hover:bg-rose-100"
            >
              Stop
            </button>
          )}
        </div>
      </div>

      {notice && (
        <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-900">
          {notice}
        </div>
      )}
      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
              Redacted Call / Chat Transcript
            </h2>
            <p className="mt-2 rounded-lg bg-slate-50 p-3.5 text-sm leading-relaxed text-slate-800">
              {inter.transcript_redacted}
            </p>
            <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-600">
              <span>Agent: <strong>{inter.agent_id}</strong></span>
              <span>Channel: <strong>{inter.channel}</strong></span>
              <span>CPNI Verified: <strong className={inter.cpni_verified ? "text-emerald-700" : "text-rose-700"}>{inter.cpni_verified ? "Yes" : "No"}</strong></span>
              <span>Proposed Credit: <strong>{formatUsd(inter.proposed_credit_usd)}</strong></span>
            </div>
          </section>

          <section className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">QA Rubric Score</h2>
                <span className={`text-xl font-bold tabular-nums ${dossier.qa_rubric?.coaching_required ? "text-amber-700" : "text-emerald-700"}`}>
                  {dossier.qa_rubric ? `${dossier.qa_rubric.overall_score}/100` : "—"}
                </span>
              </div>
              <div className="mt-4 space-y-2.5">
                {dossier.qa_rubric &&
                  Object.entries(dossier.qa_rubric.dimensions).map(([dim, val]) => (
                    <div key={dim}>
                      <div className="flex justify-between text-xs text-slate-700">
                        <span className="capitalize">{dim.replaceAll("_", " ")}</span>
                        <span className="tabular-nums font-medium">{val}</span>
                      </div>
                      <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full ${val >= 70 ? "bg-emerald-500" : "bg-amber-500"}`}
                          style={{ width: `${Math.min(100, Math.max(0, val))}%` }}
                        />
                      </div>
                    </div>
                  ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">Churn Risk Index</h2>
                <span className="text-xl font-bold tabular-nums text-slate-900">
                  {dossier.churn_risk ? dossier.churn_risk.score.toFixed(2) : "—"}
                </span>
              </div>
              {dossier.churn_risk && (
                <div className="mt-3 space-y-3">
                  <div className="flex items-center gap-2 text-xs">
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-semibold uppercase text-slate-700">
                      {dossier.churn_risk.band}
                    </span>
                    <span className="text-slate-600">
                      {dossier.churn_risk.retention_eligible ? "Retention offer eligible" : "Standard monitoring"}
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {dossier.churn_risk.risk_factors.map((f) => (
                      <span key={f} className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                        {f}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
              6-Stage Agent Harness Execution
            </h2>
            <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
              {STAGES.map((stage) => {
                const done = events.some((e) => e.node_name === stage && e.event_type === "node_completed");
                const blocked = events.some((e) => e.node_name === stage && e.event_type === "node_blocked");
                const paused = events.some((e) => e.node_name === stage && e.event_type === "hitl_paused");
                const started = events.some((e) => e.node_name === stage && e.event_type === "node_started");
                return (
                  <div
                    key={stage}
                    className={`rounded-lg border px-3 py-2 text-xs font-medium ${
                      blocked
                        ? "border-rose-300 bg-rose-50 text-rose-800"
                        : paused
                          ? "border-amber-300 bg-amber-50 text-amber-800"
                          : done
                            ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                            : started
                              ? "border-sky-300 bg-sky-50 text-sky-800"
                              : "border-slate-200 bg-slate-50 text-slate-500"
                    }`}
                  >
                    {stage}
                  </div>
                );
              })}
            </div>

            {dossier.checker_verdict && (
              <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                <div className="flex items-center gap-2 font-semibold text-slate-800">
                  {dossier.checker_verdict.approved ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  ) : (
                    <ShieldAlert className="h-4 w-4 text-rose-600" />
                  )}
                  Independent Checker: {dossier.checker_verdict.severity.toUpperCase()}
                </div>
                <div className="mt-1 flex flex-wrap gap-3 text-slate-600">
                  <span>Citations: {dossier.checker_verdict.citation_grounded ? "OK" : "FAIL"}</span>
                  <span>Math: {dossier.checker_verdict.math_consistent ? "OK" : "DRIFT"}</span>
                  <span>Risk Tier: {dossier.checker_verdict.risk_tier_compliant ? "OK" : "BYPASS"}</span>
                  <span>PII Clean: {dossier.checker_verdict.pii_clean ? "OK" : "LEAK"}</span>
                </div>
              </div>
            )}

            {dossier.last_trace && (
              <details className="mt-4 rounded-lg border border-slate-200 bg-white p-3 text-xs">
                <summary className="cursor-pointer font-semibold text-slate-700">
                  Trace Spans ({dossier.last_trace.spans.length} spans · {dossier.last_trace.total_duration_ms.toFixed(1)} ms · ${dossier.last_trace.total_cost_usd.toFixed(6)})
                </summary>
                <div className="mt-2 space-y-1.5">
                  {dossier.last_trace.spans.map((sp) => (
                    <div key={sp.span_id} className="rounded bg-slate-50 px-2.5 py-1.5 font-mono text-[11px] text-slate-700">
                      {sp.name} · {sp.duration_ms}ms · {sp.status}
                    </div>
                  ))}
                </div>
              </details>
            )}
          </section>
        </div>

        <div className="space-y-6">
          <section className="rounded-xl border border-amber-200 bg-amber-50/60 p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm font-semibold text-amber-900">
              <Lock className="h-4 w-4" />
              TIER_2 Supervisor Approval Gate
            </div>
            <p className="mt-1 text-xs text-amber-800">
              Proposed credit: <strong>{formatUsd(inter.proposed_credit_usd)}</strong>. Writes require explicit human sign-off and post idempotently to the ledger.
            </p>
            <div className="mt-3 space-y-2.5">
              <input
                value={reviewer}
                onChange={(e) => setReviewer(e.target.value)}
                placeholder="Reviewer ID"
                className="w-full rounded-lg border border-amber-300 bg-white px-2.5 py-1.5 text-sm"
              />
              <textarea
                rows={2}
                value={reviewNote}
                onChange={(e) => setReviewNote(e.target.value)}
                placeholder="Supervisor review note…"
                className="w-full rounded-lg border border-amber-300 bg-white p-2 text-sm"
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={!canHitl || hitlBusy}
                  onClick={() => void handleHitl(true)}
                  className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-emerald-700 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                </button>
                <button
                  type="button"
                  disabled={!canHitl || hitlBusy}
                  onClick={() => void handleHitl(false)}
                  className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-rose-700 px-3 py-2 text-xs font-semibold text-white hover:bg-rose-800 disabled:opacity-50"
                >
                  <XCircle className="h-3.5 w-3.5" /> Reject
                </button>
              </div>
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
              Retention Credits ({dossier.retention_credits.length})
            </h2>
            {dossier.retention_credits.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">No credits posted yet.</p>
            ) : (
              <div className="mt-2 space-y-2">
                {dossier.retention_credits.map((c) => (
                  <div key={c.id} className="rounded-lg border border-emerald-200 bg-emerald-50 p-2.5 text-xs">
                    <div className="font-semibold text-emerald-900">{formatUsd(c.amount_usd)} · {c.status}</div>
                    <div className="font-mono text-[11px] text-emerald-800">{c.ledger_ref}</div>
                    <div className="text-emerald-800">By {c.approved_by}</div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
              Hash-Chained Audit Trail
            </h2>
            <div className="mt-2 space-y-2">
              {dossier.audit_trail.length === 0 ? (
                <p className="text-xs text-slate-500">No audit entries for this ticket yet.</p>
              ) : (
                dossier.audit_trail.map((a) => (
                  <div key={a.id} className="rounded border border-slate-200 bg-slate-50 p-2 text-[11px]">
                    <div className="font-semibold text-slate-800">{a.action}</div>
                    <div className="text-slate-600">{a.actor_id} · {a.risk_tier}</div>
                    <div className="truncate font-mono text-[10px] text-slate-500">sha256:{a.entry_hash}</div>
                  </div>
                ))
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
