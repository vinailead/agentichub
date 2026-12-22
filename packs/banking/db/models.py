"""SQLAlchemy 2.0 relational models for the Banking Dispute Handler core banking system of record."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """Shared declarative metadata base for Alembic and ORM models."""


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email_masked: Mapped[str] = mapped_column(String(120), nullable=False)
    segment: Mapped[str] = mapped_column(String(24), nullable=False, default="retail")
    kyc_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    accounts: Mapped[list[Account]] = relationship(back_populates="customer")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    account_number_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    product_type: Mapped[str] = mapped_column(String(24), nullable=False)
    opened_at: Mapped[date] = mapped_column(Date, nullable=False)
    balance_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")

    customer: Mapped[Customer] = relationship(back_populates="accounts")
    transactions: Mapped[list[Transaction]] = relationship(back_populates="account")
    disputes: Mapped[list[DisputeCase]] = relationship(back_populates="account")
    provisional_credits: Mapped[list[ProvisionalCredit]] = relationship(back_populates="account")


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    merchant_name: Mapped[str] = mapped_column(String(160), nullable=False)
    channel: Mapped[str] = mapped_column(String(24), nullable=False)
    card_present: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_foreign: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_recurring: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="posted")

    account: Mapped[Account] = relationship(back_populates="transactions")


class DisputeCase(Base):
    __tablename__ = "dispute_cases"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    case_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    account_id: Mapped[str] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    transaction_id: Mapped[str | None] = mapped_column(
        ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False, default="web_portal")
    raw_narrative_redacted: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    risk_tier: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open", index=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    disputed_amount_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    access_device_stolen: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    discovered_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    statement_transmitted_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    statutory_liability_cap_usd: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    provisional_credit_due_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    final_resolution_due_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    producer_output_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    checker_verdict_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    consumer_notice_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    retrieved_clauses_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    statutory_calc_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_trace_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    thread_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    account: Mapped[Account] = relationship(back_populates="disputes")
    transaction: Mapped[Transaction | None] = relationship()
    provisional_credits: Mapped[list[ProvisionalCredit]] = relationship(back_populates="dispute")


class ProvisionalCredit(Base):
    __tablename__ = "provisional_credits"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    dispute_id: Mapped[str] = mapped_column(
        ForeignKey("dispute_cases.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    account_id: Mapped[str] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    ledger_entry_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    approved_by: Mapped[str] = mapped_column(String(80), nullable=False)
    review_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="posted")

    dispute: Mapped[DisputeCase] = relationship(back_populates="provisional_credits")
    account: Mapped[Account] = relationship(back_populates="provisional_credits")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dispute_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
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
