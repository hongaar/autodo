"""The settings store's rules in core: values, refusals and the text (platform/settings-store)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from autodo.core.settings import Code, Definition, Kind, Refused, accept, area_key, parse, show
from autodo.core.settings import text as settings_text

SOON = Definition("today.soon_days", Kind.NUMBER, 7, "Today", "Soon", "How far.", low=2, high=30)
LIMIT = Definition(
    "ai.monthly_limit", Kind.AMOUNT, None, "AI", "Limit", "Most.", low=Decimal(0), optional=True
)
NIGHT = Definition(
    "look.night_shift", Kind.CHOICE, "never", "Look", "Night", "Dark.", options=("always", "never")
)
MOTION = Definition("look.motion", Kind.SWITCH, True, "Look", "Motion", "Moves.")
HOSTS = Definition("computer.hostnames", Kind.LIST, (), "This installation", "Hosts", "Names.")


@pytest.mark.parametrize(
    ("definition", "raw", "code"),
    [
        (SOON, "", Code.EMPTY),
        (SOON, "seven", Code.NOT_A_NUMBER),
        (SOON, "45", Code.OUT_OF_RANGE),
        (LIMIT, "1.234", Code.INVALID),
        (LIMIT, "-1", Code.OUT_OF_RANGE),
        (NIGHT, "sometimes", Code.NOT_AN_OPTION),
        (MOTION, "yes", Code.NOT_ON_OR_OFF),
    ],
)
def test_refusals_carry_a_code(definition: Definition, raw: str, code: Code) -> None:
    with pytest.raises(Refused) as refused:
        parse(definition, raw)
    assert refused.value.code is code


def test_out_of_range_names_the_range() -> None:
    with pytest.raises(Refused) as refused:
        accept(SOON, 45)
    assert (refused.value.low, refused.value.high) == (2, 30)


def test_values_and_their_text() -> None:
    assert parse(LIMIT, " 12.5 ") == "12.50" and parse(LIMIT, "") is None
    assert parse(NIGHT, "Always") == "always"
    assert parse(MOTION, "OFF") is False and show(MOTION, False) == "off"
    assert parse(HOSTS, "a.example, b.example, a.example") == ("a.example", "b.example")
    assert show(HOSTS, ("a.example", "b.example")) == "a.example, b.example"
    assert accept(HOSTS, ["a.example"]) == ("a.example",)
    assert show(LIMIT, None) == ""


def test_area_keys_are_unique() -> None:
    assert area_key("Holiday home") == "holiday_home"
    assert area_key("Household", ["household"]) == "household_2"
    assert area_key("2026") == "area_2026"


def test_a_hash_inside_a_value_is_part_of_it() -> None:
    entries = {
        "you.name": settings_text.Entry(
            Definition("you.name", Kind.TEXT, "x", "You", "Name", "Called."), "x"
        )
    }
    found = settings_text.check("# a comment\nyou.name = Alex #1\n", entries)
    assert found.problems == [] and found.changes == {"you.name": "Alex #1"}
