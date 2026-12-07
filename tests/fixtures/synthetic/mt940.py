"""Synthetic MT940 statement files (ledger, sources/mt940).

Built from the same :class:`~tests.fixtures.synthetic.camt.Statement` and ``Entry`` as the
CAMT.053 fixtures, so one test can feed both formats. Every account number is a public
documentation IBAN or generated at runtime with the fictional bank code ``FAKE`` (constitution P2).
"""

from __future__ import annotations

import textwrap
from decimal import Decimal

from tests.fixtures.synthetic.camt import Entry, Statement

HEADER = ("ABNANL2A", "940", "ABNANL2A")
"""The lines some banks put before the first statement."""


def _day(iso: str) -> str:
    return iso[2:4] + iso[5:7] + iso[8:10]


def _amount(text: str) -> tuple[str, str]:
    value = Decimal(text)
    side = "D" if value < 0 else "C"
    written = str(abs(value))
    return side, written.replace(".", ",") if "." in written else written + ","


def _wrap(text: str, width: int = 65) -> list[str]:
    return [text[i : i + width] for i in range(0, len(text), width)] or [""]


def details(e: Entry, structured: bool = True) -> list[str]:
    """The ``:86:`` lines of an entry: ING-style subfields wrapped at 65 characters, or free
    text split over lines between words."""
    if structured:
        parts = ["/TRTP/SEPA OVERBOEKING"]
        if e.counterparty_iban:
            parts.append(f"/IBAN/{e.counterparty_iban}/BIC/FAKENL2A")
        if e.counterparty is not None:
            parts.append(f"/NAME/{e.counterparty}")
        parts.append(f"/REMI/USTD//{e.description}/EREF/NOTPROVIDED")
        return _wrap("".join(parts))
    words = [w for w in (e.counterparty, e.description) if w]
    return textwrap.wrap("  ".join(words), 30, drop_whitespace=False) or [""]


def _entry(e: Entry, structured: bool, entry_date: bool) -> list[str]:
    side, amount = _amount(e.amount)
    value = _day(e.value or e.booked)
    booked = _day(e.booked)[2:] if entry_date else ""
    lines = [f":61:{value}{booked}{side}{amount}N658NONREF"]
    body = details(e, structured)
    return [*lines, f":86:{body[0]}", *body[1:]]


def statement(s: Statement, structured: bool = True, entry_date: bool = True) -> list[str]:
    """The lines of one statement; ``:25:`` is the IBAN followed by the currency."""
    open_side, opening = _amount(s.opening)
    close_side, closing = _amount(s.closing_text())
    lines = [":20:SYNTH940", f":25:{s.iban}{s.currency}", f":28C:{s.id}"]
    lines.append(f":60F:{open_side}{_day(s.start)}{s.currency}{opening}")
    for e in s.entries:
        if e.status == "BOOK":
            lines += _entry(e, structured, entry_date)
    lines.append(f":62F:{close_side}{_day(s.end)}{s.currency}{closing}")
    return [*lines, "-"]


def mt940(
    *statements: Statement,
    structured: bool = True,
    entry_date: bool = True,
    header: bool = False,
    encoding: str = "utf-8",
) -> bytes:
    """An MT940 file holding ``statements``, with CRLF line ends as banks write them."""
    lines: list[str] = list(HEADER) if header else []
    for s in statements:
        lines += statement(s, structured, entry_date)
    return ("\r\n".join(lines) + "\r\n").encode(encoding)
