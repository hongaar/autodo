"""Dates and amounts written out for the few answers that carry a fact as text (LNG-002).

English uses ``December 8, 2026`` and ``€-1,234.56``; Dutch uses ``8 december 2026`` and
``€ -1.234,56``.
Amounts are integer minor units in and text out; no floats (P10). ``day`` lives with the
reasons autodo writes, which use it too.
"""

from __future__ import annotations

from autodo.core.ledger.money import to_text
from autodo.core.reasons import day as day

SYMBOLS = {"EUR": "€"}


def _grouped(digits: str, thousands: str = ".", decimal: str = ",") -> str:
    sign = "-" if digits.startswith("-") else ""
    whole, _, part = digits.lstrip("-+").partition(".")
    out: list[str] = []
    while len(whole) > 3:
        out.insert(0, whole[-3:])
        whole = whole[:-3]
    out.insert(0, whole)
    grouped = thousands.join(out)
    return f"{sign}{grouped}{decimal}{part}" if part else f"{sign}{grouped}"


def amount(minor: int | None, currency: str, language: str) -> str:
    """``€-1,234.56`` in English, ``€ -1.234,56`` in Dutch; empty for ``None``."""
    if minor is None:
        return ""
    digits = to_text(minor, currency)
    if language == "nl":
        return f"{SYMBOLS.get(currency.upper(), currency)} {_grouped(digits)}"
    symbol = SYMBOLS.get(currency.upper())
    grouped = _grouped(digits, ",", ".")
    return f"{symbol}{grouped}" if symbol else f"{currency} {grouped}"
