"""Deterministic Regulation E (12 CFR Part 1005) statutory deadlines and liability calculator.

All financial amounts use Decimal and all business-day calculations use observed US Federal Reserve
bank holidays. Never delegate statutory math to an LLM.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from functools import cache

from pydantic import BaseModel, Field


def _nth_weekday_of_month(year: int, month: int, weekday: int, n: int) -> date:
    """Returns the nth (1-indexed) occurrence of weekday (0=Mon..6=Sun) in (year, month)."""
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + (n - 1) * 7)


def _last_weekday_of_month(year: int, month: int, weekday: int) -> date:
    last_day = (
        date(year + 1, 1, 1) - timedelta(days=1)
        if month == 12
        else date(year, month + 1, 1) - timedelta(days=1)
    )
    offset = (last_day.weekday() - weekday) % 7
    return last_day - timedelta(days=offset)


def _observed(holiday: date) -> date:
    """Federal Reserve observed date rule: Sat -> Fri, Sun -> Mon."""
    if holiday.weekday() == 5:
        return holiday - timedelta(days=1)
    if holiday.weekday() == 6:
        return holiday + timedelta(days=1)
    return holiday


@cache
def us_federal_holidays(year: int) -> frozenset[date]:
    """Returns the 11 observed US Federal Reserve bank holidays for the given calendar year."""
    holidays = {
        _observed(date(year, 1, 1)),  # New Year's Day
        _nth_weekday_of_month(year, 1, 0, 3),  # Martin Luther King Jr. Day
        _nth_weekday_of_month(year, 2, 0, 3),  # Presidents' Day
        _last_weekday_of_month(year, 5, 0),  # Memorial Day
        _observed(date(year, 6, 19)),  # Juneteenth
        _observed(date(year, 7, 4)),  # Independence Day
        _nth_weekday_of_month(year, 9, 0, 1),  # Labor Day
        _nth_weekday_of_month(year, 10, 0, 2),  # Columbus / Indigenous Peoples' Day
        _observed(date(year, 11, 11)),  # Veterans Day
        _nth_weekday_of_month(year, 11, 3, 4),  # Thanksgiving Day
        _observed(date(year, 12, 25)),  # Christmas Day
    }
    # If next year's New Year's Day falls on Saturday, it is observed on Dec 31 of `year`
    next_new_year = date(year + 1, 1, 1)
    if next_new_year.weekday() == 5:
        holidays.add(date(year, 12, 31))
    return frozenset(holidays)


def is_business_day(day: date) -> bool:
    if day.weekday() >= 5:
        return False
    return day not in us_federal_holidays(day.year)


def add_business_days(start_date: date, days: int) -> date:
    if days < 0:
        raise ValueError("days must be non-negative")
    current = start_date
    added = 0
    while added < days:
        current += timedelta(days=1)
        if is_business_day(current):
            added += 1
    return current


class RegEDeadlineResult(BaseModel):
    notice_date: date
    account_opened_date: date
    is_new_account: bool
    is_pos_debit: bool
    is_foreign: bool
    provisional_credit_business_days: int
    provisional_credit_due_date: date
    final_resolution_calendar_days: int
    final_resolution_due_date: date
    provisional_credit_notice_days: int = 2
    applicable_cfr_sections: list[str] = Field(default_factory=list)


class LiabilityCapResult(BaseModel):
    disputed_amount_usd: Decimal
    consumer_liability_cap_usd: Decimal
    institution_provisional_credit_usd: Decimal
    access_device_stolen: bool
    days_since_discovery: int | None
    days_since_statement: int | None
    uncapped: bool
    cfr_citation: str
    rationale: str


def calculate_reg_e_deadlines(
    notice_date: date,
    account_opened_date: date,
    is_pos_debit: bool = False,
    is_foreign: bool = False,
) -> RegEDeadlineResult:
    """Computes exact 12 CFR §1005.11(c) provisional credit and final resolution deadlines."""
    account_age_days = (notice_date - account_opened_date).days
    is_new_account = account_age_days <= 30

    provisional_bd = 20 if is_new_account else 10
    final_cd = 90 if (is_new_account or is_pos_debit or is_foreign) else 45

    sections = ["12 CFR §1005.11(c)(1)", "12 CFR §1005.11(c)(2)"]
    if is_new_account:
        sections.append("12 CFR §1005.11(c)(3)(i)")
    if is_pos_debit or is_foreign:
        sections.append("12 CFR §1005.11(c)(3)(ii)")

    return RegEDeadlineResult(
        notice_date=notice_date,
        account_opened_date=account_opened_date,
        is_new_account=is_new_account,
        is_pos_debit=is_pos_debit,
        is_foreign=is_foreign,
        provisional_credit_business_days=provisional_bd,
        provisional_credit_due_date=add_business_days(notice_date, provisional_bd),
        final_resolution_calendar_days=final_cd,
        final_resolution_due_date=notice_date + timedelta(days=final_cd),
        provisional_credit_notice_days=2,
        applicable_cfr_sections=sections,
    )


def calculate_consumer_liability(
    disputed_amount_usd: Decimal,
    access_device_stolen: bool,
    days_since_discovery: int | None,
    days_since_statement: int | None,
) -> LiabilityCapResult:
    """Computes exact consumer liability cap under 12 CFR §1005.6(b)(1)-(3)."""
    amount = disputed_amount_usd.quantize(Decimal("0.01"))
    if amount < Decimal("0.00"):
        raise ValueError("disputed_amount_usd must be non-negative")
    if days_since_discovery is not None and days_since_discovery < 0:
        raise ValueError("days_since_discovery must be non-negative")
    if days_since_statement is not None and days_since_statement < 0:
        raise ValueError("days_since_statement must be non-negative")

    if days_since_statement is not None and days_since_statement > 60:
        cap = amount
        uncapped = True
        citation = "12 CFR §1005.6(b)(3)"
        rationale = (
            "Notice occurred more than 60 calendar days after statement transmittal; "
            "transfers preventable by timely notice carry uncapped consumer liability."
        )
    elif not access_device_stolen:
        cap = Decimal("0.00")
        uncapped = False
        citation = "12 CFR §1005.6(b)(3)"
        rationale = (
            "No lost or stolen access device and reported within the 60-day statement window; "
            "consumer liability is $0.00."
        )
    elif days_since_discovery is not None and days_since_discovery <= 2:
        cap = min(Decimal("50.00"), amount)
        uncapped = False
        citation = "12 CFR §1005.6(b)(1)"
        rationale = (
            f"Lost or stolen access device reported within 2 business days; "
            f"consumer liability is capped at ${cap:.2f}."
        )
    else:
        cap = min(Decimal("500.00"), amount)
        uncapped = False
        citation = "12 CFR §1005.6(b)(2)"
        rationale = (
            f"Lost or stolen access device reported after 2 business days (within 60-day statement window); "
            f"consumer liability is capped at ${cap:.2f}."
        )

    provisional_credit = max(Decimal("0.00"), amount - cap).quantize(Decimal("0.01"))
    return LiabilityCapResult(
        disputed_amount_usd=amount,
        consumer_liability_cap_usd=cap.quantize(Decimal("0.01")),
        institution_provisional_credit_usd=provisional_credit,
        access_device_stolen=access_device_stolen,
        days_since_discovery=days_since_discovery,
        days_since_statement=days_since_statement,
        uncapped=uncapped,
        cfr_citation=citation,
        rationale=rationale,
    )
