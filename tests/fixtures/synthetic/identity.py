"""Synthetic machine-readable lines of passports and ID cards, built at runtime (IDD).

Numbers are made here from a seed, never written as literals, so no document number sits in the
repository (guardrails). The check digits follow ICAO 9303, so the lines read as real ones would.
"""

from __future__ import annotations

import random
from datetime import date

from autodo.core.identity import check_digit


def number(seed: int = 1) -> str:
    """A document number of nine letters and digits, made from ``seed``."""
    rng = random.Random(seed)  # noqa: S311 - synthetic, not a secret
    letters = "".join(rng.choice("BCDFGHJKLMNPRSTVWXZ") for _ in range(2))
    rest = "".join(rng.choice("BCDFGHJKLMNPRSTVWXZ0123456789") for _ in range(6))
    return f"{letters}{rest}{rng.randint(1, 9)}"


def _pad(text: str, size: int) -> str:
    return (text + "<" * size)[:size]


def _names(surname: str, given: str, size: int) -> str:
    return _pad(f"{surname.upper().replace(' ', '<')}<<{given.upper().replace(' ', '<')}", size)


def _yymmdd(day: date) -> str:
    return day.strftime("%y%m%d")


def passport(surname: str, given: str, expiry: date, doc: str, *, wrong: bool = False) -> str:
    """Two lines of 44 characters; ``wrong`` spoils the expiry's check digit."""
    first = "P<XXX" + _names(surname, given, 39)
    born = "150101"
    end = _yymmdd(expiry)
    end_check = check_digit(end)
    if wrong:
        end_check = str((int(end_check) + 1) % 10)
    optional = "<" * 14
    second = (
        f"{_pad(doc, 9)}{check_digit(_pad(doc, 9))}XXX{born}{check_digit(born)}F"
        f"{end}{end_check}{optional}{check_digit(optional)}"
    )
    composite = check_digit(second[0:10] + second[13:20] + second[21:43])
    return f"{first}\n{second}{composite}"


def id_card(surname: str, given: str, expiry: date, doc: str) -> str:
    """Three lines of 30 characters."""
    first = _pad(f"I<XXX{_pad(doc, 9)}{check_digit(_pad(doc, 9))}", 30)
    born = "150101"
    end = _yymmdd(expiry)
    second = _pad(f"{born}{check_digit(born)}F{end}{check_digit(end)}XXX", 29)
    composite = check_digit(first[5:30] + second[0:7] + second[8:15] + second[18:29])
    return f"{first}\n{second}{composite}\n{_names(surname, given, 30)}"


def scan(zone: str, *words: str) -> str:
    """A scan's OCR text: some words, then the zone with the spaces OCR tends to add."""
    spaced = "\n".join(
        " ".join(line[i : i + 11] for i in range(0, len(line), 11)) for line in zone.splitlines()
    )
    return "\n".join([*words, spaced])
