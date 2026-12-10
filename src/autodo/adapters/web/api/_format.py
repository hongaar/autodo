"""Dates and amounts written out for the few answers that carry a fact as text (LNG-002).

English uses ISO dates and ``EUR -1234.56``; Dutch uses ``8 december 2026`` and ``€ -1.234,56``.
Amounts are integer minor units in and text out; no floats (P10).
"""

from __future__ import annotations

from datetime import date, datetime

from autodo.core.ledger.money import to_text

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
SYMBOLS = {"EUR": "€"}


def day(on: date | datetime | str | None, language: str) -> str:
    """``2026-12-08`` in English, ``8 december 2026`` in Dutch; empty for ``None``."""
    if on is None or on == "":
        return ""
    if isinstance(on, str):
        try:
            on = date.fromisoformat(on[:10])
        except ValueError:
            return on
    if isinstance(on, datetime):
        on = on.date()
    if language == "nl":
        return f"{on.day} {MONTHS_NL[on.month - 1]} {on.year}"
    return on.isoformat()


def _grouped(digits: str) -> str:
    sign = "-" if digits.startswith("-") else ""
    whole, _, part = digits.lstrip("-+").partition(".")
    out: list[str] = []
    while len(whole) > 3:
        out.insert(0, whole[-3:])
        whole = whole[:-3]
    out.insert(0, whole)
    grouped = ".".join(out)
    return f"{sign}{grouped},{part}" if part else f"{sign}{grouped}"


def amount(minor: int | None, currency: str, language: str) -> str:
    """``EUR -1234.56`` in English, ``€ -1.234,56`` in Dutch; empty for ``None``."""
    if minor is None:
        return ""
    digits = to_text(minor, currency)
    if language == "nl":
        return f"{SYMBOLS.get(currency.upper(), currency)} {_grouped(digits)}"
    return f"{currency} {digits}"
