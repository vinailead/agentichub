import { z } from "zod";
import { API_BASE_URL, ApiError } from "@/lib/api";
import {
  AuditVerifyResponseSchema,
  BenchmarkReportSchema,
  GraphStreamEventSchema,
  TraceRecordSchema,
  type ExecutionMode,
  type GraphStreamEvent,
  type ModelTrack,
} from "@/lib/contracts";

export const TelecomSummarySchema = z.object({
  total_interactions: z.number(),
  pending_hitl: z.number(),
  blocked_security: z.number(),
  coaching_required: z.number(),
  high_churn_risk: z.number(),
  avg_qa_score: z.number(),
  total_retention_credits_usd: z.string(),
  root_cause_breakdown: z.array(z.object({ code: z.string(), count: z.number() })),
  audit_chain_valid: z.boolean(),
  audit_entry_count: z.number(),
  audit_error: z.string().nullable(),
});
export type TelecomSummary = z.infer<typeof TelecomSummarySchema>;

export const TelecomSubscriberSchema = z.object({
  id: z.string(),
  full_name: z.string(),
  account_masked: z.string(),
  plan_name: z.string(),
  contract_type: z.string(),
  tenure_months: z.number(),
  monthly_charges_usd: z.string(),
  open_tickets: z.number(),
  outage_count_30d: z.number(),
  region: z.string(),
});
export type TelecomSubscriber = z.infer<typeof TelecomSubscriberSchema>;

export const TelecomInteractionSummarySchema = z.object({
  id: z.string(),
  ticket_number: z.string(),
  subscriber_id: z.string(),
  subscriber_name: z.string(),
  account_masked: z.string(),
  plan_name: z.string(),
  contract_type: z.string(),
  region: z.string(),
  channel: z.string(),
  agent_id: z.string(),
  cpni_verified: z.boolean(),
  qa_overall_score: z.number().nullable(),
  qa_coaching_required: z.boolean(),
  churn_risk_score: z.number().nullable(),
  churn_risk_band: z.string().nullable(),
  root_cause_code: z.string().nullable(),
  category: z.string().nullable(),
  risk_tier: z.string().nullable(),
  status: z.string(),
  confidence: z.number().nullable(),
  proposed_credit_usd: z.string(),
  transcript_preview: z.string(),
  thread_id: z.string().nullable(),
  updated_at: z.string(),
});
export type TelecomInteractionSummary = z.infer<typeof TelecomInteractionSummarySchema>;

export const TelecomInteractionListSchema = z.object({
  interactions: z.array(TelecomInteractionSummarySchema),
  total: z.number(),
});

export const TelecomDossierSchema = z.object({
  interaction: z.object({
    id: z.string(),
    ticket_number: z.string(),
    channel: z.string(),
    agent_id: z.string(),
    transcript_redacted: z.string(),
    cpni_verified: z.boolean(),
    qa_overall_score: z.number().nullable(),
    qa_coaching_required: z.boolean(),
    churn_risk_score: z.number().nullable(),
    churn_risk_band: z.string().nullable(),
    root_cause_code: z.string().nullable(),
    category: z.string().nullable(),
    risk_tier: z.string().nullable(),
    status: z.string(),
    confidence: z.number().nullable(),
    proposed_credit_usd: z.string(),
    thread_id: z.string().nullable(),
    created_at: z.string(),
    updated_at: z.string(),
  }),
  subscriber: TelecomSubscriberSchema,
  qa_rubric: z
    .object({
      overall_score: z.number(),
      passed: z.boolean(),
      coaching_required: z.boolean(),
      dimensions: z.record(z.string(), z.number()),
      failed_dimensions: z.array(z.string()),
    })
    .nullable(),
  churn_risk: z
    .object({
      score: z.number(),
      band: z.string(),
      retention_eligible: z.boolean(),
      root_cause_code: z.string(),
      risk_factors: z.array(z.string()),
    })
    .nullable(),
  retrieved_clauses: z.array(
    z.object({
      section_id: z.string(),
      title: z.string(),
      body: z.string(),
      score: z.number().optional(),
    }),
  ),
  producer_output: z.record(z.string(), z.unknown()).nullable(),
  checker_verdict: z
    .object({
      approved: z.boolean(),
      severity: z.string(),
      citation_grounded: z.boolean(),
      math_consistent: z.boolean(),
      risk_tier_compliant: z.boolean(),
      pii_clean: z.boolean(),
      findings: z.array(
        z.object({
          severity: z.string(),
          code: z.string(),
          message: z.string(),
        }),
      ),
    })
    .nullable(),
  last_trace: TraceRecordSchema.nullable(),
  retention_credits: z.array(
    z.object({
      id: z.string(),
      amount_usd: z.string(),
      ledger_ref: z.string(),
      approved_by: z.string(),
      review_note: z.string(),
      status: z.string(),
      approved_at: z.string(),
    }),
  ),
  audit_trail: z.array(
    z.object({
      id: z.number(),
      actor_type: z.string(),
      actor_id: z.string(),
      action: z.string(),
      risk_tier: z.string(),
      entry_hash: z.string(),
      created_at: z.string(),
    }),
  ),
  checkpoint_status: z.string().nullable().optional(),
  failed_node: z.string().nullable().optional(),
});
export type TelecomDossier = z.infer<typeof TelecomDossierSchema>;

export const TelecomHitlResponseSchema = z.object({
  status: z.string(),
  idempotent_replay: z.boolean(),
  ledger_ref: z.string().nullable(),
  credited_amount_usd: z.string().nullable(),
});

async function fetchJson<T>(path: string, schema: z.ZodType<T>, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const err = (await response.json()) as { detail?: unknown };
      if (typeof err.detail === "string") detail = err.detail;
    } catch {
      // keep status message
    }
    throw new ApiError(response.status, detail);
  }
  const raw: unknown = await response.json();
  return schema.parse(raw);
}

export function fetchTelecomSummary() {
  return fetchJson("/api/telecom/summary", TelecomSummarySchema);
}

export function fetchTelecomSubscribers() {
  return fetchJson(
    "/api/telecom/subscribers",
    z.object({ subscribers: z.array(TelecomSubscriberSchema) }),
  );
}

export function fetchTelecomInteractions(params?: {
  status?: string;
  risk_tier?: string;
  root_cause_code?: string;
  coaching_only?: boolean;
  search?: string;
}) {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.risk_tier) qs.set("risk_tier", params.risk_tier);
  if (params?.root_cause_code) qs.set("root_cause_code", params.root_cause_code);
  if (params?.coaching_only) qs.set("coaching_only", "true");
  if (params?.search) qs.set("search", params.search);
  const query = qs.toString();
  return fetchJson(
    `/api/telecom/interactions${query ? `?${query}` : ""}`,
    TelecomInteractionListSchema,
  );
}

export function createTelecomInteraction(payload: {
  subscriber_id: string;
  channel: "voice_transcript" | "chat" | "billing_portal";
  agent_id: string;
  transcript: string;
  proposed_credit_usd: string;
  cpni_verified: boolean;
}) {
  return fetchJson(
    "/api/telecom/interactions",
    z.object({ interaction: TelecomInteractionSummarySchema, pii_redacted_count: z.number() }),
    { method: "POST", body: JSON.stringify(payload) },
  );
}

export function fetchTelecomDossier(id: string) {
  return fetchJson(`/api/telecom/interactions/${encodeURIComponent(id)}`, TelecomDossierSchema);
}

export function submitTelecomHitl(
  id: string,
  payload: {
    approved: boolean;
    reviewer: string;
    review_note: string;
    override_credit_usd?: string;
    idempotency_key: string;
    mode: ExecutionMode;
  },
) {
  return fetchJson(
    `/api/telecom/interactions/${encodeURIComponent(id)}/hitl`,
    TelecomHitlResponseSchema,
    { method: "POST", body: JSON.stringify(payload) },
  );
}

export const TelecomAuditListSchema = z.object({
  entries: z.array(
    z.object({
      id: z.number(),
      interaction_id: z.string().nullable().optional(),
      actor_type: z.string(),
      actor_id: z.string(),
      action: z.string(),
      risk_tier: z.string(),
      before: z.record(z.string(), z.unknown()).nullable(),
      after: z.record(z.string(), z.unknown()).nullable(),
      trace_id: z.string().nullable(),
      prev_hash: z.string().optional(),
      entry_hash: z.string(),
      created_at: z.string(),
    }),
  ),
  total: z.number(),
  recent_traces: z.array(
    z.object({
      interaction_id: z.string(),
      ticket_number: z.string(),
      trace: TraceRecordSchema.nullable(),
    }),
  ),
});
export type TelecomAuditList = z.infer<typeof TelecomAuditListSchema>;

export function fetchTelecomAuditLogs(params?: { interaction_id?: string; action?: string }) {
  const qs = new URLSearchParams();
  if (params?.interaction_id) qs.set("interaction_id", params.interaction_id);
  if (params?.action) qs.set("action", params.action);
  const query = qs.toString();
  return fetchJson(`/api/telecom/audit${query ? `?${query}` : ""}`, TelecomAuditListSchema);
}

export function verifyTelecomAuditChain() {
  return fetchJson("/api/telecom/audit/verify", AuditVerifyResponseSchema);
}

export const TokenomicsSummarySchema = z.object({
  pack_id: z.string(),
  total_runs: z.number(),
  total_input_tokens: z.number(),
  total_output_tokens: z.number(),
  total_cached_tokens: z.number(),
  cache_hit_savings_pct: z.number(),
  total_cost_usd: z.number(),
  avg_cost_per_run_usd: z.number(),
  projected_cost_per_1m_usd: z.number(),
  frontier_escalation_rate_pct: z.number(),
  avg_latency_ms: z.number(),
  daily_budget_usd: z.number(),
  spent_today_usd: z.number(),
  budget_remaining_usd: z.number(),
  budget_exceeded: z.boolean(),
});
export type TokenomicsSummary = z.infer<typeof TokenomicsSummarySchema>;

export function fetchPackTokenomics(packId: string) {
  return fetchJson(`/api/${encodeURIComponent(packId)}/tokenomics`, TokenomicsSummarySchema);
}

export function stopPackThread(packId: string, threadId: string) {
  return fetchJson(
    `/api/${encodeURIComponent(packId)}/threads/${encodeURIComponent(threadId)}/stop`,
    z.object({ pack_id: z.string(), thread_id: z.string(), status: z.string() }),
    { method: "POST" },
  );
}

export function fetchTelecomLatestBenchmark() {
  return fetchJson("/api/telecom/benchmarks/latest", BenchmarkReportSchema);
}

export function runTelecomBenchmark(payload: {
  mode: ExecutionMode;
  limit: number;
  include_rsi: boolean;
  export_to_portfolio: boolean;
}) {
  return fetchJson("/api/telecom/benchmarks/run", BenchmarkReportSchema, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function streamTelecomRun(
  id: string,
  options: { track: ModelTrack; mode: ExecutionMode },
  onEvent: (event: GraphStreamEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const url = `${API_BASE_URL}/api/telecom/interactions/${encodeURIComponent(id)}/stream?track=${options.track}&mode=${options.mode}`;
  const response = await fetch(url, {
    method: "GET",
    headers: { Accept: "text/event-stream" },
    signal,
    cache: "no-store",
  });
  if (!response.ok || !response.body) {
    throw new ApiError(response.status, `Stream failed (${response.status})`);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const chunks = buffer.split("\n\n");
      buffer = chunks.pop() ?? "";
      for (const chunk of chunks) {
        const dataLines = chunk
          .split("\n")
          .filter((line) => line.startsWith("data:"))
          .map((line) => line.slice(5).trim());
        if (dataLines.length === 0) continue;
        const parsed: unknown = JSON.parse(dataLines.join("\n"));
        onEvent(GraphStreamEventSchema.parse(parsed));
      }
    }
  } finally {
    reader.releaseLock();
  }
}
