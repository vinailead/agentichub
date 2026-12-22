"""Deterministic Regulation E (12 CFR §1005.6 / §1005.11) statutory calculation tests."""

from datetime import date
from decimal import Decimal

import pytest

from packs.banking.statutory import (
    add_business_days,
    calculate_consumer_liability,
    calculate_reg_e_deadlines,
    us_federal_holidays,
)


def test_federal_holidays_observed_rules() -> None:
    holidays_2026 = us_federal_holidays(2026)
    assert len(holidays_2026) == 11
    # July 4, 2026 is a Saturday -> observed Friday July 3, 2026
    assert date(2026, 7, 3) in holidays_2026
    # Juneteenth 2026 is Friday June 19
    assert date(2026, 6, 19) in holidays_2026
    # Thanksgiving 2026 is Thursday November 26
    assert date(2026, 11, 26) in holidays_2026
    # Christmas 2026 is Friday December 25
    assert date(2026, 12, 25) in holidays_2026


def test_add_business_days_skips_weekends_and_holidays() -> None:
    # Thursday before July 4th (observed Fri July 3, 2026) -> 1 business day is Monday July 6
    assert add_business_days(date(2026, 7, 2), 1) == date(2026, 7, 6)
    with pytest.raises(ValueError, match="non-negative"):
        add_business_days(date(2026, 7, 2), -1)


def test_reg_e_deadlines_standard_vs_new_account_vs_pos_foreign() -> None:
    # Standard ACH on mature account -> 10 business days / 45 calendar days
    std = calculate_reg_e_deadlines(
        notice_date=date(2026, 3, 2),
        account_opened_date=date(2025, 1, 1),
        is_pos_debit=False,
        is_foreign=False,
    )
    assert std.is_new_account is False
    assert std.provisional_credit_business_days == 10
    assert std.final_resolution_calendar_days == 45
    assert std.provisional_credit_due_date == date(2026, 3, 16)
    assert std.final_resolution_due_date == date(2026, 4, 16)

    # New account boundary: day 30 is STILL new account -> 20 bd / 90 cd
    new_30 = calculate_reg_e_deadlines(
        notice_date=date(2026, 3, 31),
        account_opened_date=date(2026, 3, 1),
    )
    assert new_30.is_new_account is True
    assert new_30.provisional_credit_business_days == 20
    assert new_30.final_resolution_calendar_days == 90

    # Day 31 is mature account -> 10 bd / 45 cd
    mature_31 = calculate_reg_e_deadlines(
        notice_date=date(2026, 4, 1),
        account_opened_date=date(2026, 3, 1),
    )
    assert mature_31.is_new_account is False
    assert mature_31.provisional_credit_business_days == 10
    assert mature_31.final_resolution_calendar_days == 45

    # POS debit or foreign on mature account -> 10 bd / 90 cd
    pos = calculate_reg_e_deadlines(
        notice_date=date(2026, 3, 2),
        account_opened_date=date(2025, 1, 1),
        is_pos_debit=True,
    )
    assert pos.provisional_credit_business_days == 10
    assert pos.final_resolution_calendar_days == 90


def test_consumer_liability_tiers_and_boundaries() -> None:
    # Non-stolen access device within 60 days -> $0.00
    ach = calculate_consumer_liability(
        disputed_amount_usd=Decimal("1850.00"),
        access_device_stolen=False,
        days_since_discovery=1,
        days_since_statement=15,
    )
    assert ach.consumer_liability_cap_usd == Decimal("0.00")
    assert ach.institution_provisional_credit_usd == Decimal("1850.00")
    assert ach.uncapped is False

    # Stolen device reported on day 2 -> $50.00 cap
    day2 = calculate_consumer_liability(
        disputed_amount_usd=Decimal("480.00"),
        access_device_stolen=True,
        days_since_discovery=2,
        days_since_statement=10,
    )
    assert day2.consumer_liability_cap_usd == Decimal("50.00")
    assert day2.institution_provisional_credit_usd == Decimal("430.00")

    # Stolen device under $50 -> capped at disputed amount
    small = calculate_consumer_liability(
        disputed_amount_usd=Decimal("32.50"),
        access_device_stolen=True,
        days_since_discovery=1,
        days_since_statement=5,
    )
    assert small.consumer_liability_cap_usd == Decimal("32.50")
    assert small.institution_provisional_credit_usd == Decimal("0.00")

    # Stolen device reported on day 3 within 60 days -> $500.00 cap
    day3 = calculate_consumer_liability(
        disputed_amount_usd=Decimal("900.00"),
        access_device_stolen=True,
        days_since_discovery=3,
        days_since_statement=60,
    )
    assert day3.consumer_liability_cap_usd == Decimal("500.00")
    assert day3.institution_provisional_credit_usd == Decimal("400.00")

    # Reported on day 61 after statement -> uncapped
    day61 = calculate_consumer_liability(
        disputed_amount_usd=Decimal("900.00"),
        access_device_stolen=True,
        days_since_discovery=1,
        days_since_statement=61,
    )
    assert day61.uncapped is True
    assert day61.consumer_liability_cap_usd == Decimal("900.00")
    assert day61.institution_provisional_credit_usd == Decimal("0.00")

    # Negative inputs rejected
    with pytest.raises(ValueError, match="non-negative"):
        calculate_consumer_liability(Decimal("-10.00"), False, 0, 0)
