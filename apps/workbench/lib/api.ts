import type { ZodType } from "zod";
import {
  AccountListResponseSchema,
  AuditListResponseSchema,
  AuditVerifyResponseSchema,
  BenchmarkReportSchema,
  CreateDisputeResponseSchema,
  DisputeDossierSchema,
  DisputeListResponseSchema,
  GraphStreamEventSchema,
  HealthResponseSchema,
  HITLDecisionResponseSchema,
  SummaryResponseSchema,
  type ExecutionMode,
  type GraphStreamEvent,
  type ModelTrack,
} from "@/lib/contracts";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_ADLC_API_URL ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function fetchJson<T>(
  path: string,
  schema: ZodType<T>,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = (await response.json()) as { detail?: unknown };
      if (typeof errBody.detail === "string") {
        detail = errBody.detail;
      }
    } catch {
      // Preserve generic HTTP status message when response body is non-JSON.
    }
    throw new ApiError(response.status, detail);
  }

  const raw: unknown = await response.json();
  return schema.parse(raw);
}

export function fetchHealth() {
  return fetchJson("/health", HealthResponseSchema);
}

export function fetchSummary() {
  return fetchJson("/api/banking/summary", SummaryResponseSchema);
}

export function fetchAccounts() {
  return fetchJson("/api/banking/accounts", AccountListResponseSchema);
}

export function fetchDisputes(params?: {
  status?: string;
  risk_tier?: string;
  search?: string;
}) {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.risk_tier) qs.set("risk_tier", params.risk_tier);
  if (params?.search) qs.set("search", params.search);
  const query = qs.toString();
  return fetchJson(
    `/api/banking/disputes${query ? `?${query}` : ""}`,
    DisputeListResponseSchema,
  );
}

export function createDispute(payload: {
  account_id: string;
  transaction_id: string | null;
  channel: "web_portal" | "phone_transcript" | "cfpb_portal";
  narrative: string;
  disputed_amount_usd: string;
  access_device_stolen: boolean;
}) {
  return fetchJson("/api/banking/disputes", CreateDisputeResponseSchema, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchDisputeDossier(disputeId: string) {
  return fetchJson(
    `/api/banking/disputes/${encodeURIComponent(disputeId)}`,
    DisputeDossierSchema,
  );
}

export function submitHitlDecision(
  disputeId: string,
  payload: {
    approved: boolean;
    reviewer: string;
    review_note: string;
    override_amount_usd?: string;
    idempotency_key: string;
    mode: ExecutionMode;
  },
) {
  return fetchJson(
    `/api/banking/disputes/${encodeURIComponent(disputeId)}/hitl`,
    HITLDecisionResponseSchema,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function fetchAuditLogs(params?: { dispute_id?: string; action?: string }) {
  const qs = new URLSearchParams();
  if (params?.dispute_id) qs.set("dispute_id", params.dispute_id);
  if (params?.action) qs.set("action", params.action);
  const query = qs.toString();
  return fetchJson(
    `/api/banking/audit${query ? `?${query}` : ""}`,
    AuditListResponseSchema,
  );
}

export function verifyAuditChain() {
  return fetchJson("/api/banking/audit/verify", AuditVerifyResponseSchema);
}

export function fetchLatestBenchmark() {
  return fetchJson("/api/banking/benchmarks/latest", BenchmarkReportSchema);
}

export function runBenchmark(payload: {
  mode: ExecutionMode;
  limit: number;
  include_rsi: boolean;
  export_to_portfolio: boolean;
}) {
  return fetchJson("/api/banking/benchmarks/run", BenchmarkReportSchema, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

async function consumeSseResponse(
  response: Response,
  onEvent: (event: GraphStreamEvent) => void,
): Promise<void> {
  if (!response.ok || !response.body) {
    throw new ApiError(response.status, `Stream connection failed (${response.status})`);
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

        const payloadText = dataLines.join("\n");
        const parsedJson: unknown = JSON.parse(payloadText);
        const event = GraphStreamEventSchema.parse(parsedJson);
        onEvent(event);
      }
    }
  } finally {
    reader.releaseLock();
  }
}

export async function streamDisputeInvestigation(
  disputeId: string,
  options: { track: ModelTrack; mode: ExecutionMode },
  onEvent: (event: GraphStreamEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const url = `${API_BASE_URL}/api/banking/disputes/${encodeURIComponent(disputeId)}/stream?track=${options.track}&mode=${options.mode}`;
  const response = await fetch(url, {
    method: "GET",
    headers: { Accept: "text/event-stream" },
    signal,
    cache: "no-store",
  });
  await consumeSseResponse(response, onEvent);
}

export async function streamResumeDisputeInvestigation(
  disputeId: string,
  options: { track: ModelTrack; mode: ExecutionMode },
  onEvent: (event: GraphStreamEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const url = `${API_BASE_URL}/api/banking/disputes/${encodeURIComponent(disputeId)}/resume?track=${options.track}&mode=${options.mode}`;
  const response = await fetch(url, {
    method: "POST",
    headers: { Accept: "text/event-stream" },
    signal,
    cache: "no-store",
  });
  await consumeSseResponse(response, onEvent);
}
