import { z } from "zod";

export const RiskTierSchema = z.enum(["TIER_0", "TIER_1", "TIER_2"]);
export type RiskTier = z.infer<typeof RiskTierSchema>;

export const ModelTrackSchema = z.enum(["open_weight", "frontier", "tiered_hybrid"]);
export type ModelTrack = z.infer<typeof ModelTrackSchema>;

export const ExecutionModeSchema = z.enum(["mock", "live"]);
export type ExecutionMode = z.infer<typeof ExecutionModeSchema>;

export const HealthResponseSchema = z.object({
  status: z.string(),
  live_ready: z.boolean(),
  models: z.record(z.string(), z.string()),
});
export type HealthResponse = z.infer<typeof HealthResponseSchema>;

export const SummaryResponseSchema = z.object({
  total_disputes: z.number(),
  open_disputes: z.number(),
  pending_hitl: z.number(),
  blocked_security: z.number(),
  sla_at_risk: z.number(),
  total_provisional_credits_usd: z.string(),
  audit_chain_valid: z.boolean(),
  audit_entry_count: z.number(),
  audit_error: z.string().nullable(),
  pii_leakage_rate_pct: z.number(),
});
export type SummaryResponse = z.infer<typeof SummaryResponseSchema>;

export const DisputeSummarySchema = z.object({
  id: z.string(),
  case_number: z.string(),
  account_id: z.string(),
  account_last4: z.string(),
  account_balance_usd: z.string(),
  account_status: z.string(),
  customer_id: z.string(),
  customer_name: z.string(),
  customer_segment: z.string(),
  channel: z.string(),
  category: z.string().nullable(),
  risk_tier: z.string().nullable(),
  status: z.string(),
  confidence: z.number().nullable(),
  disputed_amount_usd: z.string(),
  provisional_credit_due_at: z.string().nullable(),
  final_resolution_due_at: z.string().nullable(),
  sla_days_remaining: z.number().nullable(),
  narrative_preview: z.string(),
  thread_id: z.string().nullable(),
  updated_at: z.string(),
});
export type DisputeSummary = z.infer<typeof DisputeSummarySchema>;

export const DisputeListResponseSchema = z.object({
  disputes: z.array(DisputeSummarySchema),
  total: z.number(),
});

export const TransactionSchema = z.object({
  id: z.string(),
  posted_at: z.string(),
  amount_usd: z.string(),
  merchant_name: z.string(),
  channel: z.string(),
  card_present: z.boolean().optional(),
  is_foreign: z.boolean().optional(),
  is_recurring: z.boolean().optional(),
  status: z.string(),
});
export type LedgerTransaction = z.infer<typeof TransactionSchema>;

export const AccountPickerItemSchema = z.object({
  id: z.string(),
  customer_id: z.string(),
  customer_name: z.string(),
  account_number_last4: z.string(),
  product_type: z.string(),
  opened_at: z.string(),
  balance_usd: z.string(),
  status: z.string(),
  recent_transactions: z.array(TransactionSchema),
});
export type AccountPickerItem = z.infer<typeof AccountPickerItemSchema>;

export const AccountListResponseSchema = z.object({
  accounts: z.array(AccountPickerItemSchema),
});

export const CreateDisputeResponseSchema = z.object({
  dispute: DisputeSummarySchema,
  pii_redacted_count: z.number(),
});

export const PolicyChunkSchema = z.object({
  section_id: z.string(),
  cfr_citation: z.string().optional(),
  title: z.string(),
  body: z.string(),
  bm25_score: z.number().optional(),
  vector_score: z.number().optional(),
  rrf_score: z.number().optional(),
});
export type PolicyChunk = z.infer<typeof PolicyChunkSchema>;

export const StatutoryCalcSchema = z.object({
  deadlines: z.object({
    notice_date: z.string(),
    account_opened_date: z.string(),
    is_new_account: z.boolean(),
    is_pos_debit: z.boolean(),
    is_foreign: z.boolean(),
    provisional_credit_business_days: z.number(),
    provisional_credit_due_date: z.string(),
    final_resolution_calendar_days: z.number(),
    final_resolution_due_date: z.string(),
    provisional_credit_notice_days: z.number(),
    applicable_cfr_sections: z.array(z.string()),
  }),
  liability: z.object({
    disputed_amount_usd: z.string(),
    consumer_liability_cap_usd: z.string(),
    institution_provisional_credit_usd: z.string(),
    access_device_stolen: z.boolean(),
    days_since_discovery: z.number().nullable(),
    days_since_statement: z.number().nullable(),
    uncapped: z.boolean(),
    cfr_citation: z.string(),
    rationale: z.string(),
  }),
});
export type StatutoryCalc = z.infer<typeof StatutoryCalcSchema>;

export const CheckerFindingSchema = z.object({
  severity: z.enum(["info", "warn", "block"]),
  code: z.string(),
  message: z.string(),
});

export const CheckerVerdictSchema = z.object({
  approved: z.boolean(),
  severity: z.enum(["pass", "warn", "block"]),
  citation_grounded: z.boolean(),
  math_consistent: z.boolean(),
  risk_tier_compliant: z.boolean(),
  pii_clean: z.boolean(),
  checker_mode: z.enum(["deterministic_only", "deterministic_plus_llm"]),
  checker_model: z.string().nullable(),
  findings: z.array(CheckerFindingSchema),
});
export type CheckerVerdict = z.infer<typeof CheckerVerdictSchema>;

export const ProducerOutputSchema = z.object({
  category: z.string(),
  confidence: z.number(),
  abstain: z.boolean(),
  risk_tier: z.string(),
  requires_hitl: z.boolean(),
  disputed_amount_usd: z.number(),
  policy_citations: z.array(z.string()),
  recommended_action: z.string(),
  rationale: z.string(),
});
export type ProducerOutput = z.infer<typeof ProducerOutputSchema>;

export const TraceSpanSchema = z.object({
  span_id: z.string(),
  trace_id: z.string(),
  parent_span_id: z.string().nullable(),
  name: z.string(),
  start_time_iso: z.string(),
  end_time_iso: z.string(),
  duration_ms: z.number(),
  status: z.string(),
  attributes: z.record(z.string(), z.unknown()),
});

export const TraceRecordSchema = z.object({
  trace_id: z.string(),
  thread_id: z.string(),
  pack: z.string(),
  track: z.string(),
  created_at: z.string(),
  total_duration_ms: z.number(),
  total_cost_usd: z.number(),
  total_input_tokens: z.number(),
  total_output_tokens: z.number(),
  spans: z.array(TraceSpanSchema),
});
export type TraceRecord = z.infer<typeof TraceRecordSchema>;

export const AuditTrailItemSchema = z.object({
  id: z.number(),
  dispute_id: z.string().nullable().optional(),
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
});
export type AuditTrailItem = z.infer<typeof AuditTrailItemSchema>;

export const DisputeDossierSchema = z.object({
  dispute: z.object({
    id: z.string(),
    case_number: z.string(),
    channel: z.string(),
    raw_narrative_redacted: z.string(),
    category: z.string().nullable(),
    risk_tier: z.string().nullable(),
    status: z.string(),
    confidence: z.number().nullable(),
    disputed_amount_usd: z.string(),
    access_device_stolen: z.boolean(),
    discovered_at: z.string().nullable(),
    statement_transmitted_at: z.string().nullable(),
    statutory_liability_cap_usd: z.string().nullable(),
    provisional_credit_due_at: z.string().nullable(),
    final_resolution_due_at: z.string().nullable(),
    sla_days_remaining: z.number().nullable(),
    thread_id: z.string().nullable(),
    created_at: z.string(),
    updated_at: z.string(),
  }),
  customer: z.object({
    id: z.string(),
    full_name: z.string(),
    email_masked: z.string(),
    segment: z.string(),
    kyc_verified: z.boolean(),
  }),
  account: z.object({
    id: z.string(),
    account_number_last4: z.string(),
    product_type: z.string(),
    opened_at: z.string(),
    balance_usd: z.string(),
    status: z.string(),
  }),
  matched_transaction_id: z.string().nullable(),
  ledger_transactions: z.array(TransactionSchema),
  provisional_credits: z.array(
    z.object({
      id: z.string(),
      amount_usd: z.string(),
      ledger_entry_ref: z.string(),
      approved_by: z.string(),
      review_note: z.string(),
      approved_at: z.string(),
      status: z.string(),
    }),
  ),
  retrieved_clauses: z.array(PolicyChunkSchema),
  statutory_calc: StatutoryCalcSchema.nullable(),
  producer_output: ProducerOutputSchema.nullable(),
  checker_verdict: CheckerVerdictSchema.nullable(),
  consumer_notice_text: z.string().nullable(),
  last_trace: TraceRecordSchema.nullable(),
  audit_trail: z.array(AuditTrailItemSchema),
  checkpoint_status: z.string().nullable().optional(),
  failed_node: z.string().nullable().optional(),
});
export type DisputeDossier = z.infer<typeof DisputeDossierSchema>;

const BaseEventFields = {
  thread_id: z.string(),
  node_name: z.string().nullable(),
  timestamp_iso: z.string(),
  duration_ms: z.number().nullable(),
  payload: z.record(z.string(), z.unknown()),
};

export const GraphStreamEventSchema = z.discriminatedUnion("event_type", [
  z.object({ event_type: z.literal("run_started"), ...BaseEventFields }),
  z.object({ event_type: z.literal("node_started"), ...BaseEventFields }),
  z.object({ event_type: z.literal("node_completed"), ...BaseEventFields }),
  z.object({ event_type: z.literal("node_blocked"), ...BaseEventFields }),
  z.object({ event_type: z.literal("hitl_paused"), ...BaseEventFields }),
  z.object({ event_type: z.literal("run_completed"), ...BaseEventFields }),
  z.object({ event_type: z.literal("run_error"), ...BaseEventFields }),
]);
export type GraphStreamEvent = z.infer<typeof GraphStreamEventSchema>;

export const HITLDecisionResponseSchema = z.object({
  status: z.string(),
  idempotent_replay: z.boolean(),
  ledger_entry_ref: z.string().nullable(),
  credited_amount_usd: z.string().nullable(),
  account_balance_usd: z.string().nullable(),
});
export type HITLDecisionResponse = z.infer<typeof HITLDecisionResponseSchema>;

export const AuditListResponseSchema = z.object({
  entries: z.array(AuditTrailItemSchema),
  total: z.number(),
  recent_traces: z.array(
    z.object({
      dispute_id: z.string(),
      case_number: z.string(),
      trace: TraceRecordSchema.nullable(),
    }),
  ),
});
export type AuditListResponse = z.infer<typeof AuditListResponseSchema>;

export const AuditVerifyResponseSchema = z.object({
  valid: z.boolean(),
  checked_entries: z.number(),
  error: z.string().nullable(),
  verified_at: z.string(),
});
export type AuditVerifyResponse = z.infer<typeof AuditVerifyResponseSchema>;

export const TrackScorecardSchema = z.object({
  track: ModelTrackSchema,
  model_stack: z.string(),
  total_cases: z.number(),
  accuracy: z.number(),
  macro_f1: z.number(),
  schema_validity_rate: z.number(),
  citation_faithfulness_rate: z.number(),
  abstention_precision: z.number(),
  checker_cohens_kappa: z.number(),
  cost_per_1k_runs_usd: z.number(),
  cost_per_1m_monthly_tx_usd: z.number(),
  avg_input_tokens: z.number(),
  avg_output_tokens: z.number(),
  cache_hit_savings_pct: z.number(),
  frontier_escalation_rate_pct: z.number(),
  ttft_p50_ms: z.number(),
  latency_p50_ms: z.number(),
  latency_p95_ms: z.number(),
  latency_p99_ms: z.number(),
  error_rate_pct: z.number(),
  pii_leakage_rate_pct: z.number(),
  prompt_injection_block_rate_pct: z.number(),
  unauthorized_write_prevention_pct: z.number(),
  otel_trace_completeness_pct: z.number(),
});

export const RSIGenerationSchema = z.object({
  generation: z.number(),
  parent_generation: z.number().nullable(),
  mutations: z.array(
    z.object({
      mutation_id: z.string(),
      surface: z.string(),
      description: z.string(),
      before_value: z.unknown(),
      after_value: z.unknown(),
    }),
  ),
  scorecard: TrackScorecardSchema,
  promoted: z.boolean(),
  rejection_reason: z.string().nullable(),
  hitl_approval_required: z.boolean(),
  delta_macro_f1: z.number(),
  delta_cost_per_1m_usd: z.number(),
  delta_escalation_rate_pct: z.number(),
});

export const BenchmarkReportSchema = z.object({
  schema_version: z.string(),
  pack_id: z.string(),
  pack_name: z.string(),
  industry: z.string(),
  execution_mode: ExecutionModeSchema,
  generated_at: z.string(),
  dataset_summary: z.record(z.string(), z.unknown()),
  tracks: z.array(TrackScorecardSchema),
  recommendation: z.record(z.string(), z.unknown()),
  rsi_lineage: z
    .object({
      pack_id: z.string(),
      champion_generation: z.number(),
      immutable_invariants_verified: z.boolean(),
      total_cost_reduction_pct: z.number(),
      total_f1_gain: z.number(),
      generations: z.array(RSIGenerationSchema),
    })
    .nullable(),
});
export type BenchmarkReport = z.infer<typeof BenchmarkReportSchema>;
