"""Candidates, names and payment status as pure functions (accounting/reconciliation).

REC-002.a/b, REC-005.d/e, REC-006.c. Every value is synthetic.
"""

from __future__ import annotations

from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from autodo.core.reconciliation import Doc, Status, Tx, is_candidate, names_agree, pairs, status

INVOICE = Doc(1, 7, date(2027, 1, 20), 12345, "EUR", "Example Plumbing")


def _tx(amount: int = -12345, booked: date = date(2027, 2, 3), **kw: object) -> Tx:
    values: dict[str, object] = {
        "item_id": 10,
        "scope_id": 7,
        "booked": booked,
        "amount_minor": amount,
        "currency": "EUR",
        "counterparty": "Example Plumbing",
    }
    values |= kw
    return Tx(**values)  # pyright: ignore[reportArgumentType]


@pytest.mark.spec("REC-002.a")
def test_the_window_runs_from_30_days_before_to_120_after() -> None:
    assert is_candidate(_tx(booked=date(2026, 12, 21)), INVOICE)
    assert not is_candidate(_tx(booked=date(2026, 12, 20)), INVOICE)
    assert is_candidate(_tx(booked=date(2027, 5, 20)), INVOICE)
    assert not is_candidate(_tx(booked=date(2027, 5, 21)), INVOICE)
    assert is_candidate(_tx(amount=12345), INVOICE)


@pytest.mark.spec("REC-002.b")
def test_amount_currency_and_scope_must_match() -> None:
    assert not is_candidate(_tx(amount=-12344), INVOICE)
    assert not is_candidate(_tx(currency="USD"), INVOICE)
    assert not is_candidate(_tx(scope_id=8), INVOICE)


@pytest.mark.spec("REC-005.d")
@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Example Plumbing", "EXAMPLE PLUMBING B.V."),
        ("Examp1e Plumbing", "EXAMPLE-PLUMBING B.V."),
        ("Example Plumbing", "ExamplePlumbing"),
        ("Café Example", "CAFE EXAMPLE GMBH"),
        ("Example Plumbing", "Example Plumbin"),
        ("Example Plumbing", "Example  Plumbingx"),
    ],
)
def test_names_that_agree(a: str, b: str) -> None:
    assert names_agree(a, b)
    assert names_agree(b, a)


@pytest.mark.spec("REC-005.e")
@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Plumbing Example", "Example Plumbing"),
        ("Exmple Plumbng", "Example Plumbing"),
        ("Example Grocer", "Example Plumbing"),
        ("Example Plumbing Services", "Example Plumbing"),
        ("", "Example Plumbing"),
        (None, "Example Plumbing"),
        ("B.V.", "N.V."),
    ],
)
def test_names_that_dont_agree(a: str | None, b: str) -> None:
    assert not names_agree(a, b)


@pytest.mark.spec("REC-005.e")
def test_a_pair_that_is_not_unique_is_not_confirmed() -> None:
    other = Doc(2, 7, date(2027, 1, 10), 12345, "EUR", "Example Plumbing")
    found = pairs([_tx()], [INVOICE, other])
    assert len(found) == 2
    assert not any(p.confirmed for p in found)
    (alone,) = pairs([_tx()], [INVOICE, other], skip=[(10, 2)])
    assert alone.confirmed


@pytest.mark.spec("REC-006.c")
@given(
    st.integers(min_value=1, max_value=10**12),
    st.lists(st.integers(min_value=-(10**12), max_value=10**12).filter(bool), max_size=8),
)
def test_the_status_follows_the_sum(amount: int, paid: list[int]) -> None:
    found = status(amount, paid)
    if not paid:
        assert found is Status.OPEN
    elif sum(abs(p) for p in paid) < amount:
        assert found is Status.PARTLY_PAID
    else:
        assert found is Status.PAID
