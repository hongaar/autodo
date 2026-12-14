"""Turning typed text into an FTS5 query (SRH-003, design D2).

Words match by prefix, ignoring case and accents (the tokenizer folds them). An amount typed with
a dot, a comma or a currency sign becomes the term ``a<minor units>``; a date typed as
``2027-01-20``, ``20-01-2027`` or ``20/01/2027`` the term ``d20270120``. Entries carry the same
terms, so typed amounts and dates match however they were typed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

AMOUNT = re.compile(r"^[€$£]?(\d{1,3}(?:[.,\s]\d{3})*|\d+)[.,](\d{2})$")
ISO_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
DAY_FIRST = re.compile(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$")
WORD = re.compile(r"\w+")
CURRENCY_SIGNS = "€$£"


@dataclass(frozen=True, slots=True)
class Query:
    words: tuple[str, ...]
    terms: tuple[str, ...]

    @property
    def empty(self) -> bool:
        return not self.words and not self.terms

    def match(self) -> str | None:
        """The FTS5 MATCH expression: every word as a prefix, every term exactly (SRH-003)."""
        parts = [f'"{w}"*' for w in self.words]
        parts += [f'terms : "{term}"' for term in self.terms]
        return " AND ".join(parts) if parts else None


def amount_term(minor: int) -> str:
    return f"a{minor}"


def date_term(day: date) -> str:
    return f"d{day:%Y%m%d}"


def _date(token: str) -> date | None:
    found = ISO_DATE.match(token)
    try:
        if found:
            return date(int(found[1]), int(found[2]), int(found[3]))
        found = DAY_FIRST.match(token)
        if found:
            return date(int(found[3]), int(found[2]), int(found[1]))
    except ValueError:
        return None
    return None


def _amount(token: str) -> int | None:
    found = AMOUNT.match(token)
    if not found:
        return None
    whole = re.sub(r"\D", "", found[1])
    return int(whole) * 100 + int(found[2])


def parse(text: str) -> Query:
    """The words and amount and date terms of a typed search text."""
    words: list[str] = []
    terms: list[str] = []
    tokens = text.split()
    i = 0
    while i < len(tokens):
        token = tokens[i].strip(",;:!?()[]{}\"'")
        if token in CURRENCY_SIGNS and i + 1 < len(tokens):
            i += 1
            token = CURRENCY_SIGNS[0] + tokens[i].strip(",;:!?()[]{}\"'")
        day = _date(token)
        minor = None if day is not None else _amount(token)
        if day is not None:
            terms.append(date_term(day))
        elif minor is not None:
            terms.append(amount_term(minor))
        else:
            words.extend(w.lower() for w in WORD.findall(token))
        i += 1
    return Query(tuple(dict.fromkeys(words)), tuple(dict.fromkeys(terms)))
