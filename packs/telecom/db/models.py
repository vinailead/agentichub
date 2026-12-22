"""SQLAlchemy 2.0 relational models for the Telecom Contact-Center QA & Churn system of record."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(UTC)


class TelecomBase(DeclarativeBase):
    """Shared declarative base for Telecom tables (isolated from Banking metadata)."""


class TelecomSubscriber(TelecomBase):
    __tablename__ = "telecom_subscribers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    account_masked: Mapped[str] = mapped_column(String(32), nullable=False)
    plan_name: Mapped[str] = mapped_column(String(64), nullable=False)
    contract_type: Mapped[str] = mapped_column(String(24), nullable=False, default="month_to_month")
    tenure_months: Mapped[int] = mapped_column(Integer, nullable=False, default=12)
    monthly_charges_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    open_tickets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    outage_count_30d: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    region: Mapped[str] = mapped_column(String(64), nullable=False, default="Austin")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    interactions: Mapped[list[TelecomInteraction]] = relationship(back_populates="subscriber")


class TelecomInteraction(TelecomBase):
    __tablename__ = "telecom_interactions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    ticket_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    subscriber_id: Mapped[str] = mapped_column(
        ForeignKey("telecom_subscribers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False, default="voice_transcript")
    agent_id: Mapped[str] = mapped_column(String(64), nullable=False, default="rep-alex")
    transcript_redacted: Mapped[str] = mapped_column(Text, nullable=False)
    cpni_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    qa_signals_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    qa_overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    qa_coaching_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    qa_rubric_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    churn_risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    churn_risk_band: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)
    churn_risk_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    root_cause_code: Mapped[str | None] = mapped_column(String(48), nullable=True, index=True)

    category: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    risk_tier: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open", index=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    proposed_credit_usd: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00")
    )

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

    subscriber: Mapped[TelecomSubscriber] = relationship(back_populates="interactions")
    credits: Mapped[list[TelecomRetentionCredit]] = relationship(back_populates="interaction")


class TelecomRetentionCredit(TelecomBase):
    __tablename__ = "telecom_retention_credits"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    interaction_id: Mapped[str] = mapped_column(
        ForeignKey("telecom_interactions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subscriber_id: Mapped[str] = mapped_column(
        ForeignKey("telecom_subscribers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    ledger_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    approved_by: Mapped[str] = mapped_column(String(80), nullable=False)
    review_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="posted")
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    interaction: Mapped[TelecomInteraction] = relationship(back_populates="credits")


class TelecomAuditLog(TelecomBase):
    __tablename__ = "telecom_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    interaction_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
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
