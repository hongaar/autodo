"""When and where to do a todo from a mail, and the values to copy (mail/triage MTR-054; change
``when-where-and-what-to-copy``). Synthetic mail from example domains only."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.core.jobs import JobStatus
from autodo.ports.todos import Todo
from tests.fixtures.synthetic.camt import fake_iban
from tests.fixtures.triage import Triaged, triaged

BILL = "Your bill for November"
TEXT = "Pay € 86,40 before Friday. Reference 2026-11-0412."
WHY = "Due Friday. Pay it from your bank app."
AMOUNT = {"label": "Amount", "value": "€ 86,40"}
REFERENCE = {"label": "Reference", "value": "2026-11-0412"}


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.add(tidy=False)
        yield made


def bill(t: Triaged, values: list[Any], text: str = TEXT) -> Todo:
    t.decisions[BILL] = ("action", 0.9, "asks to pay")
    t.todos[BILL] = ([("Pay the bill", "2026-12-11")], 0.9)
    t.details[BILL] = {"steps": ["Open your bank app."], "why": WHY, "copy": values}
    t.deliver(BILL, text=text)
    status, said = t.sweep()
    assert status is JobStatus.SUCCEEDED, said
    (todo,) = t.instance.todos.following(t.mail(BILL).item_id)
    return todo


@pytest.mark.spec("MTR-054.b")
def test_the_opened_card_shows_both(t: Triaged) -> None:
    todo = bill(t, [AMOUNT, REFERENCE])
    today = t.instance.today
    card = today.card(f"todo:{todo.item_id}")
    assert card.why == WHY
    assert today.opened(card).copy == (("Amount", "€ 86,40"), ("Reference", "2026-11-0412"))


@pytest.mark.spec("MTR-054.c")
def test_a_value_the_mail_does_not_hold(t: Triaged) -> None:
    made_up = {"label": "Reference", "value": "2026-99-0000"}
    todo = bill(t, [made_up, AMOUNT, REFERENCE])
    assert todo.details.copy == (("Amount", "€ 86,40"), ("Reference", "2026-11-0412"))


def test_an_account_with_or_without_its_spaces(t: Triaged) -> None:
    iban, other = fake_iban(), fake_iban()
    spaced = " ".join(iban[i : i + 4] for i in range(0, len(iban), 4))
    values = [{"label": "Account", "value": iban}, {"label": "Account", "value": other}]
    todo = bill(t, values, f"Pay to {spaced} before Friday.")
    assert todo.details.copy == (("Account", iban),)


def test_a_wrong_entry_costs_only_itself(t: Triaged) -> None:
    long = {"label": "A label that is far too long for the card it goes on", "value": "€ 86,40"}
    todo = bill(t, [long, REFERENCE, REFERENCE])
    assert todo.details.copy == (("Reference", "2026-11-0412"),)
    assert todo.details.why == WHY
