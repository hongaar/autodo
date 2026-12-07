"""VAT lines, checks, boxes and rounding as pure functions (accounting/vat-reporting).

VAT-007.a to VAT-007.c, VAT-008.a/b, VAT-009.a/b, VAT-016.a, VAT-018.a (the cap). Every value is
synthetic.
"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from autodo.core.vat import (
    DUE,
    TURNOVER,
    Direction,
    Entry,
    Kind,
    Length,
    Line,
    VatDocument,
    build,
    check,
    parse_period,
    parse_rate,
    period_of,
    rate_text,
    self_assessed,
)

AT = datetime(2027, 4, 2, 10, 0)
D, RC, EU, OUT = Kind.DOMESTIC, Kind.REVERSE_CHARGE, Kind.EU, Kind.OUTSIDE_EU
S, P = Direction.SALES, Direction.PURCHASE


def _doc(n: int, direction: Direction, *lines: Line, day: date = date(2027, 1, 15)) -> VatDocument:
    return VatDocument(n, day, "Example Customer", f"Invoice {n}", direction, lines)


def test_rates_as_text_and_basis_points() -> None:
    assert parse_rate("21%") == 2100
    assert parse_rate("9") == 900
    assert parse_rate("6.5%") == 650
    assert parse_rate("0,25 %") == 25
    assert rate_text(650) == "6.5%"
    assert rate_text(2100) == "21%"
    for bad in ("101%", "21.123%", "abc", "-5%"):
        with pytest.raises(ValueError):
            parse_rate(bad)


def test_periods() -> None:
    q1 = period_of(date(2027, 2, 10), Length.QUARTER)
    assert (q1.key, q1.start, q1.end) == ("2027-Q1", date(2027, 1, 1), date(2027, 3, 31))
    assert date(2027, 4, 2) not in q1
    assert parse_period("2027-02", Length.MONTH).end == date(2027, 2, 28)
    assert parse_period("2027", Length.YEAR).end == date(2027, 12, 31)
    with pytest.raises(ValueError):
        parse_period("2027-Q1", Length.MONTH)


@pytest.mark.spec("VAT-007.a")
def test_vat_that_does_not_match_the_rate() -> None:
    reason = check([Line(2100, D, 10000, 2000)], 12000, "EUR")
    assert reason is not None and "rate" in reason
    assert check([Line(2100, D, 10000, 2101)], 12101, "EUR") is None


@pytest.mark.spec("VAT-007.b")
def test_reverse_charged_vat_and_other_currencies() -> None:
    reason = check([Line(2100, EU, 10000, 2100)], 12100, "EUR")
    assert reason is not None and "EU" in reason
    reason = check([Line(2100, D, 10000, 2100)], 12100, "USD")
    assert reason is not None and "USD" in reason
    assert check([], 100, "EUR") is not None
    assert check([Line(2100, D, 10000, 2100)], None, "EUR") is not None


@pytest.mark.spec("VAT-007.c")
@given(
    net=st.integers(min_value=0, max_value=10**9),
    rate=st.integers(min_value=0, max_value=10000),
    kind=st.sampled_from(list(Kind)),
    negative=st.booleans(),
    shift=st.integers(min_value=2, max_value=10**6),
    off=st.integers(min_value=1, max_value=10**6),
)
def test_the_checks_follow_the_arithmetic(
    net: int, rate: int, kind: Kind, negative: bool, shift: int, off: int
) -> None:
    net = -net if negative else net
    vat = self_assessed(net, rate) if kind is D else 0
    line = Line(rate, kind, net, vat)
    assert check([line], net + vat, "EUR") is None
    assert check([line], net + vat + off, "EUR") is not None
    if kind is D:
        moved = Line(rate, kind, net, vat + shift)
        assert check([moved], net + vat + shift, "EUR") is not None


def test_self_assessed_rounds_half_away_from_zero() -> None:
    assert self_assessed(50000, 2100) == 10500
    assert self_assessed(250, 2100) == 53  # 52.5 → 53
    assert self_assessed(-250, 2100) == -53
    assert self_assessed(249, 2100) == 52


@pytest.mark.spec("VAT-008.a")
def test_sales_and_purchases_in_the_netherlands() -> None:
    result = build(
        [
            _doc(1, S, Line(2100, D, 100000, 21000)),
            _doc(2, S, Line(900, D, 20000, 1800), day=date(2027, 2, 10)),
            _doc(3, P, Line(2100, D, 10000, 2100), day=date(2027, 3, 1)),
        ]
    )
    assert (result["1a"].net_whole, result["1a"].vat_whole) == (1000, 210)
    assert (result["1b"].net_whole, result["1b"].vat_whole) == (200, 18)
    assert result["5a"].vat_whole == 228
    assert result["5b"].vat_whole == 21
    assert result["5c"].vat_whole == 207
    assert result["5g"].vat_whole == 207


@pytest.mark.spec("VAT-008.b")
def test_reverse_charge_eu_and_outside_the_eu() -> None:
    result = build(
        [
            _doc(1, P, Line(2100, RC, 100000, 0)),
            _doc(2, P, Line(2100, EU, 50000, 0)),
            _doc(3, P, Line(2100, OUT, 30000, 0)),
            _doc(4, S, Line(2100, RC, 25000, 0)),
            _doc(5, S, Line(0, EU, 80000, 0)),
            _doc(6, S, Line(0, OUT, 40000, 0)),
        ]
    )
    assert (result["2a"].net_whole, result["2a"].vat_whole) == (1000, 210)
    assert (result["4b"].net_whole, result["4b"].vat_whole) == (500, 105)
    assert (result["4a"].net_whole, result["4a"].vat_whole) == (300, 63)
    assert result["1e"].net_whole == 250
    assert result["3b"].net_whole == 800
    assert result["3a"].net_whole == 400
    assert (result["5a"].vat_whole, result["5b"].vat_whole, result["5c"].vat_whole) == (378, 378, 0)
    assert (
        result["4b"].contributions[0].computation == "500.00 \N{MULTIPLICATION SIGN} 21% = 105.00"
    )


@pytest.mark.spec("VAT-016.a")
def test_a_sale_at_another_rate() -> None:
    result = build([_doc(1, S, Line(600, D, 10000, 600), day=date(2027, 1, 20))])
    assert (result["1c"].net_whole, result["1c"].vat_whole) == (100, 6)
    assert result["1c"].contributions[0].rate_bp == 600
    purchase = build([_doc(2, P, Line(600, D, 10000, 600))])
    assert purchase["5b"].vat == 600


@pytest.mark.spec("VAT-009.a")
def test_rounded_in_the_filers_favour() -> None:
    result = build(
        [
            _doc(1, S, Line(2100, D, 100099, 21021)),
            _doc(2, P, Line(2100, D, 9529, 2001)),
        ]
    )
    assert (result["1a"].net, result["1a"].vat) == (100099, 21021)
    assert (result["1a"].net_whole, result["1a"].vat_whole) == (1000, 210)
    assert result["5a"].vat_whole == 210
    assert (result["5b"].vat, result["5b"].vat_whole) == (2001, 21)
    assert result["5c"].vat_whole == 189
    assert result["5g"].vat_whole == 189
    assert "20.01 rounded up to 21" in result["5b"].rounding


_LINE = st.builds(
    lambda rate, kind, net: Line(rate, kind, net, self_assessed(net, rate) if kind is D else 0),
    st.sampled_from([0, 600, 900, 2100]),
    st.sampled_from(list(Kind)),
    st.integers(min_value=-(10**8), max_value=10**8),
)
_DOC = st.builds(
    lambda n, direction, lines: _doc(n, direction, *lines),
    st.integers(min_value=1, max_value=10**6),
    st.sampled_from(list(Direction)),
    st.lists(_LINE, min_size=1, max_size=4),
)


@pytest.mark.spec("VAT-009.b")
@given(
    docs=st.lists(_DOC, max_size=8),
    reduction=st.one_of(st.none(), st.integers(min_value=0, max_value=10**8)),
)
def test_the_return_follows_the_sums(docs: list[VatDocument], reduction: int | None) -> None:
    entry = None if reduction is None else Entry(0, reduction, "alex", AT)
    result = build(docs, reduction=entry)
    for code in TURNOVER:
        box = result[code]
        assert box.net == sum(p.net for p in box.contributions)
        assert box.net_whole is not None and box.net is not None
        assert box.net_whole * 100 <= box.net < (box.net_whole + 1) * 100
        if code in DUE:
            assert box.vat == sum(p.vat for p in box.contributions)
            assert box.vat_whole is not None and box.vat is not None
            assert box.vat_whole * 100 <= box.vat < (box.vat_whole + 1) * 100
    five_b = result["5b"]
    assert five_b.vat == sum(p.vat for p in five_b.contributions)
    assert five_b.vat_whole is not None and five_b.vat is not None
    assert (five_b.vat_whole - 1) * 100 < five_b.vat <= five_b.vat_whole * 100
    assert result["5a"].vat_whole == sum(result[c].vat_whole or 0 for c in DUE)
    assert result["5c"].vat_whole == (result["5a"].vat_whole or 0) - five_b.vat_whole
    assert result["5g"].vat_whole == (result["5c"].vat_whole or 0) - (result["5d"].vat_whole or 0)
    assert 0 <= (result["5d"].vat_whole or 0) <= max(result["5c"].vat_whole or 0, 0)


@pytest.mark.spec("VAT-018.a")
def test_a_reduction_is_capped_at_5c() -> None:
    docs = [
        _doc(1, S, Line(2100, D, 100000, 21000)),
        _doc(2, S, Line(900, D, 20000, 1800)),
        _doc(3, P, Line(2100, D, 10000, 2100)),
    ]
    first = build(docs, reduction=Entry(0, 15000, "alex", AT))
    assert (first["5d"].vat_whole, first["5g"].vat_whole, first["5d"].note) == (150, 57, None)
    later = build(docs, reduction=Entry(0, 50000, "alex", AT))
    assert (later["5d"].vat_whole, later["5g"].vat_whole) == (207, 0)
    assert later["5d"].note is not None and "capped at 5c" in later["5d"].note
