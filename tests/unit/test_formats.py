"""Dates, numbers and amounts in the instance language (LNG-002.c)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from autodo.adapters.web import formats, i18n


@pytest.mark.spec("LNG-002.c")
def test_dutch_formats() -> None:
    with i18n.using("nl"):
        assert formats.amount(-123456, "EUR") == "€ -1.234,56"
        assert formats.amount(5, "USD") == "USD 0,05"
        assert formats.day(date(2026, 12, 8)) == "8 december 2026"
        assert formats.day("2026-03-01") == "1 maart 2026"
        assert formats.number("0.80") == "0,80"
        assert formats.decimal("1234567.5") == "1.234.567,5"
        assert formats.when(datetime(2026, 12, 8, 14, 5, tzinfo=UTC)) == "8 december 2026 14:05 UTC"
        assert formats.weekday(date(2026, 12, 8)) == "dinsdag 8 december 2026"
        assert formats.when(None) == "nooit"


@pytest.mark.spec("LNG-002.c")
def test_english_formats_are_unchanged() -> None:
    with i18n.using("en"):
        assert formats.amount(-123456, "EUR") == "EUR -1234.56"
        assert formats.day(date(2026, 12, 8)) == "2026-12-08"
        assert formats.number("0.80") == "0.80"
        assert formats.when(datetime(2026, 12, 8, 14, 5, tzinfo=UTC)) == "2026-12-08 14:05 UTC"
        assert formats.weekday(date(2026, 12, 8)) == "Tuesday 08 December 2026"
        assert formats.when(None) == "never"


def test_accept_language() -> None:
    assert i18n.from_accept_language("nl-NL,nl;q=0.9,en;q=0.8") == "nl"
    assert i18n.from_accept_language("en-GB,en;q=0.9,nl;q=0.4") == "en"
    assert i18n.from_accept_language("de-DE,nl;q=0.5") == "nl"
    assert i18n.from_accept_language("fr") == "en"
    assert i18n.from_accept_language(None) == "en"
