"""Subscriptions found in payments: grouping, cadence, the latest run, a rise (SUB-002, SUB-006).

Pure rules, no IO. Synthetic names; IBANs are made at runtime with the bank code ``FAKE``."""

from __future__ import annotations

from datetime import date, timedelta
from itertools import count

import pytest

from autodo.core.subscriptions import (
    CANCEL_BY,
    MONTH,
    QUARTER,
    RENEWS_ON,
    YEAR,
    Payment,
    clean_name,
    deadline,
    find,
    group_key,
    is_new,
    next_date,
    per_month,
    went_up,
)
from tests.fixtures.synthetic.camt import fake_iban

_ids = count(1)


def paid(day: str, minor: int, name: str, iban: str | None = None) -> Payment:
    return Payment(next(_ids), date.fromisoformat(day), minor, "EUR", name, iban)


@pytest.mark.spec("SUB-002.a")
def test_three_monthly_payments_by_iban() -> None:
    iban = fake_iban()
    days = ("2026-09-18", "2026-10-18", "2026-11-18")
    (found,) = find([paid(d, 1399, "Example Streaming", iban) for d in days])
    assert (found.name, found.cadence, found.minor) == ("Example Streaming", MONTH, 1399)
    assert found.key == group_key("whatever", iban)
    assert (found.first, found.last) == (date(2026, 9, 18), date(2026, 11, 18))


@pytest.mark.spec("SUB-002.b")
def test_irregular_or_varying_payments_are_not_one() -> None:
    start = date(2026, 9, 1)
    shop = [
        start,
        start + timedelta(days=4),
        start + timedelta(days=23),
        start + timedelta(days=66),
    ]
    groceries = [paid(d.isoformat(), 4210, "Supermarkt Groen") for d in shop]
    varying = [
        paid("2026-09-03", 1200, "Example Shop"),
        paid("2026-10-03", 4850, "Example Shop"),
        paid("2026-11-03", 2000, "Example Shop"),
    ]
    assert find(groceries + varying) == []


def test_weekly_is_left_out() -> None:
    start = date(2026, 9, 1)
    weekly = [
        paid((start + timedelta(days=7 * i)).isoformat(), 3000, "Example Bakery") for i in range(6)
    ]
    assert find(weekly) == []


@pytest.mark.spec("SUB-002.c")
def test_yearly_after_two() -> None:
    (found,) = find(
        [
            paid("2025-02-10", 58900, "Example Insurance"),
            paid("2026-02-10", 61200, "Example Insurance"),
        ]
    )
    assert (found.cadence, found.minor, found.previous) == (YEAR, 61200, 58900)


def test_names_group_ignoring_case_digits_and_punctuation() -> None:
    assert clean_name("Example-GYM 0042") == "example gym"
    assert group_key("Example-GYM 0042", None) == group_key("example gym", "")
    payments = [
        paid("2026-09-05", 2500, "EXAMPLE GYM 1"),
        paid("2026-10-05", 2500, "Example Gym 2"),
        paid("2026-11-05", 2500, "example-gym"),
    ]
    (found,) = find(payments)
    assert found.name == "example-gym"


def test_quarterly_and_the_latest_run() -> None:
    old = [paid("2024-01-08", 1000, "Example Hosting"), paid("2024-04-08", 1000, "Example Hosting")]
    run = [
        paid("2026-06-08", 2904, "Example Hosting"),
        paid("2026-09-08", 2904, "Example Hosting"),
        paid("2026-12-08", 2904, "Example Hosting"),
    ]
    (found,) = find(old + run)
    assert (found.cadence, found.first, len(found.payments)) == (QUARTER, date(2026, 6, 8), 3)


@pytest.mark.spec("SUB-006.a")
def test_up_by_more_than_five_percent() -> None:
    assert went_up(1199, 1399)
    assert not went_up(1799, 1849)
    assert not went_up(None, 1399)
    assert not went_up(1399, 1199)


def test_per_month_and_next_date() -> None:
    assert per_month(61200, YEAR) == 5100
    assert per_month(2904, QUARTER) == 968
    assert per_month(1399, MONTH) == 1399
    assert next_date(date(2026, 1, 31), MONTH) == date(2026, 2, 28)
    assert next_date(date(2026, 11, 18), QUARTER) == date(2027, 2, 18)
    assert next_date(date(2026, 2, 10), YEAR) == date(2027, 2, 10)


@pytest.mark.spec("SUB-004.b")
def test_which_date_a_plan_keeps() -> None:
    cancel, renew = date(2027, 1, 10), date(2027, 2, 10)
    assert deadline(MONTH, "active", cancel, renew) is None
    assert deadline(YEAR, "active", cancel, renew) == (CANCEL_BY, cancel)
    assert deadline(QUARTER, "active", None, renew) == (RENEWS_ON, renew)
    assert deadline(YEAR, "stopped", cancel, renew) is None
    assert deadline(YEAR, "active", None, None) is None


@pytest.mark.spec("SUB-005.a", "SUB-005.b", "SUB-005.c")
@pytest.mark.parametrize(
    ("oldest", "added", "cadence", "new"),
    [
        ("2026-08-01", "2026-09-01", MONTH, True),
        ("2026-08-01", "2026-09-18", MONTH, True),
        ("2026-08-01", "2026-09-19", MONTH, False),
        ("2026-08-13", "2026-09-01", MONTH, False),
        ("2026-08-12", "2026-09-01", MONTH, True),
        ("2026-01-01", "2026-09-01", YEAR, False),
        ("2025-01-01", "2026-09-01", YEAR, True),
    ],
)
def test_new_when_it_began_after_the_account_was_added(
    oldest: str, added: str, cadence: str, new: bool
) -> None:
    payments = [
        paid(oldest, 420, "Example Bakery"),
        paid("2026-09-18", 1399, "Example Streaming"),
        paid("2026-10-18", 1399, "Example Streaming"),
    ]
    key = group_key("Example Streaming", None)
    assert key is not None
    assert is_new(payments, key, cadence, date.fromisoformat(added)) is new
