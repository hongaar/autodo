"""Net worth rules without I/O: the value on a date, staleness and exact totals (finance/net-worth).

NW-002.a/b, NW-004.b, NW-008.b.
"""

from __future__ import annotations

import ast
import inspect
from dataclasses import dataclass
from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from autodo.core import net_worth
from autodo.core.ledger.money import EXPONENTS
from autodo.core.net_worth import LIABILITY, is_stale, signed, totals, value_on


@dataclass(frozen=True)
class V:
    id: int
    on: date


@pytest.mark.spec("NW-002.a")
def test_the_latest_valuation_on_or_before_the_date_holds() -> None:
    found = [V(1, date(2027, 1, 31)), V(2, date(2027, 3, 31))]
    assert value_on(found, date(2027, 2, 15)) == found[0]
    assert value_on(found, date(2027, 3, 31)) == found[1]
    assert value_on(found, date(2027, 1, 30)) is None


@pytest.mark.spec("NW-002.b")
def test_the_last_recorded_wins_a_tie() -> None:
    found = [V(7, date(2027, 3, 31)), V(3, date(2027, 3, 31))]
    held = value_on(found, date(2027, 4, 1))
    assert held is not None
    assert held.id == 7


@pytest.mark.spec("NW-008.b")
def test_stale_after_365_days() -> None:
    day = date(2027, 4, 1)
    assert not is_stale(day - timedelta(days=365), day)
    assert is_stale(day - timedelta(days=366), day)


currencies = st.sampled_from(sorted(EXPONENTS))
amounts = st.lists(
    st.tuples(currencies, st.integers(min_value=-(10**15), max_value=10**15)), max_size=40
)


@pytest.mark.spec("NW-004.b")
@given(amounts)
def test_totals_are_exact(found: list[tuple[str, int]]) -> None:
    result = totals(found)
    assert [t.currency for t in result] == sorted({c for c, _ in found})
    for t in result:
        mine = [a for c, a in found if c == t.currency]
        assert t.net == sum(mine)
        assert t.assets - t.liabilities == t.net
        assert t.assets == sum(a for a in mine if a > 0)
        assert t.liabilities == -sum(a for a in mine if a < 0)
        assert all(isinstance(x, int) for x in (t.assets, t.liabilities, t.net))


@pytest.mark.spec("NW-004.b")
@given(st.integers(min_value=0, max_value=10**15))
def test_a_liability_counts_negative(owed: int) -> None:
    assert signed(LIABILITY, owed) == -owed
    assert signed("asset", owed) == owed


@pytest.mark.spec("NW-004.b")
def test_no_float_in_the_net_worth_rules() -> None:
    tree = ast.parse(inspect.getsource(net_worth))
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    floats = [
        n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, float)
    ]
    assert "float" not in names and not floats
