"""Converting amounts with exchange rates (finance/fx-rates): FX-006.a/b, FX-007.a."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, localcontext

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from autodo.core.fx import NoRate, convert, fetch_start, usable
from autodo.core.ledger.money import EXPONENTS
from autodo.ports.fx_rates import Rate

DAY = date(2027, 4, 1)
USD = Rate("USD", date(2027, 3, 31), Decimal("1.0800"), "ECB", 1)
GBP = Rate("GBP", date(2027, 3, 31), Decimal("0.8500"), "ECB", 1)


def table(*rates: Rate):
    return lambda currency: usable([r for r in rates if r.currency == currency], DAY)


@pytest.mark.spec("FX-006.a")
def test_converting_through_the_euro() -> None:
    done = convert(10000, "USD", "GBP", DAY, table(USD, GBP))
    assert (done.minor, done.currency) == (7870, "GBP")
    assert [(r.currency, str(r.rate), r.on, r.source) for r in done.rates] == [
        ("USD", "1.0800", date(2027, 3, 31), "ECB"),
        ("GBP", "0.8500", date(2027, 3, 31), "ECB"),
    ]
    assert convert(100000, "USD", "EUR", DAY, table(USD)).minor == 92593
    assert convert(50000, "GBP", "EUR", DAY, table(GBP)).minor == 58824


@pytest.mark.spec("FX-007.a")
def test_no_usable_rate() -> None:
    old = Rate("GBP", date(2027, 3, 20), Decimal("0.8500"), "ECB", 1)
    with pytest.raises(NoRate, match=r"GBP.*2027-04-01"):
        convert(50000, "GBP", "EUR", DAY, table(old))
    later = Rate("GBP", date(2027, 4, 2), Decimal("0.8500"), "ECB", 1)
    assert usable([old, later], DAY) is None
    edge = Rate("GBP", date(2027, 3, 25), Decimal("0.8500"), "ECB", 1)
    assert usable([old, edge], DAY) == edge


@pytest.mark.spec("FX-007.a")
def test_the_later_fetch_wins_a_tie() -> None:
    first = Rate("USD", date(2027, 3, 31), Decimal("1.0832"), "ECB", 1)
    again = Rate("USD", date(2027, 3, 31), Decimal("1.0835"), "ECB", 2)
    assert usable([again, first], DAY) == again


def test_where_a_fetch_starts() -> None:
    assert fetch_start(None) is None
    assert fetch_start(date(2027, 3, 31)) == date(2027, 3, 24)


CURRENCIES = sorted(EXPONENTS)
RATES = st.decimals(min_value=Decimal("0.0001"), max_value=Decimal("100000"), places=4)


@pytest.mark.spec("FX-006.b")
@given(
    minor=st.integers(min_value=-(10**15), max_value=10**15),
    source=st.sampled_from(CURRENCIES),
    target=st.sampled_from(CURRENCIES),
    source_rate=RATES,
    target_rate=RATES,
)
# A tie reached through two rates (#314): dividing first left 6372.5 inexact, so it rounded up.
@example(
    minor=63725,
    source="BHD",
    target="AED",
    source_rate=Decimal("0.0014"),
    target_rate=Decimal("0.0014"),
)
def test_conversions_are_exact(
    minor: int, source: str, target: str, source_rate: Decimal, target_rate: Decimal
) -> None:
    rates = {
        source: Rate(source, DAY, source_rate, "ECB", 1),
        target: Rate(target, DAY, target_rate, "ECB", 1),
    }
    done = convert(minor, source, target, DAY, rates.get)
    assert isinstance(done.minor, int)
    if source == target:
        assert done.minor == minor
        return
    divide = Decimal(1) if source == "EUR" else source_rate
    multiply = Decimal(1) if target == "EUR" else target_rate
    with localcontext() as ctx:
        ctx.prec = 80
        exact = Decimal(minor).scaleb(EXPONENTS[target] - EXPONENTS[source]) * multiply / divide
        off = abs(Decimal(done.minor) - exact)
        assert off <= Decimal("0.5")
        if off == Decimal("0.5"):
            assert done.minor % 2 == 0


@pytest.mark.spec("FX-006.b")
@given(minor=st.integers(min_value=-(10**15), max_value=10**15))
def test_euro_to_euro_is_unchanged(minor: int) -> None:
    one = Rate("EUR", DAY, Decimal(1), "ECB", 1)
    assert convert(minor, "EUR", "EUR", DAY, {"EUR": one}.get).minor == minor


def test_a_tie_rounds_to_even() -> None:
    halfway = Rate("USD", DAY, Decimal("0.5"), "ECB", 1)
    assert convert(5, "EUR", "USD", DAY, {"USD": halfway}.get).minor == 2  # 2.5 → 2
    assert convert(7, "EUR", "USD", DAY, {"USD": halfway}.get).minor == 4  # 3.5 → 4


@pytest.mark.spec("FX-006.b")
def test_a_tie_between_two_rates_rounds_to_even() -> None:
    same = Decimal("0.0014")
    rates = {c: Rate(c, DAY, same, "ECB", 1) for c in ("BHD", "AED")}
    assert convert(63725, "BHD", "AED", DAY, rates.get).minor == 6372  # 6372.5 → 6372
