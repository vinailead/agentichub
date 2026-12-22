import { describe, expect, it } from "vitest";
import {
  GraphStreamEventSchema,
  HITLDecisionResponseSchema,
  SummaryResponseSchema,
} from "@/lib/contracts";

describe("API and SSE Zod contracts", () => {
  it("parses valid GraphStreamEvent discriminated union frames", () => {
    const parsed = GraphStreamEventSchema.parse({
      event_type: "node_completed",
      thread_id: "banking-DSP-1",
      node_name: "security_gateway",
      timestamp_iso: "2026-12-19T10:00:00Z",
      duration_ms: 4.2,
      payload: { pii_entity_count: 2, blocked: false },
    });
    expect(parsed.event_type).toBe("node_completed");
    expect(parsed.duration_ms).toBe(4.2);
  });

  it("rejects unknown SSE event types strictly", () => {
    const res = GraphStreamEventSchema.safeParse({
      event_type: "unknown_event",
      thread_id: "t1",
      node_name: null,
      timestamp_iso: "2026-12-19T10:00:00Z",
      duration_ms: null,
      payload: {},
    });
    expect(res.success).toBe(false);
  });

  it("validates summary and HITL decision payloads", () => {
    const summary = SummaryResponseSchema.parse({
      total_disputes: 15,
      open_disputes: 12,
      pending_hitl: 3,
      blocked_security: 1,
      sla_at_risk: 2,
      total_provisional_credits_usd: "480.00",
      audit_chain_valid: true,
      audit_entry_count: 42,
      audit_error: null,
      pii_leakage_rate_pct: 0.0,
    });
    expect(summary.audit_chain_valid).toBe(true);

    const hitl = HITLDecisionResponseSchema.parse({
      status: "approved_credited",
      idempotent_replay: false,
      ledger_entry_ref: "PROV-ABC123",
      credited_amount_usd: "430.00",
      account_balance_usd: "6850.50",
    });
    expect(hitl.ledger_entry_ref).toBe("PROV-ABC123");
  });
});
