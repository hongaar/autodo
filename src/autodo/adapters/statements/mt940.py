"""MT940 statement files (sources/mt940, SMT-001, SMT-002).

Reads SWIFT MT940 customer statements as Dutch and other banks export them: per statement the
account's IBAN (``:25:``), number (``:28C:``), booked opening and closing balances (``:60F:``,
``:62F:``) and the entries (``:61:``) with their details (``:86:``). Every entry is booked: MT940
has no pending entries. Entries carry no reference, so the ledger knows them by fingerprint
(ledger-mt940 design D2). The source reads bytes only and never reaches the network.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from autodo.core.ledger.money import MoneyRejected, to_minor
from autodo.ports.statements import Balance, Entry, Statement, StatementError

NAME = "mt940"
VERSION = "mt940-1"
LABEL = "MT940"

_TAG = re.compile(r"^:(\d{2}[A-Z]?):(.*)$")
_SNIFF_20 = re.compile(rb"(?m)^\s*:20:")
_SNIFF_25 = re.compile(rb"(?m)^\s*:25:")
_IBAN = re.compile(r"^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$")
_BALANCE = re.compile(r"^([CD])(\d{6})([A-Z]{3})(\d+,\d*)$")
_LINE61 = re.compile(r"^(?P<value>\d{6})(?P<entry>\d{4})?(?P<side>RC|RD|C|D)?(?P<rest>.*)$")
_AMOUNT = re.compile(r"^[A-Z]?(\d+,\d*)")
_KEYS = (
    "TRTP|IBAN|BIC|NAME|REMI|EREF|MARF|CSID|CNTP|ORDP|BENM|ID|ADDR|PURP|ULTC|ULTD|SVCL|RTRN|"
    "ACCW|CREF|IREF|PREF|OCMT|CHGS|EXCH|ISDT|PREF"
)
_SUBFIELD = re.compile(rf"/({_KEYS})/")


@dataclass
class _Raw:
    """One statement's fields in file order; ``:86:`` after a ``:61:`` belongs to it."""

    fields: list[tuple[str, list[str]]] = field(default_factory=list[tuple[str, list[str]]])


def _text(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1")
    return text.removeprefix("﻿")


def _split(text: str) -> list[_Raw]:
    statements: list[_Raw] = []
    current: _Raw | None = None
    open_field = False
    for line in text.splitlines():
        line = line.rstrip()
        found = _TAG.match(line.strip())
        if found:
            tag, value = found.group(1), found.group(2)
            if tag == "20" or current is None:
                current = _Raw()
                statements.append(current)
            current.fields.append((tag, [value]))
            open_field = True
        elif line.strip() in ("-", "-}") or line.lstrip().startswith("{"):
            open_field = False  # a trailer or a SWIFT block header ends the field
        elif open_field and current is not None:
            current.fields[-1][1].append(line)
        # else: a header line outside any statement
    return statements


def _yymmdd(raw: str, what: str) -> date:
    try:
        return date(2000 + int(raw[0:2]), int(raw[2:4]), int(raw[4:6]))
    except ValueError:
        raise StatementError(f"{what} has a date “{raw}” that is not a date") from None


def _minor(amount: str, currency: str, what: str) -> int:
    try:
        return to_minor(amount.replace(",", ".").rstrip("."), currency)
    except MoneyRejected as exc:
        raise StatementError(f"{what}: {exc}") from None


def _balance(lines: list[str] | None, what: str) -> Balance:
    if lines is None:
        raise StatementError(f"{what} is missing")
    found = _BALANCE.match("".join(lines).replace(" ", ""))
    if found is None:
        raise StatementError(f"{what} cannot be read")
    side, day, currency, amount = found.groups()
    minor = _minor(amount, currency, what)
    return Balance(-minor if side == "D" else minor, currency, _yymmdd(day, what))


def _account(raw: str, currency: str, label: str) -> str:
    text = re.sub(r"[\s/]", "", raw).upper()
    if text.endswith(currency) and _IBAN.match(text[: -len(currency)]):
        text = text[: -len(currency)]
    if not _IBAN.match(text):
        raise StatementError(f"the account of {label} ({raw.strip()}) is not an IBAN")
    return text


def _collapse(text: str) -> str:
    return " ".join(text.split())


def _details(lines: list[str]) -> tuple[str | None, str | None, str]:
    """Counterparty, counterparty IBAN and description from ``:86:`` (design D3)."""
    stripped = [line.strip() for line in lines]
    joined = "".join(stripped)
    marks = list(_SUBFIELD.finditer(joined))
    if not joined.startswith("/") or not marks:
        return None, None, _collapse(" ".join(stripped))
    sub: dict[str, str] = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(joined)
        sub.setdefault(m.group(1), joined[m.end() : end].strip("/").strip())
    cntp = [p.strip() for p in sub.get("CNTP", "").split("/")]
    name = sub.get("NAME") or (cntp[2] if len(cntp) > 2 else "") or None
    iban = (sub.get("IBAN") or cntp[0]).replace(" ", "").upper()
    remi = sub.get("REMI", "")
    if remi.startswith("USTD"):
        remi = remi.removeprefix("USTD").lstrip("/")
    elif remi.startswith("STRD"):
        remi = [p for p in remi.split("/") if p][-1]
    description = _collapse(remi) if remi else _collapse(" ".join(stripped))
    return (
        _collapse(name) if name else None,
        iban if _IBAN.match(iban) else None,
        description,
    )


def _booking(value: date, mmdd: str | None, what: str) -> date:
    if not mmdd:
        return value
    month, day = int(mmdd[:2]), int(mmdd[2:])
    year = value.year
    if month - value.month > 6:
        year -= 1
    elif value.month - month > 6:
        year += 1
    try:
        return date(year, month, day)
    except ValueError:
        raise StatementError(f"{what} has a booking date “{mmdd}” that is not a date") from None


class Mt940Source:
    """The MT940 :class:`~autodo.ports.statements.StatementSource`."""

    name = NAME
    version = VERSION
    label = LABEL

    def recognises(self, data: bytes) -> bool:
        head = data[:65536]
        return bool(_SNIFF_20.search(head) and _SNIFF_25.search(head))

    def read(self, data: bytes) -> list[Statement]:
        raws = [r for r in _split(_text(data)) if r.fields]
        if not raws or not any(t == "20" for r in raws for t, _ in r.fields):
            raise StatementError("the file is not an MT940 statement")
        out: list[Statement] = []
        position = 0
        for number, raw in enumerate(raws, 1):
            parsed, position = self._statement(raw, number, position)
            out.append(parsed)
        return out

    def _statement(self, raw: _Raw, number: int, position: int) -> tuple[Statement, int]:
        first: dict[str, list[str]] = {}
        for tag, lines in raw.fields:
            first.setdefault(tag, lines)
        sid = _collapse(" ".join(first.get("28C") or first.get("20") or [str(number)]))
        label = f"statement {sid or number}"
        opening = _balance(first.get("60F") or first.get("60M"), f"the opening balance of {label}")
        closing = _balance(first.get("62F") or first.get("62M"), f"the closing balance of {label}")
        ccy = opening.currency
        if closing.currency != ccy:
            raise StatementError(f"the balances of {label} are in different currencies")
        if "25" not in first:
            raise StatementError(f"{label} has no account")
        iban = _account(" ".join(first["25"]), ccy, label)
        entries: list[Entry] = []
        for i, (tag, lines) in enumerate(raw.fields):
            if tag != "61":
                continue
            position += 1
            after = raw.fields[i + 1] if i + 1 < len(raw.fields) else None
            info = after[1] if after is not None and after[0] == "86" else []
            entries.append(self._entry(lines[0], info, position, ccy))
        statement = Statement(
            iban, ccy, sid, opening.on, closing.on, opening, closing, tuple(entries)
        )
        return statement, position

    def _entry(self, line: str, info: list[str], position: int, ccy: str) -> Entry:
        what = f"entry {position}"
        found = _LINE61.match(line.strip())
        if found is None:
            raise StatementError(f"{what} has no date")
        side = found.group("side")
        if side is None:
            raise StatementError(f"{what} is neither a credit nor a debit")
        amount = _AMOUNT.match(found.group("rest"))
        if amount is None:
            raise StatementError(f"{what} has no amount")
        minor = _minor(amount.group(1), ccy, what)
        debit = side in ("D", "RC")
        value = _yymmdd(found.group("value"), what)
        counterparty, counterparty_iban, description = _details(info)
        return Entry(
            position,
            _booking(value, found.group("entry"), what),
            value,
            -minor if debit else minor,
            ccy,
            counterparty,
            counterparty_iban,
            description,
            None,
        )
