"""Where the money went this month, what is usual, and monthly limits (finance/budgeting BUD-001
to BUD-003), and payments narrowed to a category (LED-019.c).

Synthetic only: IBANs are made at runtime with the bank code ``FAKE``."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.money import MoneyView
from tests.fixtures.categories import Cats, categorised, entry
from tests.fixtures.payment_rows import booked
from tests.fixtures.synthetic.camt import fake_iban


@pytest.fixture
def cats(tmp_path: Path) -> Iterator[Cats]:
    with categorised(tmp_path) as found:
        yield found


def _december(cats: Cats) -> None:
    """BUD-001.a: housing, groceries, a move to savings and a salary, on 9 December."""
    cats.today("2026-12-09")
    cats.model({"Example Mortgage": "Housing", "Supermarkt Groen": "Groceries"})
    savings = fake_iban()
    cats.statement(entry("10.00", "2026-11-01", "Opening"), account=savings)
    cats.statement(
        entry("-1150.00", "2026-12-01", "Example Mortgage"),
        entry("-354.18", "2026-12-03", "Supermarkt Groen"),
        entry("-58.12", "2026-12-07", "Supermarkt Groen"),
        entry("-300.00", "2026-12-01", "Savings", savings),
        entry("2950.00", "2026-12-02", "Example Employer"),
    )


def _lines(cats: Cats) -> list[tuple[str | None, int, int | None]]:
    found = cats.instance.categories.spending([cats.household])
    return [
        (None if x.category is None else x.category.name, x.minor, x.usual) for x in found.lines
    ]


@pytest.mark.spec("BUD-001.a")
def test_per_category_largest_first(cats: Cats) -> None:
    _december(cats)
    found = cats.instance.categories.spending([cats.household])
    assert found.minor == 156230
    assert [(x.category.name if x.category else None, x.minor) for x in found.lines] == [
        ("Housing", 115000),
        ("Groceries", 41230),
    ]


@pytest.mark.spec("BUD-001.b")
def test_what_is_usual(cats: Cats) -> None:
    cats.today("2026-12-09")
    cats.model({"Supermarkt Groen": "Groceries", "Example Bakery": "Shopping"})
    cats.statement(
        entry("-450.00", "2026-09-15", "Supermarkt Groen"),
        entry("-486.00", "2026-11-15", "Supermarkt Groen"),
        entry("-40.00", "2026-12-04", "Supermarkt Groen"),
        entry("-12.00", "2026-12-05", "Example Bakery"),
    )
    assert _lines(cats) == [("Groceries", 4000, 46800), ("Shopping", 1200, None)]


def _over_and_left(cats: Cats) -> int:
    cats.today("2026-12-09")
    cats.model({"Supermarkt Groen": "Groceries", "Example Pizzeria": "Eating out"})
    cats.statement(
        entry("-412.30", "2026-12-03", "Supermarkt Groen"),
        entry("-164.50", "2026-12-06", "Example Pizzeria"),
    )
    return cats.named("Groceries").id


@pytest.mark.spec("BUD-002.a")
def test_left_of_a_limit(cats: Cats) -> None:
    groceries = _over_and_left(cats)
    action = cats.instance.categories.set_limit("alex", cats.household, groceries, 50000)
    (line,) = [
        x
        for x in cats.instance.categories.spending([cats.household]).lines
        if x.category and x.category.id == groceries
    ]
    assert line.left is not None
    assert (line.left.limit, line.left.left, line.left.over) == (50000, 8770, False)
    cats.instance.categories.undo("alex", action)
    assert cats.instance.categories.limit(cats.household, groceries) is None


@pytest.mark.spec("BUD-002.b")
def test_over_a_limit(cats: Cats) -> None:
    _over_and_left(cats)
    eating = cats.named("Eating out").id
    cats.instance.categories.set_limit("alex", cats.household, eating, 12500)
    (line,) = [
        x
        for x in cats.instance.categories.spending([cats.household]).lines
        if x.category and x.category.id == eating
    ]
    assert line.left is not None
    assert (line.left.over, -line.left.left) == (True, 3950)


@pytest.mark.spec("BUD-003.b")
def test_nothing_on_today(cats: Cats) -> None:
    cats.today("2026-12-09")
    cats.model({"Example Pizzeria": "Eating out"})
    eating = cats.named("Eating out").id
    cats.instance.categories.set_limit("alex", cats.household, eating, 12500)
    todos = len(cats.instance.todos.todos())
    questions = len(cats.instance.chat.questions())
    cats.statement(entry("-164.50", "2026-12-06", "Example Pizzeria"))
    (line,) = [x for x in cats.instance.categories.spending([cats.household]).lines]
    assert line.left is not None and line.left.over
    assert len(cats.instance.todos.todos()) == todos
    assert len(cats.instance.chat.questions()) == questions


@pytest.mark.spec("LED-019.c")
def test_narrowed_to_a_category(cats: Cats) -> None:
    cats.today("2026-12-09")
    cats.model({"Supermarkt Groen": "Groceries", "Example Pizzeria": "Eating out"})
    groen, pizza = cats.statement(
        entry("-58.12", "2026-12-07", "Supermarkt Groen"),
        entry("-48.50", "2026-12-06", "Example Pizzeria"),
    )
    view = MoneyView(cats.instance)
    rows = {r.transaction.item_id: r for r in booked(view.payments(None))}
    named = {item: row.category.name if row.category else None for item, row in rows.items()}
    assert named[groen] == "Groceries"
    assert named[pizza] == "Eating out"
    only = booked(view.payments(None, category=cats.named("Groceries").id))
    assert [r.transaction.item_id for r in only] == [groen]
