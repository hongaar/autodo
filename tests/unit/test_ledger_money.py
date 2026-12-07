"""Money in integer minor units (ledger/accounts-ledger, LED-009, constitution P10)."""

from __future__ import annotations

import ast
import inspect

import pytest
from hypothesis import given
from hypothesis import strategies as st

from autodo.core.ledger import money
from autodo.core.ledger.money import EXPONENTS, MoneyRejected, to_minor, to_text


@pytest.mark.spec("LED-009.a")
def test_debits_and_credits_in_minor_units() -> None:
    assert to_minor("-123.45", "EUR") == -12345
    assert to_minor("0.10", "EUR") == 10
    assert to_text(-12345, "EUR") == "-123.45"


@pytest.mark.spec("LED-009.b")
def test_decimals_follow_the_currency() -> None:
    assert to_minor("1500", "JPY") == 1500
    assert to_minor("1.234", "KWD") == 1234
    assert to_minor("1.230", "EUR") == 123
    with pytest.raises(MoneyRejected, match="more decimals than EUR"):
        to_minor("1.234", "EUR")
    with pytest.raises(MoneyRejected, match="more decimals than JPY"):
        to_minor("15.5", "JPY")
    with pytest.raises(MoneyRejected, match="not an ISO 4217"):
        to_minor("1.00", "XYZ")
    for bad in ("1,00", "1e3", "", "abc", "1."):
        with pytest.raises(MoneyRejected):
            to_minor(bad, "EUR")


@pytest.mark.spec("LED-009.c")
@given(
    minor=st.integers(min_value=-(10**15), max_value=10**15),
    currency=st.sampled_from(sorted(EXPONENTS)),
)
def test_decimal_text_and_minor_units_round_trip(minor: int, currency: str) -> None:
    text = to_text(minor, currency)
    assert to_minor(text, currency) == minor


@pytest.mark.spec("LED-009.c")
def test_no_float_in_the_money_module() -> None:
    tree = ast.parse(inspect.getsource(money))
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    floats = [
        n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, float)
    ]
    assert "float" not in names and not floats
