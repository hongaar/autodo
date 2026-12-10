"""Today's weather word, worked out from counts and never by a model (BRF-007)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from autodo.core.assistant.today import Card, back_at, headline, order, place_of, stamp_for

TODAY = date(2026, 12, 9)
AT = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)


def card(n: int, due: str | None = None, area: int | None = 1, problem: bool = False) -> Card:
    return Card(
        f"todo:{n}",
        "do",
        area,
        f"Thing {n}",
        None,
        None if due is None else date.fromisoformat(due),
        AT,
        problem=problem,
    )


@pytest.mark.spec("BRF-007.a")
def test_all_clear() -> None:
    assert headline([], TODAY, [date(2026, 12, 17)]) == ("clear", None)


@pytest.mark.spec("BRF-007.b")
def test_mostly_clear() -> None:
    cards = [card(1, "2026-12-11"), card(2)]
    assert headline(cards, TODAY) == ("mostly_clear", None)
    assert headline([], TODAY, [date(2026, 12, 16)]) == ("mostly_clear", None)


@pytest.mark.spec("BRF-007.c")
def test_clouding_over() -> None:
    three = [card(n, "2026-12-14") for n in range(3)]
    assert headline(three, TODAY) == ("cloudy", None)
    assert headline([card(1, "2026-12-10")], TODAY) == ("cloudy", None)


@pytest.mark.spec("BRF-007.d")
def test_rain_today() -> None:
    assert headline([card(1, "2026-12-09")], TODAY) == ("rain", None)
    assert headline([card(1, "2026-12-08")], TODAY) == ("rain", None)


@pytest.mark.spec("BRF-007.e")
def test_fog_wins_and_names_the_rest() -> None:
    cards = [card(0, problem=True, area=None), card(1, "2026-12-14"), card(2, "2026-12-15")]
    assert headline(cards, TODAY) == ("fog", "mostly_clear")


@pytest.mark.spec("BRF-007.f")
def test_the_headline_follows_the_area_in_view() -> None:
    business = card(1, "2026-12-09", area=2)
    household = card(2, "2026-12-16", area=1)
    assert headline([c for c in (business, household) if c.area == 1], TODAY)[0] == "mostly_clear"
    assert headline([business, household], TODAY)[0] == "rain"


def test_order_and_coming_back() -> None:
    found = order([card(3), card(4, "2026-12-11"), card(5, "2026-12-08"), card(6, problem=True)])
    assert [c.id for c in found] == ["todo:6", "todo:5", "todo:4", "todo:3"]
    assert back_at(datetime(2026, 12, 9, 15, tzinfo=UTC), "tomorrow") == datetime(
        2026, 12, 10, 8, tzinfo=UTC
    )
    assert back_at(datetime(2026, 12, 9, 15, tzinfo=UTC), "next_week") == datetime(
        2026, 12, 16, 8, tzinfo=UTC
    )
    assert stamp_for("I've paid it") == "paid" and stamp_for("I've signed it") == "done"
    assert (place_of("mail.move"), place_of("archive.file"), place_of("todo.create")) == (
        "mail",
        "papers",
        None,
    )
