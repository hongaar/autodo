"""Dates, times, numbers and amounts in the instance language (LNG-002, LNG-002.c).

English keeps the formats the pages had before this change (ISO dates, ``2026-12-08 14:05 UTC``,
``EUR -1234.56``). Dutch uses the ``nl-NL`` conventions: ``8 december 2026``, ``14:05``, ``0,80``
and ``€ -1.234,56``. Amounts are integer minor units in and text out; no floats (P10).
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime

from autodo.adapters.web import i18n
from autodo.core.ledger.money import plain_decimal, to_text

MONTHS_NL = (
    "januari",
    "februari",
    "maart",
    "april",
    "mei",
    "juni",
    "juli",
    "augustus",
    "september",
    "oktober",
    "november",
    "december",
)
DAYS_NL = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")
SYMBOLS = {"EUR": "€"}


def _dutch() -> bool:
    return i18n.current() == "nl"


def day(on: date | datetime | str | None) -> str:
    """A date: ``2026-12-08`` in English, ``8 december 2026`` in Dutch; empty for ``None``. An
    ISO date string is read first."""
    if on is None or on == "":
        return ""
    if isinstance(on, str):
        try:
            on = date.fromisoformat(on[:10])
        except ValueError:
            return on
    if isinstance(on, datetime):
        on = on.date()
    if _dutch():
        return f"{on.day} {MONTHS_NL[on.month - 1]} {on.year}"
    return on.isoformat()


def weekday(on: date | datetime) -> str:
    """A day heading: ``Tuesday 08 December 2026`` or ``dinsdag 8 december 2026``."""
    if _dutch():
        return f"{DAYS_NL[on.weekday()]} {day(on)}"
    return on.strftime("%A %d %B %Y")


def when(at: datetime | None) -> str:
    """A moment in UTC: ``2026-12-08 14:05 UTC`` or ``8 december 2026 14:05 UTC``; ``never``
    (``nooit``) for ``None``."""
    if at is None:
        return i18n.text("common.never")
    at = at.astimezone(UTC)
    if _dutch():
        return f"{day(at)} {at:%H:%M} UTC"
    return at.strftime("%Y-%m-%d %H:%M UTC")


def _group(digits: str, separator: str) -> str:
    out: list[str] = []
    while len(digits) > 3:
        out.insert(0, digits[-3:])
        digits = digits[:-3]
    out.insert(0, digits)
    return separator.join(out)


def decimal(text: str) -> str:
    """A plain decimal such as ``-1234.56`` or ``0.80`` in the current language: Dutch gets a
    decimal comma and dots between thousands (``-1.234,56``, ``0,80``)."""
    if not _dutch():
        return text
    sign = "-" if text.startswith("-") else ""
    whole, _, part = text.lstrip("-+").partition(".")
    grouped = _group(whole, ".") if whole.isdigit() else whole
    return f"{sign}{grouped},{part}" if part else f"{sign}{grouped}"


def number(text: object) -> str:
    """Any number as text in the current language (``0.80`` becomes ``0,80`` in Dutch)."""
    return decimal(str(text))


_PLAIN = re.compile(r"^[+-]?\d+(\.\d+)?%?$")


def read(text: str) -> str:
    """A typed amount, price or share as a plain decimal for the parsers (LNG-007): ``1.234,56``
    becomes ``1234.56`` in Dutch, and ``1234.56`` stays as it is in both languages."""
    return plain_decimal(text, _dutch())


def entry(text: object) -> str:
    """A stored decimal shown in a field, in the current language (LNG-007.b): ``1.234,50`` in
    Dutch. A whole number gets no thousands dots, since :func:`read` takes a lone dot as a decimal
    point. Anything else, such as text a user typed, is shown as it is."""
    value = "" if text is None else str(text)
    if not _dutch() or not _PLAIN.match(value):
        return value
    if "." not in value:
        return value
    return decimal(value)


def amount(minor: int | None, currency: str) -> str:
    """An amount with its currency: ``EUR -1234.56`` in English, ``€ -1.234,56`` in Dutch; empty
    for ``None``."""
    if minor is None:
        return ""
    digits = to_text(minor, currency)
    if _dutch():
        return f"{SYMBOLS.get(currency.upper(), currency)} {decimal(digits)}"
    return f"{currency} {digits}"


def install(env: object) -> None:
    """The formats as template globals."""
    getattr(env, "globals").update(  # noqa: B009 - Jinja's Environment is untyped here
        day=day,
        weekday=weekday,
        when=when,
        amount=amount,
        number=number,
        decimal=decimal,
        entry=entry,
    )
