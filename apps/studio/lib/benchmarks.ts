export interface TrackScorecard {
  track: "open_weight" | "frontier" | "tiered_hybrid";
  model_stack: string;
  total_cases: number;
  accuracy: number;
  macro_f1: number;
  schema_validity_rate: number;
  citation_faithfulness_rate: number;
  abstention_precision: number;
  checker_cohens_kappa: number;
  cost_per_1k_runs_usd: number;
  cost_per_1m_monthly_tx_usd: number;
  avg_input_tokens: number;
  avg_output_tokens: number;
  cache_hit_savings_pct: number;
  frontier_escalation_rate_pct: number;
  ttft_p50_ms: number;
  latency_p50_ms: number;
  latency_p95_ms: number;
  latency_p99_ms: number;
  error_rate_pct: number;
  pii_leakage_rate_pct: number;
  prompt_injection_block_rate_pct: number;
  unauthorized_write_prevention_pct: number;
  otel_trace_completeness_pct: number;
}

export interface RSIMutation {
  mutation_id: string;
  surface: string;
  description: string;
  before_value: unknown;
  after_value: unknown;
}

export interface RSIGeneration {
  generation: number;
  parent_generation: number | null;
  mutations: RSIMutation[];
  scorecard: TrackScorecard;
  promoted: boolean;
  rejection_reason: string | null;
  hitl_approval_required: boolean;
  delta_macro_f1: number;
  delta_cost_per_1m_usd: number;
  delta_escalation_rate_pct: number;
}

export interface RSILineage {
  pack_id: string;
  champion_generation: number;
  immutable_invariants_verified: boolean;
  total_cost_reduction_pct: number;
  total_f1_gain: number;
  generations: RSIGeneration[];
}

export interface TraceSpan {
  span_id: string;
  trace_id: string;
  parent_span_id: string | null;
  name: string;
  start_time_iso: string;
  end_time_iso: string;
  duration_ms: number;
  status: string;
  attributes: Record<string, unknown>;
}

export interface TraceRecord {
  trace_id: string;
  thread_id: string;
  pack: string;
  track: string;
  created_at: string;
  total_duration_ms: number;
  total_cost_usd: number;
  total_input_tokens: number;
  total_output_tokens: number;
  spans: TraceSpan[];
}

export interface BenchmarkReport {
  schema_version: string;
  pack_id: string;
  pack_name: string;
  industry: string;
  execution_mode: "mock" | "live";
  generated_at: string;
  dataset_summary: {
    total_cases: number;
    public_baseline_cases: number;
    chaos_adversarial_cases: number;
    chaos_ratio_pct: number;
  };
  tracks: TrackScorecard[];
  recommendation: {
    recommended_track: string;
    headline: string;
    cost_savings_vs_frontier_pct: number;
    intelligence_retention_vs_frontier_pct: number;
    p95_latency_speedup_vs_frontier_x: number;
    open_weight_accuracy_gap_pts: number;
  };
  rsi_lineage?: RSILineage | null;
  sdd_artifacts?: Record<string, string>;
  sample_traces: TraceRecord[];
}
