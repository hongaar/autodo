"""Cost arithmetic in integer micro-units (LLM-008.a, P10)."""

from __future__ import annotations

from decimal import ROUND_CEILING, Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from autodo.core.llm.costs import call_cost, money_text, parse_money


@pytest.mark.spec("LLM-008.a")
def test_cost_arithmetic() -> None:
    price_in, price_out = parse_money("0.15"), parse_money("0.60")
    cost = call_cost(1234, 567, price_in, price_out)
    assert cost == 526
    assert isinstance(cost, int)
    assert money_text(cost) == "0.000526"


@pytest.mark.spec("LLM-008.a")
@given(
    tokens_in=st.integers(0, 10_000_000),
    tokens_out=st.integers(0, 10_000_000),
    price_in=st.integers(0, 100_000_000),
    price_out=st.integers(0, 100_000_000),
)
def test_costs_are_integers_rounded_up(
    tokens_in: int, tokens_out: int, price_in: int, price_out: int
) -> None:
    cost = call_cost(tokens_in, tokens_out, price_in, price_out)
    exact = (Decimal(tokens_in) * price_in + Decimal(tokens_out) * price_out) / 1_000_000
    assert type(cost) is int
    assert cost == int(exact.to_integral_value(rounding=ROUND_CEILING))


@pytest.mark.parametrize("text", ["-1", "abc", "nan", "0.0000001", "inf"])
def test_bad_amounts_are_refused(text: str) -> None:
    with pytest.raises(ValueError):
        parse_money(text)


def test_money_text() -> None:
    assert money_text(1_000_000) == "1.00"
    assert money_text(parse_money("12.5")) == "12.50"
    assert money_text(0) == "0.00"
