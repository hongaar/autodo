"""What a balance holds that nothing explains, and what fits interest (LED-029, LED-038). Every
amount is made up."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from autodo.core.ledger.interest import Part, Reported, difference, fits

DAY = date(2026, 12, 1)
minor = st.integers(-(10**9), 10**9)
fetches = st.lists(st.tuples(st.lists(minor, max_size=4), st.integers(-500, 500)), min_size=1)


@pytest.mark.spec("LED-029.a", "LED-029.b")
@given(start=minor, days=fetches)
def test_start_payments_and_difference_make_the_balance(
    start: int, days: list[tuple[list[int], int]]
) -> None:
    """Whatever the payments are and whatever the bank adds, nothing gets lost: the start, every
    payment and the difference are the bank's last balance."""
    parts: list[Part] = []
    balances: list[Reported] = []
    balance = start
    for n, (paid, added) in enumerate(days):
        day = DAY + timedelta(days=n)
        parts += [Part(n, day, p) for p in paid]
        balance += sum(paid) + added
        balances.append(Reported(n, day, balance))
    found = difference(start, balances, parts)
    left = 0 if found is None else found.minor
    assert start + sum(p.minor for p in parts) + left == balance
    assert left == sum(added for _, added in days)
    if found is not None:
        interest = [Part(balances[-1].row, balances[-1].day, left)]
        assert difference(start, balances, [*parts, *interest]) is None


@given(minor=minor, balance=st.integers(0, 10**12), days=st.integers(0, 4000))
def test_what_fits(minor: int, balance: int, days: int) -> None:
    ok = fits(minor, balance, days)
    assert ok == fits(-minor, balance, days)
    if ok:
        assert fits(minor, balance, days + 1) and fits(minor, balance + 1, days)
        assert abs(minor) < balance * 5 * (days + 10) / 36500 + 1


@pytest.mark.parametrize(
    ("minor", "balance", "days", "ok"),
    [(35, 100000, 1, True), (2500, 100000, 1, False), (1, 100, 0, True), (1, 0, 30, False)],
)
def test_some_amounts(minor: int, balance: int, days: int, ok: bool) -> None:
    assert fits(minor, balance, days) is ok
