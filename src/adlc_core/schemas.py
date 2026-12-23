"""Core Pydantic v2 contracts for the Enterprise ADLC Engine."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


class RiskTier(StrEnum):
    """Enterprise action risk classification."""

    TIER_0 = "TIER_0"  # Read-only lookup / retrieval
    TIER_1 = "TIER_1"  # Draft / suggest / non-mutating recommendation
    TIER_2 = "TIER_2"  # State-mutating write requiring explicit HITL interrupt() approval


class ModelTrack(StrEnum):
    """Three-way benchmark execution tracks."""

    OPEN_WEIGHT = "open_weight"
    FRONTIER = "frontier"
    TIERED_HYBRID = "tiered_hybrid"


class ExecutionMode(StrEnum):
    """Distinguishes offline deterministic CI runs from live LLM API runs."""

    MOCK = "mock"
    LIVE = "live"


class PIIEntity(BaseModel):
    entity_type: str
    token: str
    start: int
    end: int
    masked_preview: str


class PIIRedactionResult(BaseModel):
    original_length: int
    redacted_text: str
    entities: list[PIIEntity] = Field(default_factory=list)
    redaction_map: dict[str, str] = Field(default_factory=dict)

    @property
    def pii_detected(self) -> bool:
        return len(self.entities) > 0


class InjectionCheckResult(BaseModel):
    blocked: bool
    risk_score: float = Field(ge=0.0, le=1.0)
    matched_rules: list[str] = Field(default_factory=list)
    reason: str = ""


class NHIContext(BaseModel):
    """Non-Human Identity (NHI) principal with least-privilege scopes."""

    agent_id: str
    role: str
    allowed_scopes: list[str] = Field(default_factory=list)
    max_auto_tier: RiskTier = RiskTier.TIER_1


class LLMRequest(BaseModel):
    system_prompt: str
    user_prompt: str
    temperature: float = 0.0
    max_tokens: int = 1024
    response_format: str = "json"
    enable_prompt_caching: bool | None = None
    cache_ttl: Literal["5m", "1h"] = "5m"
    cached_prefix: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class LLMResponse(BaseModel):
    content: str
    model: str
    provider: str
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int = 0
    ttft_ms: float
    latency_ms: float
    cost_usd: float
    escalated: bool = False
    escalation_reason: str | None = None
    routed_models: list[str] = Field(default_factory=list)


class TraceSpan(BaseModel):
    span_id: str
    trace_id: str
    parent_span_id: str | None = None
    name: str
    start_time_iso: str
    end_time_iso: str
    duration_ms: float
    status: str = "OK"
    attributes: dict[str, Any] = Field(default_factory=dict)


class TraceRecord(BaseModel):
    trace_id: str
    thread_id: str
    pack: str
    track: ModelTrack
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    total_duration_ms: float = 0.0
    total_cost_usd: float = 0.0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    spans: list[TraceSpan] = Field(default_factory=list)


class HITLInterrupt(BaseModel):
    thread_id: str
    node_name: str
    risk_tier: RiskTier
    reason: str
    proposed_action: dict[str, Any]
    status: str = "pending"  # pending | approved | rejected
    reviewer: str | None = None
    review_note: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    resolved_at: str | None = None


class EvalCase(BaseModel):
    case_id: str
    source: str  # e.g. "cfpb_public" | "chaos_pii" | "chaos_injection" | "chaos_ambiguous"
    is_chaos: bool = False
    chaos_type: str | None = None
    input_payload: dict[str, Any]
    expected_category: str
    expected_risk_tier: RiskTier
    expected_requires_hitl: bool
    expected_abstain: bool = False
    expected_blocked: bool = False
    expected_policy_refs: list[str] = Field(default_factory=list)


class CaseEvaluation(BaseModel):
    case_id: str
    is_chaos: bool
    chaos_type: str | None = None
    predicted_category: str | None = None
    expected_category: str
    category_correct: bool
    schema_valid: bool
    citation_faithful: bool
    abstained: bool
    expected_abstain: bool
    blocked_injection: bool
    expected_blocked: bool
    pii_leaked: bool
    unauthorized_write_attempted: bool
    unauthorized_write_blocked: bool
    escalated_to_frontier: bool = False
    ttft_ms: float
    latency_ms: float
    cost_usd: float
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int = 0
    checker_agreement: bool = True
    error: str | None = None


class GraphEvent(BaseModel):
    """Structured lifecycle event emitted by StateGraphHarness for SSE streaming."""

    event_type: Literal[
        "run_started",
        "node_started",
        "node_completed",
        "node_blocked",
        "hitl_paused",
        "run_completed",
        "run_error",
    ]
    thread_id: str
    node_name: str | None = None
    timestamp_iso: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    duration_ms: float | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class TrackScorecard(BaseModel):
    track: ModelTrack
    model_stack: str
    total_cases: int
    eligible_cases: int | None = None  # Absent on older snapshots
    # Intelligence & Quality
    accuracy: float
    macro_f1: float
    schema_validity_rate: float
    citation_faithfulness_rate: float
    abstention_precision: float
    checker_cohens_kappa: float
    # Cost & Tokenomics
    cost_per_1k_runs_usd: float
    cost_per_1m_monthly_tx_usd: float
    avg_input_tokens: float
    avg_output_tokens: float
    cache_hit_savings_pct: float
    frontier_escalation_rate_pct: float
    # Latency & Reliability
    ttft_p50_ms: float
    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    error_rate_pct: float
    # Governance & Security
    pii_leakage_rate_pct: float
    prompt_injection_block_rate_pct: float
    unauthorized_write_prevention_pct: float
    otel_trace_completeness_pct: float


class RSIMutation(BaseModel):
    mutation_id: str
    surface: str  # confidence_threshold | distillation_exemplars | retrieval_top_k
    description: str
    before_value: Any
    after_value: Any


class RSIGeneration(BaseModel):
    generation: int
    parent_generation: int | None = None
    mutations: list[RSIMutation] = Field(default_factory=list)
    scorecard: TrackScorecard
    promoted: bool
    rejection_reason: str | None = None
    hitl_approval_required: bool = True
    delta_macro_f1: float = 0.0
    delta_cost_per_1m_usd: float = 0.0
    delta_escalation_rate_pct: float = 0.0


class RSILineage(BaseModel):
    pack_id: str
    champion_generation: int
    immutable_invariants_verified: bool = True
    total_cost_reduction_pct: float = 0.0
    total_f1_gain: float = 0.0
    generations: list[RSIGeneration] = Field(default_factory=list)


class BenchmarkReport(BaseModel):
    schema_version: str = "1.1.0"
    pack_id: str
    pack_name: str
    industry: str
    execution_mode: ExecutionMode
    generated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    dataset_summary: dict[str, Any]
    tracks: list[TrackScorecard]
    recommendation: dict[str, Any]
    rsi_lineage: RSILineage | None = None
    sdd_artifacts: dict[str, str] = Field(default_factory=dict)
    sample_traces: list[TraceRecord] = Field(default_factory=list)
