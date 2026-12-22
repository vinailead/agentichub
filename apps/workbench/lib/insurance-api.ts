export interface InsurancePolicyholder {
  id: string;
  full_name: string;
  policy_number: string;
  line_of_business: string;
  deductible_usd: number;
  policy_limit_usd: number;
  days_since_inception: number;
  prior_claims_12m: number;
  region: string;
}

export interface InsuranceClaim {
  id: string;
  claim_number: string;
  policyholder_id: string;
  policy_number: string;
  policyholder_name: string;
  channel: string;
  line_of_business: string;
  narrative_redacted: string;
  police_report_filed: boolean;
  estimated_loss_usd: number;
  deductible_usd: number;
  recommended_payout_usd: number;
  coverage_status: string | null;
  siu_fraud_score: number | null;
  siu_fraud_band: string | null;
  category: string | null;
  risk_tier: string | null;
  status: string;
  confidence: number | null;
  thread_id: string | null;
  created_at: string;
  updated_at: string;
  policyholder?: InsurancePolicyholder | null;
  deterministic_bundle?: Record<string, unknown> | null;
  retrieved_clauses?: Array<{ section_id: string; title: string; body: string; score: number }>;
  producer_output?: Record<string, unknown> | null;
  checker_verdict?: Record<string, unknown> | null;
  last_trace?: { trace_id: string; total_duration_ms: number; spans: Array<Record<string, unknown>> } | null;
  payouts?: Array<{
    id: string;
    amount_usd: number;
    ledger_ref: string;
    idempotency_key: string;
    approved_by: string;
    status: string;
    review_note: string;
    approved_at: string;
  }>;
}

export interface InsuranceAuditResponse {
  logs: Array<{
    id: number;
    claim_id: string | null;
    actor_type: string;
    actor_id: string;
    action: string;
    risk_tier: string;
    trace_id: string | null;
    prev_hash: string;
    entry_hash: string;
    created_at: string;
  }>;
  payouts: Array<{
    id: string;
    claim_id: string;
    amount_usd: number;
    ledger_ref: string;
    idempotency_key: string;
    approved_by: string;
    status: string;
    approved_at: string;
  }>;
}

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function fetchInsuranceClaims(): Promise<InsuranceClaim[]> {
  const res = await fetch(`${API_BASE}/api/insurance/claims`, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as { claims: InsuranceClaim[] };
  return data.claims;
}

export async function fetchInsuranceClaim(id: string): Promise<InsuranceClaim> {
  const res = await fetch(`${API_BASE}/api/insurance/claims/${encodeURIComponent(id)}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as { claim: InsuranceClaim };
  return data.claim;
}

export async function resolveInsuranceHitl(
  claimId: string,
  payload: { approved: boolean; reviewer: string; review_note: string },
): Promise<{ status: string; replayed: boolean; payout: Record<string, unknown> | null }> {
  const res = await fetch(`${API_BASE}/api/insurance/claims/${encodeURIComponent(claimId)}/hitl`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as { status: string; replayed: boolean; payout: Record<string, unknown> | null };
}

export async function stopInsuranceThread(threadId: string): Promise<{ status: string }> {
  const res = await fetch(`${API_BASE}/api/insurance/threads/${encodeURIComponent(threadId)}/stop`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as { status: string };
}

export async function fetchInsuranceAudit(): Promise<InsuranceAuditResponse> {
  const res = await fetch(`${API_BASE}/api/insurance/audit`, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as InsuranceAuditResponse;
}

export async function verifyInsuranceAuditChain(): Promise<{
  valid: boolean;
  total_entries: number;
  head_hash?: string;
}> {
  const res = await fetch(`${API_BASE}/api/insurance/audit/verify`, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as { valid: boolean; total_entries: number; head_hash?: string };
}

export async function fetchInsuranceTokenomics(): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE}/api/insurance/tokenomics`, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as Record<string, unknown>;
}

export async function runInsuranceBenchmark(
  mode: "mock" | "live" = "mock",
  limit = 20,
): Promise<{ report: Record<string, unknown> }> {
  const res = await fetch(`${API_BASE}/api/insurance/benchmarks/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mode, limit }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as { report: Record<string, unknown> };
}

export function streamInsuranceClaimRun(
  claimId: string,
  track: string,
  mode: string,
  onEvent: (event: string, data: Record<string, unknown>) => void,
  signal?: AbortSignal,
): Promise<void> {
  return fetch(`${API_BASE}/api/insurance/claims/${encodeURIComponent(claimId)}/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ track, mode }),
    ...(signal ? { signal } : {}),
  }).then(async (res) => {
    if (!res.ok || !res.body) throw new Error(`SSE failed: HTTP ${res.status}`);
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split("\n\n");
      buffer = frames.pop() ?? "";
      for (const frame of frames) {
        let event = "message";
        let dataLine = "";
        for (const line of frame.split("\n")) {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) dataLine += line.slice(5).trim();
        }
        if (dataLine) {
          onEvent(event, JSON.parse(dataLine) as Record<string, unknown>);
        }
      }
    }
  });
}
