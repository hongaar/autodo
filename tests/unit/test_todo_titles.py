"""How a due date at the end of a title is recognised (TDO-018)."""

from __future__ import annotations

from datetime import date

import pytest

from autodo.core.todos.titles import without_due

DUE = date(2027, 1, 11)


@pytest.mark.parametrize(
    "tail",
    [
        " before 11 January",
        " by Monday, January 11th, 2027",
        " by the 11th of January",
        " no later than 2027-01-11",
        " (due 11 Jan.)",
        " - 11/01/27",
        ", 1/11/2027",
        ": deadline 11 januari",
        " vóór maandag 11 januari 2027",
        " uiterlijk op 11 jan",
        " uiterlijk 11-1.",
    ],
)
def test_the_due_date_goes(tail: str) -> None:
    assert without_due("Renew the connection" + tail, DUE) == "Renew the connection"


@pytest.mark.parametrize(
    "title",
    [
        "Renew the connection before 11 January 2028",
        "Renew the connection before 1 January",
        "Plan the days between 4 and 11 January",
        "Ask for a delay until 11 January",
        "Pay the invoice 2026/11-01-2027",
        "Call the bank before 11 January at 17:00",
        "Before 11 January",
        "11-01-2027",
    ],
)
def test_the_title_stays(title: str) -> None:
    assert without_due(title, DUE) == title


def test_without_a_due_date_nothing_goes() -> None:
    assert without_due("Renew it before 11 January", None) == "Renew it before 11 January"
