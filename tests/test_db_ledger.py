"""Core banking DB seed idempotency and atomic Decimal provisional credit ledger tests."""

from decimal import Decimal

import pytest

from packs.banking.db import (
    Account,
    AuditLog,
    DisputeCase,
    ProvisionalCredit,
    create_db_engine,
    create_session_factory,
    init_db,
    post_provisional_credit,
    seed_banking_db,
    verify_audit_chain,
)


def _setup_seeded():
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    factory = create_session_factory(engine)
    with factory() as session, session.begin():
        counts = seed_banking_db(session)
    return engine, factory, counts


def test_seed_is_idempotent_and_populates_expected_counts() -> None:
    engine, factory, counts = _setup_seeded()
    assert counts["customers"] == 12
    assert counts["accounts"] == 15
    assert counts["transactions"] >= 80
    assert counts["disputes"] == 15

    with factory() as session, session.begin():
        second = seed_banking_db(session)
    assert second == {"customers": 0, "accounts": 0, "transactions": 0, "disputes": 0}
    engine.dispose()


def test_provisional_credit_atomic_decimal_and_idempotency() -> None:
    engine, factory, _ = _setup_seeded()

    with factory() as session:
        acct = session.get(Account, "ACCT-001")
        assert acct is not None
        start_balance = Decimal(acct.balance_usd)

    # First posting updates balance atomically and creates audit entry
    with factory() as session, session.begin():
        credit1, bal1, created1 = post_provisional_credit(
            session,
            dispute_id="DSP-2026-001",
            amount_usd=Decimal("430.00"),
            approved_by="officer_a",
            review_note="Approved minus $50 cap",
            idempotency_key="idem-test-001",
        )
    assert created1 is True
    assert bal1 == start_balance + Decimal("430.00")

    # Duplicate replay with same idempotency_key MUST NOT double-credit!
    with factory() as session, session.begin():
        credit2, bal2, created2 = post_provisional_credit(
            session,
            dispute_id="DSP-2026-001",
            amount_usd=Decimal("430.00"),
            approved_by="officer_a",
            review_note="Duplicate click",
            idempotency_key="idem-test-001",
        )
    assert created2 is False
    assert credit2.id == credit1.id
    assert bal2 == bal1

    with factory() as session:
        dispute = session.get(DisputeCase, "DSP-2026-001")
        assert dispute is not None and dispute.status == "approved_credited"
        all_credits = session.query(ProvisionalCredit).all()
        assert len(all_credits) == 1
        all_audits = session.query(AuditLog).all()
        assert len(all_audits) >= 2
        valid, _, err = verify_audit_chain(session)
        assert valid is True and err is None

    engine.dispose()


def test_provisional_credit_rejects_non_positive_amount() -> None:
    engine, factory, _ = _setup_seeded()
    with factory() as session, pytest.raises(ValueError, match="greater than"):
        post_provisional_credit(
            session,
            dispute_id="DSP-2026-001",
            amount_usd=Decimal("0.00"),
            approved_by="officer_a",
            review_note="Invalid",
            idempotency_key="idem-zero",
        )
    engine.dispose()
