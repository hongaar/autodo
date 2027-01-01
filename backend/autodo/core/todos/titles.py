"""A todo's title without its due date, which every screen shows beside it (TDO-018)."""

from __future__ import annotations

import re
from datetime import date

from autodo.core.reasons import MONTHS_EN, MONTHS_NL

_SHORT = (
    "jan",
    "feb",
    "mar|mrt",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sept?",
    "o[ck]t",
    "nov",
    "dec",
)
_WEEKDAYS = (
    "monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    "maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag|"
    "mon|tue|wed|thu|fri|sat|sun|ma|di|wo|do|vr|za|zo"
)
_LEADS = (
    r"due(?:\s+(?:on|by))?|deadline|before|by|on(?:\s+or\s+before)?|no\s+later\s+than|"
    r"(?:uiterlijk\s+)?(?:voor|vóór|op)|uiterlijk|niet\s+later\s+dan"
)
"""The words that lead to a due date. Not ``from``, ``until`` or ``of``: with those the date says
something else."""


def _written(due: date) -> str:
    """Every way to write ``due``, as a pattern."""
    d, m, y = f"0?{due.day}", f"0?{due.month}", f"(?:{due.year}|{due.year % 100:02d})"
    name = (
        f"(?:{MONTHS_EN[due.month - 1]}|{MONTHS_NL[due.month - 1]}|(?:{_SHORT[due.month - 1]})\\.?)"
    )
    return "|".join(
        (
            f"{due.year}-{due.month:02d}-{due.day:02d}",
            rf"{d}([-/.]){m}(?:\1{y})?",
            f"{m}/{d}(?:/{y})?",
            rf"(?:the\s+)?{d}(?:st|nd|rd|th|e)?(?:\s+of)?\s+{name}(?:,?\s+{y})?",
            rf"{name}\s+{d}(?:st|nd|rd|th)?(?:,?\s+{y})?",
        )
    )


def without_due(title: str, due: date | None) -> str:
    """``title`` without ``due`` at its end and what leads to it; any other date stays."""
    if due is None:
        return title
    found = re.search(
        rf"(?:\s*[(\[,;:\u2013\u2014]\s*|\s+-\s+|\s+(?=(?:{_LEADS})\b))"
        rf"(?:(?:{_LEADS}):?\s+)?(?:(?:{_WEEKDAYS})\.?,?\s+)?(?:{_written(due)})[)\].!]*$",
        title,
        re.IGNORECASE,
    )
    return title[: found.start()] or title if found else title
