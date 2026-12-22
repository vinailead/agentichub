"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  FileText,
  Lock,
  Play,
  RotateCcw,
  Scale,
  ShieldAlert,
  ShieldCheck,
  Square,
  XCircle,
} from "lucide-react";
import {
  fetchDisputeDossier,
  fetchHealth,
  streamDisputeInvestigation,
  streamResumeDisputeInvestigation,
  submitHitlDecision,
} from "@/lib/api";
import type {
  DisputeDossier,
  ExecutionMode,
  GraphStreamEvent,
  ModelTrack,
} from "@/lib/contracts";
import {
  formatCategoryLabel,
  formatShortDate,
  formatStatusLabel,
  formatUsd,
  riskTierBadgeClass,
  statusBadgeClass,
} from "@/lib/format";

const STAGE_ORDER = [
  { id: "security_gateway", label: "1. Security & PII Vault Gateway" },
  { id: "investigate_core_banking", label: "2. Core Banking MCP Investigation" },
  { id: "retrieve_reg_e_policy", label: "3. Hybrid Policy RAG (12 CFR 1005)" },
  { id: "compute_statutory_rules", label: "4. Deterministic Reg-E Calculator" },
  { id: "producer_and_checker", label: "5. Producer + Independent Checker" },
  { id: "hitl_gate_and_ledger_post", label: "6. Durable TIER_2 HITL & Ledger Gate" },
] as const;

type StageStatus = "idle" | "running" | "completed" | "blocked" | "paused" | "error";

interface StageState {
  status: StageStatus;
  durationMs: number | null;
  summary: Record<string, unknown>;
}

function initialStages(): Record<string, StageState> {
  const map: Record<string, StageState> = {};
  for (const s of STAGE_ORDER) {
    map[s.id] = { status: "idle", durationMs: null, summary: {} };
  }
  return map;
}

function assertNever(value: never): never {
  throw new Error(`Unhandled stream event type: ${String(value)}`);
}

export function CaseWorkbenchClient({ disputeId }: { disputeId: string }) {
  const [dossier, setDossier] = useState<DisputeDossier | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [track, setTrack] = useState<ModelTrack>("tiered_hybrid");
  const [mode, setMode] = useState<ExecutionMode>("mock");
  const [liveReady, setLiveReady] = useState<boolean>(false);
  const [streaming, setStreaming] = useState<boolean>(false);
  const [stages, setStages] = useState<Record<string, StageState>>(initialStages);
  const [expandedStage, setExpandedStage] = useState<string | null>(null);
  const [failedNode, setFailedNode] = useState<string | null>(null);
  const [liveMessage, setLiveMessage] = useState<string>("");
  const abortRef = useRef<AbortController | null>(null);

  const [reviewer, setReviewer] = useState<string>("senior_dispute_officer");
  const [reviewNote, setReviewNote] = useState<string>("Verified ledger evidence & Reg-E timeline.");
  const [overrideAmount, setOverrideAmount] = useState<string>("");
  const [hitlBusy, setHitlBusy] = useState<boolean>(false);
  const [hitlBanner, setHitlBanner] = useState<string | null>(null);

  const loadDossier = useCallback(async () => {
    setError(null);
    try {
      const data = await fetchDisputeDossier(disputeId);
      setDossier(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dispute dossier.");
    } finally {
      setLoading(false);
    }
  }, [disputeId]);

  useEffect(() => {
    let active = true;
    fetchDisputeDossier(disputeId)
      .then((data) => {
        if (!active) return;
        setDossier(data);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load dispute dossier.");
        setLoading(false);
      });
    fetchHealth()
      .then((h) => {
        if (!active) return;
        setLiveReady(h.live_ready);
        if (h.live_ready) setMode("live");
      })
      .catch(() => {
        if (active) setLiveReady(false);
      });
    return () => {
      active = false;
      abortRef.current?.abort();
    };
  }, [disputeId]);

  const applyStreamEvent = useCallback((event: GraphStreamEvent) => {
    const node = event.node_name;
    switch (event.event_type) {
      case "run_started":
        setStages(initialStages());
        setLiveMessage("6-stage Banking Dispute Handler investigation started.");
        break;
      case "node_started":
        if (node) {
          setStages((prev) => ({
            ...prev,
            [node]: {
              status: "running",
              durationMs: null,
              summary: prev[node]?.summary ?? {},
            },
          }));
          setLiveMessage(`Running stage ${node}…`);
        }
        break;
      case "node_completed":
        if (node) {
          setStages((prev) => ({
            ...prev,
            [node]: {
              status: "completed",
              durationMs: event.duration_ms,
              summary: event.payload,
            },
          }));
        }
        break;
      case "node_blocked":
        if (node) {
          setStages((prev) => ({
            ...prev,
            [node]: {
              status: "blocked",
              durationMs: event.duration_ms,
              summary: event.payload,
            },
          }));
          setLiveMessage("Security Gateway blocked prompt injection fail-closed.");
        }
        break;
      case "hitl_paused":
        if (node) {
          setStages((prev) => ({
            ...prev,
            [node]: {
              status: "paused",
              durationMs: event.duration_ms,
              summary: event.payload,
            },
          }));
          setLiveMessage("Execution paused at TIER_2 HITL gate awaiting human sign-off.");
        }
        break;
      case "run_completed":
        setLiveMessage("Investigation completed and persisted to audit ledger.");
        break;
      case "run_error": {
        const failed = node ?? (typeof event.payload.failed_node === "string" ? event.payload.failed_node : null);
        if (failed) {
          setFailedNode(failed);
          setStages((prev) => ({
            ...prev,
            [failed]: {
              status: "error",
              durationMs: event.duration_ms,
              summary: event.payload,
            },
          }));
        }
        setError(String(event.payload.message ?? "Investigation failed."));
        break;
      }
      default:
        assertNever(event);
    }
  }, []);

  const handleRunStream = async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setStreaming(true);
    setError(null);
    setHitlBanner(null);
    setFailedNode(null);
    setStages(initialStages());

    try {
      await streamDisputeInvestigation(
        disputeId,
        { track, mode },
        applyStreamEvent,
        controller.signal,
      );
      await loadDossier();
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        setLiveMessage("Stream canceled by analyst.");
      } else {
        setError(err instanceof Error ? err.message : "SSE stream error.");
      }
    } finally {
      setStreaming(false);
    }
  };

  const handleResumeStream = async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setStreaming(true);
    setError(null);
    setHitlBanner(null);
    setLiveMessage("Resuming from last saved checkpoint…");

    try {
      await streamResumeDisputeInvestigation(
        disputeId,
        { track, mode },
        applyStreamEvent,
        controller.signal,
      );
      setFailedNode(null);
      await loadDossier();
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        setLiveMessage("Resume stream canceled by analyst.");
      } else {
        setError(err instanceof Error ? err.message : "Resume SSE stream error.");
      }
    } finally {
      setStreaming(false);
    }
  };

  const resumableNode =
    failedNode ?? (dossier?.checkpoint_status === "failed" ? (dossier.failed_node ?? null) : null);

  const handleHitlDecision = async (approved: boolean) => {
    if (!dossier) return;
    setHitlBusy(true);
    setError(null);
    setHitlBanner(null);
    try {
      const idemKey = `hitl-${dossier.dispute.id}-${dossier.dispute.thread_id ?? "manual"}-${approved ? "approve" : "reject"}`;
      const payload: {
        approved: boolean;
        reviewer: string;
        review_note: string;
        override_amount_usd?: string;
        idempotency_key: string;
        mode: ExecutionMode;
      } = {
        approved,
        reviewer: reviewer.trim() || "compliance_officer",
        review_note: reviewNote.trim(),
        idempotency_key: idemKey,
        mode,
      };
      if (overrideAmount.trim()) {
        payload.override_amount_usd = overrideAmount.trim();
      }
      const res = await submitHitlDecision(disputeId, payload);
      setHitlBanner(
        approved
          ? `${res.idempotent_replay ? "Idempotent replay confirmed: " : ""}Approved (${res.ledger_entry_ref ?? res.status}). Updated account balance: ${res.account_balance_usd ? formatUsd(res.account_balance_usd) : "unchanged"}.`
          : `Decision recorded: Rejected. Account balance unchanged (${res.account_balance_usd ? formatUsd(res.account_balance_usd) : "—"}).`,
      );
      await loadDossier();
    } catch (err) {
      setError(err instanceof Error ? err.message : "HITL action failed.");
    } finally {
      setHitlBusy(false);
    }
  };

  if (loading) {
    return <p className="py-16 text-center text-sm text-slate-500">Loading dispute dossier…</p>;
  }

  if (!dossier) {
    return (
      <div className="space-y-4 py-12 text-center">
        <p className="text-sm text-rose-700">{error ?? "Dispute case not found."}</p>
        <Link href="/" className="text-sm font-medium text-sky-700 hover:underline">
          ← Back to Dispute Queue
        </Link>
      </div>
    );
  }

  const { dispute, customer, account, checker_verdict: verdict, statutory_calc: statutory } = dossier;
  const canActHitl =
    dispute.status === "pending_hitl" ||
    dispute.status === "interrupted_hitl" ||
    dispute.status === "open";

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link
            href="/"
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-sky-600"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Queue
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-semibold tracking-tight text-slate-900">
                {dispute.case_number}
              </h1>
              <span
                className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${riskTierBadgeClass(dispute.risk_tier)}`}
              >
                {dispute.risk_tier ?? "Unscored"}
              </span>
              <span
                className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${statusBadgeClass(dispute.status)}`}
              >
                {formatStatusLabel(dispute.status)}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              {dispute.id} · {dispute.channel} · {formatCategoryLabel(dispute.category)}
              {dispute.confidence !== null ? ` · conf ${(dispute.confidence * 100).toFixed(0)}%` : ""}
            </p>
          </div>
        </div>

        <div className="text-right">
          <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Disputed Amount
          </div>
          <div className="text-2xl font-semibold tabular-nums text-slate-900">
            {formatUsd(dispute.disputed_amount_usd)}
          </div>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {hitlBanner && (
        <div role="status" aria-live="polite" className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{hitlBanner}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* LEFT PANE: System of Record */}
        <div className="space-y-4 lg:col-span-5">
          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-900">Customer &amp; Account</h2>
            <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
              <div>
                <div className="text-xs text-slate-500">Customer</div>
                <div className="font-medium text-slate-900">{customer.full_name}</div>
                <div className="text-xs text-slate-500">{customer.segment} · KYC verified</div>
              </div>
              <div>
                <div className="text-xs text-slate-500">Live Account Balance</div>
                <div
                  data-testid="live-account-balance"
                  className="text-lg font-semibold tabular-nums text-slate-900"
                >
                  {formatUsd(account.balance_usd)}
                </div>
                <div className="text-xs text-slate-500">
                  {account.product_type} ••••{account.account_number_last4} ({account.status})
                </div>
              </div>
            </div>
            <div className="mt-3 rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
              <div className="font-semibold text-slate-600">Redacted Dispute Narrative</div>
              <p className="mt-1 leading-relaxed">{dispute.raw_narrative_redacted}</p>
            </div>
            <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
              <span>Opened {formatShortDate(account.opened_at)}</span>
              <span>
                Stolen access device:{" "}
                <strong className="text-slate-700">
                  {dispute.access_device_stolen ? "Yes" : "No"}
                </strong>
              </span>
            </div>
          </section>

          {statutory && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center gap-2">
                <Scale className="h-4 w-4 text-sky-700" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Deterministic Reg-E Statutory Engine
                </h2>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                  <div className="text-slate-500">Provisional Credit Due</div>
                  <div className="mt-0.5 text-sm font-semibold tabular-nums text-slate-900">
                    {formatShortDate(statutory.deadlines.provisional_credit_due_date)}
                  </div>
                  <div className="text-slate-500">
                    {statutory.deadlines.provisional_credit_business_days} business days
                    {statutory.deadlines.is_new_account ? " (New Acct)" : ""}
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                  <div className="text-slate-500">Final Resolution Window</div>
                  <div className="mt-0.5 text-sm font-semibold tabular-nums text-slate-900">
                    {formatShortDate(statutory.deadlines.final_resolution_due_date)}
                  </div>
                  <div className="text-slate-500">
                    {statutory.deadlines.final_resolution_calendar_days} calendar days
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                  <div className="text-slate-500">Consumer Liability Cap</div>
                  <div className="mt-0.5 text-sm font-semibold tabular-nums text-slate-900">
                    {formatUsd(statutory.liability.consumer_liability_cap_usd)}
                  </div>
                  <div className="text-slate-500">{statutory.liability.cfr_citation}</div>
                </div>
                <div className="rounded-lg border border-sky-200 bg-sky-50 p-2.5">
                  <div className="text-sky-800">Recommended Credit</div>
                  <div className="mt-0.5 text-sm font-semibold tabular-nums text-sky-950">
                    {formatUsd(statutory.liability.institution_provisional_credit_usd)}
                  </div>
                  <div className="text-sky-700">Deterministic Decimal</div>
                </div>
              </div>
              <p className="mt-2.5 text-xs text-slate-600">{statutory.liability.rationale}</p>
            </section>
          )}

          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-900">Account Ledger</h2>
            <div className="mt-2 max-h-56 overflow-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-1.5 pr-2">Merchant</th>
                    <th className="py-1.5 pr-2">Channel</th>
                    <th className="py-1.5 text-right">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {dossier.ledger_transactions.map((txn) => {
                    const matched = txn.id === dossier.matched_transaction_id;
                    return (
                      <tr
                        key={txn.id}
                        className={matched ? "bg-amber-50 font-medium text-amber-950" : "text-slate-700"}
                      >
                        <td className="py-1.5 pr-2">
                          {txn.merchant_name}
                          {matched && (
                            <span className="ml-1.5 rounded bg-amber-200 px-1.5 py-0.5 text-[10px] font-semibold text-amber-950">
                              DISPUTED
                            </span>
                          )}
                        </td>
                        <td className="py-1.5 pr-2 text-slate-500">{txn.channel}</td>
                        <td className="py-1.5 text-right tabular-nums">
                          {formatUsd(txn.amount_usd)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            {dossier.provisional_credits.length > 0 && (
              <div className="mt-3 border-t border-slate-200 pt-2">
                <div className="text-xs font-semibold text-emerald-800">Posted Provisional Credits</div>
                {dossier.provisional_credits.map((c) => (
                  <div key={c.id} className="mt-1 flex items-center justify-between rounded bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-900">
                    <span>{c.ledger_entry_ref} · by {c.approved_by}</span>
                    <span className="font-semibold tabular-nums">+{formatUsd(c.amount_usd)}</span>
                  </div>
                ))}
              </div>
            )}
          </section>

          {dossier.retrieved_clauses.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900">
                Retrieved 12 CFR Part 1005 Clauses (BM25 + Dense RRF)
              </h2>
              <ul className="mt-2 space-y-2">
                {dossier.retrieved_clauses.map((c) => (
                  <li key={c.section_id} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-1">
                      <span className="font-semibold text-slate-900">
                        [{c.section_id}] {c.title}
                      </span>
                      {typeof c.rrf_score === "number" && (
                        <span className="tabular-nums text-[11px] text-slate-500">
                          RRF {c.rrf_score.toFixed(4)}
                          {typeof c.bm25_score === "number" ? ` · BM25 ${c.bm25_score.toFixed(2)}` : ""}
                        </span>
                      )}
                    </div>
                    {c.cfr_citation && (
                      <div className="mt-0.5 text-[11px] font-medium text-sky-700">
                        {c.cfr_citation}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        {/* RIGHT PANE: Live Agent SSE Execution & HITL */}
        <div className="space-y-4 lg:col-span-7">
          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">
                  6-Stage Multi-Agent Investigation
                </h2>
                <p className="text-xs text-slate-500">
                  Real-time SSE execution stream across gateway, core DB, RAG, statutory math, checker, and HITL gate.
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Model execution track"
                  value={track}
                  onChange={(e) => {
                    const v = e.target.value;
                    if (v === "open_weight" || v === "frontier" || v === "tiered_hybrid") {
                      setTrack(v);
                    }
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800"
                >
                  <option value="tiered_hybrid">Track C: Tiered Hybrid</option>
                  <option value="frontier">Track B: Frontier API</option>
                  <option value="open_weight">Track A: Open-Weight</option>
                </select>
                <select
                  aria-label="Execution mode"
                  value={mode}
                  onChange={(e) => {
                    const v = e.target.value;
                    if (v === "mock" || v === "live") setMode(v);
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800"
                >
                  <option value="mock">Mock (Deterministic)</option>
                  <option value="live" disabled={!liveReady}>
                    Live (OpenRouter){liveReady ? "" : " — Unavailable"}
                  </option>
                </select>
                {streaming ? (
                  <button
                    type="button"
                    onClick={() => abortRef.current?.abort()}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-rose-700"
                  >
                    <Square className="h-3.5 w-3.5" aria-hidden="true" />
                    Stop
                  </button>
                ) : (
                  <>
                    {resumableNode && (
                      <button
                        type="button"
                        onClick={() => void handleResumeStream()}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-amber-400 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-950 hover:bg-amber-100"
                      >
                        <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                        Resume from {resumableNode}
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => void handleRunStream()}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
                    >
                      <Play className="h-3.5 w-3.5" aria-hidden="true" />
                      Run Agent Investigation
                    </button>
                  </>
                )}
              </div>
            </div>

            <div aria-live="polite" className="mt-2 min-h-[1rem] text-xs font-medium text-sky-700">
              {liveMessage}
            </div>

            <ol className="mt-3 space-y-2">
              {STAGE_ORDER.map((stage) => {
                const st = stages[stage.id] ?? { status: "idle", durationMs: null, summary: {} };
                const hasSummary = Object.keys(st.summary).length > 0;
                const isOpen = expandedStage === stage.id;
                return (
                  <li
                    key={stage.id}
                    className={`rounded-lg border text-xs ${
                      st.status === "completed"
                        ? "border-emerald-200 bg-emerald-50/70"
                        : st.status === "running"
                          ? "border-sky-300 bg-sky-50"
                          : st.status === "blocked" || st.status === "error"
                            ? "border-rose-300 bg-rose-50"
                            : st.status === "paused"
                              ? "border-amber-300 bg-amber-50"
                              : "border-slate-200 bg-slate-50/50"
                    }`}
                  >
                    <button
                      type="button"
                      aria-expanded={hasSummary ? isOpen : undefined}
                      onClick={() => hasSummary && setExpandedStage(isOpen ? null : stage.id)}
                      className={`flex w-full items-start justify-between gap-3 px-3 py-2 text-left ${
                        hasSummary ? "cursor-pointer hover:bg-white/40" : "cursor-default"
                      }`}
                    >
                      <div className="flex items-start gap-2">
                        <StageIcon status={st.status} />
                        <div>
                          <div className="flex items-center gap-1 font-semibold text-slate-900">
                            {stage.label}
                            {hasSummary &&
                              (isOpen ? (
                                <ChevronDown className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
                              ) : (
                                <ChevronRight className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
                              ))}
                          </div>
                          {hasSummary && (
                            <div className="mt-0.5 text-[11px] text-slate-600">
                              {formatSummaryLine(st.summary)}
                            </div>
                          )}
                        </div>
                      </div>
                      <span className="shrink-0 tabular-nums text-[11px] font-medium text-slate-500">
                        {st.durationMs !== null ? `${st.durationMs.toFixed(0)} ms` : st.status}
                      </span>
                    </button>
                    {hasSummary && isOpen && (
                      <div className="border-t border-slate-200/80 bg-white/80 px-3 py-2">
                        <div className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                          Node Trace &amp; Structured Reasoning (Redacted / Safe)
                        </div>
                        <pre className="overflow-x-auto whitespace-pre-wrap break-words font-mono text-[10px] text-slate-800">
                          {JSON.stringify(st.summary, null, 2)}
                        </pre>
                      </div>
                    )}
                  </li>
                );
              })}
            </ol>
          </section>

          {verdict && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  {verdict.approved ? (
                    <ShieldCheck className="h-4 w-4 text-emerald-600" aria-hidden="true" />
                  ) : (
                    <ShieldAlert className="h-4 w-4 text-rose-600" aria-hidden="true" />
                  )}
                  <h2 className="text-sm font-semibold text-slate-900">
                    Independent Compliance Checker Verdict
                  </h2>
                </div>
                <span
                  className={`rounded-full border px-2 py-0.5 text-xs font-medium ${
                    verdict.approved
                      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                      : "border-rose-200 bg-rose-50 text-rose-800"
                  }`}
                >
                  {verdict.approved ? "PASS" : "FLAGGED · FORCED TIER_2"}
                </span>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                <CheckPill label="Citations Grounded" ok={verdict.citation_grounded} />
                <CheckPill label="Statutory Math" ok={verdict.math_consistent} />
                <CheckPill label="Risk Tier Policy" ok={verdict.risk_tier_compliant} />
                <CheckPill label="PII Clean" ok={verdict.pii_clean} />
              </div>
              {verdict.findings.length > 0 && (
                <ul className="mt-3 space-y-1.5">
                  {verdict.findings.map((f, idx) => (
                    <li
                      key={`${f.code}-${idx}`}
                      className="rounded border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs text-rose-900"
                    >
                      <strong>[{f.code}]</strong> {f.message}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {dossier.consumer_notice_text && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-slate-600" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Generated Consumer Reg-E Notice Letter
                </h2>
              </div>
              <pre className="mt-2 whitespace-pre-wrap rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs leading-relaxed text-slate-800">
                {dossier.consumer_notice_text}
              </pre>
            </section>
          )}

          <section className="rounded-xl border border-amber-300 bg-amber-50/70 p-4 shadow-sm">
            <div className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-amber-800" aria-hidden="true" />
              <h2 className="text-sm font-semibold text-amber-950">
                TIER_2 Human-in-the-Loop Decision Gate
              </h2>
            </div>
            <p className="mt-1 text-xs text-amber-900">
              Approving a credit atomically inserts an idempotent ProvisionalCredit row, updates Account.balance_usd, and appends a SHA-256 hash-chained audit record.
            </p>
            <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label className="block text-xs">
                <span className="mb-1 block font-medium text-amber-950">Reviewer ID</span>
                <input
                  type="text"
                  value={reviewer}
                  onChange={(e) => setReviewer(e.target.value)}
                  className="w-full rounded-lg border border-amber-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
                />
              </label>
              <label className="block text-xs">
                <span className="mb-1 block font-medium text-amber-950">
                  Override Amount USD (optional)
                </span>
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={overrideAmount}
                  onChange={(e) => setOverrideAmount(e.target.value)}
                  placeholder="Default: model/statutory amount"
                  className="w-full rounded-lg border border-amber-300 bg-white px-2.5 py-1.5 text-sm tabular-nums text-slate-900"
                />
              </label>
            </div>
            <label className="mt-3 block text-xs">
              <span className="mb-1 block font-medium text-amber-950">Compliance Review Note</span>
              <input
                type="text"
                value={reviewNote}
                onChange={(e) => setReviewNote(e.target.value)}
                className="w-full rounded-lg border border-amber-300 bg-white px-2.5 py-1.5 text-sm text-slate-900"
              />
            </label>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={hitlBusy || !canActHitl}
                onClick={() => void handleHitlDecision(true)}
                className="rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
              >
                {hitlBusy ? "Posting…" : "Approve & Post Provisional Credit"}
              </button>
              <button
                type="button"
                disabled={hitlBusy || !canActHitl}
                onClick={() => void handleHitlDecision(false)}
                className="rounded-lg border border-rose-300 bg-white px-4 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-50 disabled:opacity-50"
              >
                Reject
              </button>
            </div>
          </section>

          {dossier.audit_trail.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900">Case Audit Trail</h2>
              <ul className="mt-2 space-y-1.5">
                {dossier.audit_trail.map((row) => (
                  <li key={row.id} className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-50 px-2.5 py-1.5 text-xs">
                    <span>
                      <strong className="text-slate-900">{row.action}</strong>{" "}
                      <span className="text-slate-500">by {row.actor_id}</span>
                    </span>
                    <span className="font-mono text-[11px] text-slate-500">
                      #{row.id} · {row.entry_hash.slice(0, 10)}…
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </div>
    </div>
  );
}

function StageIcon({ status }: { status: StageStatus }) {
  switch (status) {
    case "completed":
      return <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" aria-hidden="true" />;
    case "running":
      return <Clock className="mt-0.5 h-4 w-4 shrink-0 animate-pulse text-sky-600" aria-hidden="true" />;
    case "blocked":
    case "error":
      return <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" aria-hidden="true" />;
    case "paused":
      return <Lock className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" aria-hidden="true" />;
    default:
      return <span className="mt-1 h-3 w-3 shrink-0 rounded-full border border-slate-300 bg-white" aria-hidden="true" />;
  }
}

function CheckPill({ label, ok }: { label: string; ok: boolean }) {
  return (
    <div
      className={`rounded-lg border px-2.5 py-1.5 font-medium ${
        ok
          ? "border-emerald-200 bg-emerald-50 text-emerald-800"
          : "border-rose-200 bg-rose-50 text-rose-800"
      }`}
    >
      {ok ? "✓" : "✕"} {label}
    </div>
  );
}

function formatSummaryLine(summary: Record<string, unknown>): string {
  const parts: string[] = [];
  for (const [k, v] of Object.entries(summary)) {
    if (v === null || v === undefined || v === "") continue;
    if (Array.isArray(v)) {
      parts.push(`${k}: ${v.join(", ")}`);
    } else if (typeof v === "number") {
      parts.push(`${k}: ${Number.isInteger(v) ? v : v.toFixed(4)}`);
    } else {
      parts.push(`${k}: ${String(v)}`);
    }
  }
  return parts.join(" · ");
}
