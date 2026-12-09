"""Typed decimals in the instance language (LNG-007). Every amount is synthetic."""

from __future__ import annotations

import pytest

from autodo.adapters.web import formats, i18n
from autodo.core.ledger.money import MoneyRejected, plain_decimal, to_minor
from autodo.core.llm.costs import parse_money
from autodo.core.vat import parse_rate


@pytest.mark.spec("LNG-007.a")
@pytest.mark.parametrize(
    ("typed", "minor"),
    [
        ("1.234,56", 123456),
        ("1234,56", 123456),
        ("1234.56", 123456),
        ("-1.234,5", -123450),
        ("0,05", 5),
        ("12", 1200),
        ("1.234.567", 123456700),
        (" 1.234.567,89 ", 123456789),
    ],
)
def test_dutch_amounts_become_minor_units(typed: str, minor: int) -> None:
    assert to_minor(plain_decimal(typed, decimal_comma=True), "EUR") == minor


@pytest.mark.spec("LNG-007.a")
def test_dutch_prices_and_rates() -> None:
    assert parse_money(plain_decimal("0,15", decimal_comma=True)) == 150_000
    assert parse_money(plain_decimal("1.000,000001", decimal_comma=True)) == 1_000_000_001
    assert parse_money(plain_decimal("0.15", decimal_comma=True)) == 150_000
    assert parse_rate(plain_decimal("6,5%", decimal_comma=True)) == 650


@pytest.mark.spec("LNG-007.c")
@pytest.mark.parametrize(
    "typed", ["1.234", "1,234.56", "1.23,45", "1,2,3", "12,", ",5", "1.2345,6"]
)
def test_ambiguous_dutch_text_is_refused(typed: str) -> None:
    with pytest.raises(MoneyRejected):
        to_minor(plain_decimal(typed, decimal_comma=True), "EUR")


@pytest.mark.spec("LNG-007.c")
def test_english_keeps_the_decimal_point_only() -> None:
    assert plain_decimal("1.234,56", decimal_comma=False) == "1.234,56"
    with pytest.raises(MoneyRejected):
        to_minor(plain_decimal("1234,56", decimal_comma=False), "EUR")
    with pytest.raises(ValueError):
        parse_money(plain_decimal("0,15", decimal_comma=False))


@pytest.mark.spec("LNG-007.b")
def test_fields_show_the_instance_format() -> None:
    with i18n.using("nl"):
        assert formats.entry("1234.50") == "1.234,50"
        assert formats.entry("0.15") == "0,15"
        assert formats.entry("6.5%") == "6,5%"
        assert formats.entry("1234") == "1234"
        assert formats.entry("1.234,50") == "1.234,50"
        assert formats.entry(None) == ""
        assert formats.read(formats.entry("1234567.5")) == "1234567.5"
        assert formats.read("1.234,50") == "1234.50"
    with i18n.using("en"):
        assert formats.entry("1234.50") == "1234.50"
        assert formats.read("1,5") == "1,5"
