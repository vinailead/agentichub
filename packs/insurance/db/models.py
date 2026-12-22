"""SQLAlchemy 2.0 relational models for the Insurance FNOL & Claims Coverage system of record."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(UTC)


class InsuranceBase(DeclarativeBase):
    """Shared declarative base for Insurance tables (isolated from Banking and Telecom)."""


class InsurancePolicyholder(InsuranceBase):
    __tablename__ = "insurance_policyholders"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    policy_number: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    line_of_business: Mapped[str] = mapped_column(String(32), nullable=False, default="auto")
    deductible_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    policy_limit_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    days_since_inception: Mapped[int] = mapped_column(Integer, nullable=False, default=365)
    prior_claims_12m: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    region: Mapped[str] = mapped_column(String(64), nullable=False, default="Chicago")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    claims: Mapped[list[InsuranceClaim]] = relationship(back_populates="policyholder")


class InsuranceClaim(InsuranceBase):
    __tablename__ = "insurance_claims"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    claim_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    policyholder_id: Mapped[str] = mapped_column(
        ForeignKey("insurance_policyholders.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False, default="web_portal")
    line_of_business: Mapped[str] = mapped_column(String(32), nullable=False, default="auto")
    narrative_redacted: Mapped[str] = mapped_column(Text, nullable=False)
    police_report_filed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    estimated_loss_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    deductible_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("500.00")
    )
    recommended_payout_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    coverage_status: Mapped[str | None] = mapped_column(String(32), nullable=True)

    siu_fraud_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    siu_fraud_band: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)

    category: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    risk_tier: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open", index=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    deterministic_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    retrieved_clauses_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    producer_output_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    checker_verdict_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_trace_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    thread_id: Mapped[str | None] = mapped_column(String(96), nullable=True, index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    policyholder: Mapped[InsurancePolicyholder] = relationship(back_populates="claims")
    payouts: Mapped[list[InsurancePayout]] = relationship(back_populates="claim")


class InsurancePayout(InsuranceBase):
    __tablename__ = "insurance_payout_ledger"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    claim_id: Mapped[str] = mapped_column(
        ForeignKey("insurance_claims.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    policyholder_id: Mapped[str] = mapped_column(
        ForeignKey("insurance_policyholders.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    ledger_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    approved_by: Mapped[str] = mapped_column(String(80), nullable=False)
    review_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="disbursed")
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    claim: Mapped[InsuranceClaim] = relationship(back_populates="payouts")


class InsuranceAuditLog(InsuranceBase):
    __tablename__ = "insurance_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    actor_type: Mapped[str] = mapped_column(String(16), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(80), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    risk_tier: Mapped[str] = mapped_column(String(16), nullable=False)
    before_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    after_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
