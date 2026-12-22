"use client";

import { useState } from "react";
import { AlertTriangle, CheckCircle2, ClipboardCheck, Loader2, Play, Sparkles } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_ADLC_API_URL ?? "http://127.0.0.1:8000";

interface BlockingQuestion {
  id: string;
  impact_area: "Architecture" | "Governance" | "Economics" | "Rollout";
  question: string;
  why_it_matters: string;
  default_assumption: string;
}

interface WorkflowStep {
  step_number: number;
  step_name: string;
  actor_type: "DETERMINISTIC_CODE" | "SINGLE_LLM_CALL" | "AGENT_HARNESS" | "HUMAN_GATE";
  rationale: string;
  guardrail: string;
}

interface ArchitectureOption {
  option_id: "A" | "B" | "C";
  label: string;
  recommended: boolean;
  summary: string;
  failure_risk: "Low" | "Medium" | "High";
  latency_profile: string;
  build_effort: string;
  monthly_cost_range_usd: string;
  cost_assumptions: string;
  governance_overhead: string;
  when_to_choose: string;
}

interface FailureModeItem {
  id: string;
  failure_mode: string;
  severity: "Critical" | "High" | "Medium";
  blast_radius: string;
  engineering_control: string;
}

interface StarterEvalCase {
  case_id: string;
  category: string;
  scenario: string;
  expected_behavior: string;
  pass_threshold: string;
}

interface EngineeringPack {
  funding_gate: string;
  headline: string;
  executive_summary: string;
  deterministic_share_pct: number;
  assumptions_used: string[];
  workflow_decomposition: WorkflowStep[];
  tradeoff_matrix: ArchitectureOption[];
  fmea_register: FailureModeItem[];
  starter_eval_suite: StarterEvalCase[];
  spec_markdown: string;
  eval_set_json: string;
}

interface DiscoveryResponse {
  thread_id: string;
  status: "awaiting_clarification" | "completed";
  inference_mode: string;
  inference_note?: string;
  detected_domain: string;
  detected_systems: string[];
  confirmed_facts: string[];
  blocking_questions: BlockingQuestion[];
  pack: EngineeringPack | null;
}

const SAMPLE_REQUIREMENT =
  "Automate incoming card dispute triage for a regional bank. Must redact PII before any model call, compute Regulation E 10-business-day deadlines deterministically, cite 12 CFR Part 1005 clauses, and pause for human approval before posting any provisional credit over $1,000.";

export function DiscoveryWorkbenchClient() {
  const [requirement, setRequirement] = useState(SAMPLE_REQUIREMENT);
  const [monthlyVolume, setMonthlyVolume] = useState(5000);
  const [sensitivity, setSensitivity] = useState<"standard" | "regulated_pii" | "strict_vpc">(
    "regulated_pii",
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DiscoveryResponse | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [copiedKey, setCopiedKey] = useState<"spec" | "eval" | null>(null);

  async function handleStart(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setAnswers({});
    try {
      const res = await fetch(`${API_BASE}/api/discovery/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          workflow_requirement: requirement.trim(),
          monthly_volume: monthlyVolume,
          data_sensitivity: sensitivity,
        }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }
      const data: DiscoveryResponse = await res.json();
      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : `Unable to reach ADLC Engine at ${API_BASE}. Ensure the server (:8000) is running.`,
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleResume(e: React.FormEvent) {
    e.preventDefault();
    if (!result) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/discovery/resume`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          thread_id: result.thread_id,
          answers,
          use_assumptions_for_blank: true,
        }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }
      const data: DiscoveryResponse = await res.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resume discovery thread.");
    } finally {
      setLoading(false);
    }
  }

  async function copyArtifact(key: "spec" | "eval", content: string) {
    await navigator.clipboard.writeText(content);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1800);
  }

  return (
    <main className="mx-auto max-w-6xl space-y-8 px-4 py-8 text-slate-900 sm:px-6">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold tracking-wider text-sky-700 uppercase">
              Two-Pass Spec-Driven Discovery · LangGraph interrupt()
            </p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-950">
              FDE Intake &amp; Architecture Workbench
            </h1>
            <p className="mt-2 max-w-3xl text-sm text-slate-600">
              Pass 1 interrogates blocking operational unknowns and pauses on a durable checkpoint.
              Pass 2 resumes to emit an atomic workflow decomposition, 3-option trade-off matrix,
              FMEA register, and exportable <code className="rounded bg-slate-100 px-1">spec.md</code>{" "}
              + <code className="rounded bg-slate-100 px-1">eval_set.json</code>.
            </p>
          </div>
          {result && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700">
              <Sparkles className="h-3.5 w-3.5 text-sky-600" aria-hidden="true" />
              {result.detected_domain} · {result.inference_mode}
            </span>
          )}
        </div>

        <form onSubmit={handleStart} className="mt-6 space-y-4">
          <div>
            <label htmlFor="workflow-req" className="block text-sm font-medium text-slate-800">
              Workflow requirement
            </label>
            <textarea
              id="workflow-req"
              rows={3}
              required
              minLength={12}
              value={requirement}
              onChange={(e) => setRequirement(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-sky-600 focus:ring-2 focus:ring-sky-600/20 focus:outline-none"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="monthly-vol" className="block text-sm font-medium text-slate-800">
                Monthly volume
              </label>
              <input
                id="monthly-vol"
                type="number"
                min={10}
                max={5000000}
                value={monthlyVolume}
                onChange={(e) => setMonthlyVolume(Number(e.target.value) || 5000)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-600 focus:ring-2 focus:ring-sky-600/20 focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="sensitivity" className="block text-sm font-medium text-slate-800">
                Data sensitivity
              </label>
              <select
                id="sensitivity"
                value={sensitivity}
                onChange={(e) =>
                  setSensitivity(e.target.value as "standard" | "regulated_pii" | "strict_vpc")
                }
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-sky-600 focus:ring-2 focus:ring-sky-600/20 focus:outline-none"
              >
                <option value="standard">Standard</option>
                <option value="regulated_pii">Regulated PII</option>
                <option value="strict_vpc">Strict VPC / Air-gapped</option>
              </select>
            </div>

            <div className="flex items-end">
              <button
                type="submit"
                disabled={loading}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:opacity-60"
              >
                {loading ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Play className="h-4 w-4" aria-hidden="true" />
                )}
                Run Pass 1 Discovery
              </button>
            </div>
          </div>
        </form>

        {error && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}
      </section>

      {result && result.status === "awaiting_clarification" && (
        <section className="rounded-xl border border-amber-200 bg-amber-50/50 p-6">
          <h2 className="text-lg font-semibold text-slate-950">
            Pass 1 Paused — Clarify Blocking Unknowns
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Thread <code className="rounded bg-white px-1.5 py-0.5">{result.thread_id}</code> is
            paused on a LangGraph checkpoint. Blank answers fall back to the documented default
            assumption.
          </p>

          <form onSubmit={handleResume} className="mt-5 space-y-4">
            {result.blocking_questions.map((q) => (
              <div key={q.id} className="rounded-lg border border-slate-200 bg-white p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label htmlFor={q.id} className="text-sm font-medium text-slate-950">
                    {q.question}
                  </label>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                    {q.impact_area}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">{q.why_it_matters}</p>
                <input
                  id={q.id}
                  type="text"
                  placeholder={`Default: ${q.default_assumption}`}
                  value={answers[q.id] ?? ""}
                  onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                  className="mt-2.5 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-sky-600 focus:ring-2 focus:ring-sky-600/20 focus:outline-none"
                />
              </div>
            ))}

            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg bg-sky-700 px-5 py-2 text-sm font-medium text-white transition hover:bg-sky-800 disabled:opacity-60"
            >
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              )}
              Resume Pass 2 &amp; Generate Spec
            </button>
          </form>
        </section>
      )}

      {result && result.status === "completed" && result.pack && (
        <div className="space-y-6">
          <section className="rounded-xl border border-emerald-200 bg-white p-6 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <span className="inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-800 ring-1 ring-emerald-200">
                  Gate: {result.pack.funding_gate}
                </span>
                <h2 className="mt-2 text-xl font-semibold text-slate-950">
                  {result.pack.headline}
                </h2>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-2 text-right">
                <span className="block text-[11px] uppercase tracking-wide text-slate-500">
                  Deterministic Share
                </span>
                <span className="text-lg font-semibold text-slate-950">
                  {result.pack.deterministic_share_pct}%
                </span>
              </div>
            </div>
            <p className="mt-3 text-sm text-slate-700">{result.pack.executive_summary}</p>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
            <h3 className="text-base font-semibold text-slate-950">
              Atomic Workflow Decomposition
            </h3>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {result.pack.workflow_decomposition.map((step) => (
                <div key={step.step_number} className="rounded-lg border border-slate-200 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900">
                      {step.step_number}. {step.step_name}
                    </span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                      {step.actor_type}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-600">{step.rationale}</p>
                  <p className="mt-1.5 text-xs font-medium text-sky-800">
                    Guardrail: {step.guardrail}
                  </p>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="text-base font-semibold text-slate-950">Exportable Artifacts</h3>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => copyArtifact("spec", result.pack!.spec_markdown)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-50"
                >
                  <ClipboardCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  {copiedKey === "spec" ? "Copied spec.md" : "Copy spec.md"}
                </button>
                <button
                  type="button"
                  onClick={() => copyArtifact("eval", result.pack!.eval_set_json)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-50"
                >
                  <ClipboardCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  {copiedKey === "eval" ? "Copied eval_set.json" : "Copy eval_set.json"}
                </button>
              </div>
            </div>
            <pre className="mt-4 max-h-72 overflow-auto rounded-lg bg-slate-950 p-4 text-xs text-slate-100">
              {result.pack.spec_markdown}
            </pre>
          </section>
        </div>
      )}
    </main>
  );
}
