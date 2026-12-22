"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, Play, Square, XCircle } from "lucide-react";
import {
  fetchInsuranceClaim,
  resolveInsuranceHitl,
  stopInsuranceThread,
  streamInsuranceClaimRun,
  type InsuranceClaim,
} from "@/lib/insurance-api";

export function InsuranceDossierClient({ claimId }: { claimId: string }) {
  const [claim, setClaim] = useState<InsuranceClaim | null>(null);
  const [events, setEvents] = useState<Array<{ event: string; data: Record<string, unknown> }>>([]);
  const [running, setRunning] = useState(false);
  const [busyHitl, setBusyHitl] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const loadClaim = useCallback(async () => {
    const data = await fetchInsuranceClaim(claimId);
    setClaim(data);
  }, [claimId]);

  useEffect(() => {
    let active = true;
    fetchInsuranceClaim(claimId)
      .then((data) => {
        if (active) setClaim(data);
      })
      .catch(() => {
        if (active) setMessage("Failed to load claim");
      });
    return () => {
      active = false;
    };
  }, [claimId]);

  const handleRun = async () => {
    setRunning(true);
    setEvents([]);
    setMessage(null);
    try {
      await streamInsuranceClaimRun(claimId, "tiered_hybrid", "mock", (event, data) => {
        setEvents((prev) => [...prev, { event, data }]);
      });
      await loadClaim();
    } catch (err: unknown) {
      setMessage(err instanceof Error ? err.message : "Run failed");
    } finally {
      setRunning(false);
    }
  };

  const handleStop = async () => {
    if (!claim?.thread_id) return;
    await stopInsuranceThread(claim.thread_id);
    setMessage(`Stop signal sent for thread ${claim.thread_id}`);
  };

  const handleHitl = async (approved: boolean) => {
    setBusyHitl(true);
    setMessage(null);
    try {
      const res = await resolveInsuranceHitl(claimId, {
        approved,
        reviewer: "senior_adjuster",
        review_note: approved ? "Approved in Insurance Workbench" : "Rejected pending SIU review",
      });
      setMessage(`HITL decision recorded: ${res.status}`);
      await loadClaim();
    } catch (err: unknown) {
      setMessage(err instanceof Error ? err.message : "HITL decision failed");
    } finally {
      setBusyHitl(false);
    }
  };

  if (!claim) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-8 text-sm text-slate-500">
        Loading claim dossier…
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            href="/insurance"
            className="inline-flex items-center gap-1 text-xs font-medium text-sky-700 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> Back to Claims Queue
          </Link>
          <h1 className="mt-1 text-2xl font-semibold text-slate-900">
            {claim.claim_number} · {claim.policyholder_name}
          </h1>
          <p className="text-sm text-slate-600">
            {claim.policy_number} · {claim.line_of_business.toUpperCase()} · Status:{" "}
            <strong>{claim.status}</strong> ({claim.risk_tier ?? "UNTRIAGED"})
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={running}
            onClick={() => void handleRun()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-700 disabled:opacity-50"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {running ? "Streaming…" : "Run FNOL Pipeline"}
          </button>
          {claim.thread_id ? (
            <button
              type="button"
              onClick={() => void handleStop()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <Square className="h-3.5 w-3.5" aria-hidden="true" />
              Stop Thread
            </button>
          ) : null}
        </div>
      </div>

      {message ? (
        <div className="rounded-lg border border-sky-200 bg-sky-50 px-4 py-2 text-sm text-sky-900">
          {message}
        </div>
      ) : null}

      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Redacted FNOL Packet</h2>
          <p className="mt-2 text-sm leading-relaxed text-slate-700">{claim.narrative_redacted}</p>
          <dl className="mt-4 grid grid-cols-3 gap-3 border-t border-slate-100 pt-4 text-xs">
            <div>
              <dt className="text-slate-500">Est. Loss</dt>
              <dd className="font-semibold text-slate-900">
                ${claim.estimated_loss_usd.toLocaleString()}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Deductible</dt>
              <dd className="font-semibold text-slate-900">
                ${claim.deductible_usd.toLocaleString()}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Net Payout</dt>
              <dd className="font-semibold text-emerald-700">
                ${claim.recommended_payout_usd.toLocaleString()}
              </dd>
            </div>
          </dl>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">HITL Payout Lock</h2>
          <p className="mt-1 text-xs text-slate-600">
            Payouts &ge; $1,000, liability claims, exclusions, and SIU scores &ge; 0.65 require explicit adjuster approval.
          </p>
          <div className="mt-4 flex gap-3">
            <button
              type="button"
              disabled={busyHitl || claim.status !== "interrupted_hitl"}
              onClick={() => void handleHitl(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-40"
            >
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              Approve Payout
            </button>
            <button
              type="button"
              disabled={busyHitl || claim.status !== "interrupted_hitl"}
              onClick={() => void handleHitl(false)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-2 text-sm font-medium text-white hover:bg-rose-700 disabled:opacity-40"
            >
              <XCircle className="h-4 w-4" aria-hidden="true" />
              Reject / Hold
            </button>
          </div>
          {claim.payouts && claim.payouts.length > 0 ? (
            <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
              Disbursed ref: <strong>{claim.payouts[0]?.ledger_ref}</strong> ($
              {claim.payouts[0]?.amount_usd.toLocaleString()})
            </div>
          ) : null}
        </section>
      </div>

      {events.length > 0 ? (
        <section className="rounded-xl border border-slate-200 bg-slate-950 p-4 text-xs text-slate-200">
          <h2 className="mb-2 font-semibold text-white">Live SSE Execution Stream</h2>
          <pre className="max-h-64 overflow-auto">
            {JSON.stringify(events, null, 2)}
          </pre>
        </section>
      ) : null}

      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Retrieved Policy Clauses</h2>
          <ul className="mt-3 space-y-2 text-xs">
            {(claim.retrieved_clauses ?? []).map((clause) => (
              <li key={clause.section_id} className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                <div className="font-semibold text-slate-900">
                  [{clause.section_id}] {clause.title}
                </div>
                <p className="mt-1 text-slate-600">{clause.body}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Producer &amp; Checker Output</h2>
          <pre className="mt-3 max-h-72 overflow-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-800">
            {JSON.stringify(
              {
                producer: claim.producer_output,
                checker: claim.checker_verdict,
              },
              null,
              2,
            )}
          </pre>
        </section>
      </div>
    </main>
  );
}
