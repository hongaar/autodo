"""Preparing a Dutch VAT (BTW) return from documents (accounting/vat-reporting).

Pure functions over small records: VAT lines and their checks (VAT-003, VAT-007), the box
(rubriek) each line counts in (VAT-008, VAT-016), the exact sums and the whole-euro figures
rounded in the filer's favour (VAT-009, VAT-017, VAT-018), and the contributions that explain
each box (VAT-010). Money is integer minor units, rates are integer basis points (P10). Nothing
here files anything (P3).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum

CURRENCY = "EUR"
HIGH_BP = 2100
LOW_BP = 900
MAX_BP = 10000
VATABLE = ("invoice", "receipt")
TIMES = "\N{MULTIPLICATION SIGN}"


class Direction(StrEnum):
    SALES = "sales"
    PURCHASE = "purchase"


class Kind(StrEnum):
    DOMESTIC = "domestic"
    REVERSE_CHARGE = "reverse charge"
    EU = "EU"
    OUTSIDE_EU = "outside EU"


class Length(StrEnum):
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"


@dataclass(frozen=True, slots=True)
class Line:
    """One VAT line of a document (VAT-003)."""

    rate_bp: int
    kind: Kind
    net: int
    vat: int


@dataclass(frozen=True, slots=True)
class VatState:
    """A document's VAT as stored: direction, lines, and why it needs review (VAT-003, VAT-006)."""

    direction: str | None
    lines: tuple[Line, ...]
    review: str | None


# ── amounts and rates as text ───────────────────────────────────────────────
_RATE = re.compile(r"^\s*(\d{1,3})(?:[.,](\d{1,2}))?\s*%?\s*$")


def parse_rate(text: str) -> int:
    """``"21%"``, ``"9"`` or ``"6.5%"`` as basis points; at most 2 decimals, 0% to 100%."""
    found = _RATE.match(text)
    if found is None:
        raise ValueError(f"{text!r} is not a rate such as 21%")
    whole, part = found.group(1), (found.group(2) or "").ljust(2, "0")
    bp = int(whole) * 100 + int(part)
    if bp > MAX_BP:
        raise ValueError(f"{text!r} is more than 100%")
    return bp


def rate_text(rate_bp: int) -> str:
    whole, part = divmod(rate_bp, 100)
    if not part:
        return f"{whole}%"
    return f"{whole}.{part:02d}".rstrip("0") + "%"


def money(minor: int) -> str:
    """Minor units as decimal text with two decimals, ``-60.50`` (no float involved)."""
    sign = "-" if minor < 0 else ""
    whole, cents = divmod(abs(minor), 100)
    return f"{sign}{whole}.{cents:02d}"


def self_assessed(net: int, rate_bp: int) -> int:
    """``net`` times ``rate`` in minor units, rounded half away from zero (VAT-007)."""
    product = abs(net) * rate_bp
    value, rest = divmod(product, MAX_BP)
    if rest * 2 >= MAX_BP:
        value += 1
    return -value if net < 0 else value


def down(minor: int) -> int:
    """The largest whole euro not above ``minor`` cents."""
    return minor // 100


def up(minor: int) -> int:
    """The smallest whole euro not below ``minor`` cents."""
    return -((-minor) // 100)


# ── consistency (VAT-007) ───────────────────────────────────────────────────
def check(lines: Sequence[Line], amount: int | None, currency: str | None) -> str | None:
    """Why ``lines`` don't fit a document of ``amount`` in ``currency``; ``None`` when they do."""
    if currency != CURRENCY:
        return f"the document is in {currency or 'no currency'}; only {CURRENCY} is supported"
    if amount is None:
        return "the document has no amount"
    if not lines:
        return "there are no VAT lines"
    for n, line in enumerate(lines, 1):
        if not 0 <= line.rate_bp <= MAX_BP:
            return f"line {n} has a rate outside 0% to 100%"
        if line.kind is Kind.DOMESTIC:
            expected = self_assessed(line.net, line.rate_bp)
            if abs(line.vat - expected) > 1:
                return (
                    f"line {n}: VAT {money(line.vat)} does not match {money(line.net)}"
                    f" at the rate {rate_text(line.rate_bp)} ({money(expected)})"
                )
        elif line.vat != 0:
            return (
                f"line {n}: a {line.kind} line carries no VAT on the document"
                f" (the buyer or nobody pays it to the seller)"
            )
    total = sum(line.net + line.vat for line in lines)
    if total != amount:
        return f"the lines add up to {money(total)}, the document's amount is {money(amount)}"
    return None


# ── periods (VAT-002) ───────────────────────────────────────────────────────
@dataclass(frozen=True, slots=True)
class Period:
    key: str
    start: date
    end: date
    """The last day of the period."""

    def __contains__(self, day: date) -> bool:
        return self.start <= day <= self.end

    @property
    def label(self) -> str:
        if "-Q" in self.key:
            year, q = self.key.split("-Q")
            return f"Quarter {q} of {year}"
        if "-" in self.key:
            return self.start.strftime("%B %Y")
        return self.key


def _end_of(year: int, month: int) -> date:
    if month == 12:
        return date(year, 12, 31)
    return date.fromordinal(date(year, month + 1, 1).toordinal() - 1)


def period_of(day: date, length: Length) -> Period:
    if length is Length.YEAR:
        return Period(str(day.year), date(day.year, 1, 1), date(day.year, 12, 31))
    if length is Length.QUARTER:
        q = (day.month - 1) // 3 + 1
        first = 3 * q - 2
        return Period(f"{day.year}-Q{q}", date(day.year, first, 1), _end_of(day.year, first + 2))
    return Period(
        f"{day.year}-{day.month:02d}", date(day.year, day.month, 1), _end_of(day.year, day.month)
    )


_KEY = re.compile(r"^(\d{4})(?:-(?:Q([1-4])|(\d{2})))?$")


def parse_period(key: str, length: Length) -> Period:
    """A period key of the given length: ``2027``, ``2027-Q1`` or ``2027-01``."""
    found = _KEY.match(key)
    if found is None:
        raise ValueError(f"{key!r} is not a period")
    year = int(found.group(1))
    if length is Length.YEAR and found.group(2) is None and found.group(3) is None:
        return period_of(date(year, 1, 1), length)
    if length is Length.QUARTER and found.group(2) is not None:
        return period_of(date(year, 3 * int(found.group(2)) - 2, 1), length)
    if length is Length.MONTH and found.group(3) is not None and 1 <= int(found.group(3)) <= 12:
        return period_of(date(year, int(found.group(3)), 1), length)
    raise ValueError(f"{key!r} is not a {length} period")


def recent_periods(today: date, length: Length, count: int = 8) -> list[Period]:
    """The period of ``today`` and the ones before it, newest first."""
    found: list[Period] = []
    current = period_of(today, length)
    while len(found) < count:
        found.append(current)
        current = period_of(date.fromordinal(current.start.toordinal() - 1), length)
    return found


# ── the boxes (VAT-008, VAT-009, VAT-016 to VAT-018) ────────────────────────
LABELS: Mapping[str, str] = {
    "1a": "Sales in the Netherlands at 21%",
    "1b": "Sales in the Netherlands at 9%",
    "1c": "Sales in the Netherlands at other rates, except 0%",
    "1d": "Private use",
    "1e": "Sales at 0%, or with the VAT reverse-charged to the buyer",
    "2a": "Purchases in the Netherlands with the VAT reverse-charged to you",
    "3a": "Supplies of goods to countries outside the EU",
    "3b": "Supplies of goods and services to countries inside the EU",
    "4a": "Purchases of goods and services from countries outside the EU",
    "4b": "Purchases of goods and services from countries inside the EU",
    "5a": "VAT due: the VAT of 1a to 4b",
    "5b": "Input VAT: VAT you paid on purchases and may deduct",
    "5c": "Subtotal: 5a minus 5b",
    "5d": "Reduction under the small business scheme (KOR)",
    "5g": "Total: 5c minus 5d; positive to pay, negative to get back",
}
TURNOVER = ("1a", "1b", "1c", "1d", "1e", "2a", "3a", "3b", "4a", "4b")
"""Boxes with a net amount; rounded down."""
DUE = ("1a", "1b", "1c", "1d", "2a", "4a", "4b")
"""Boxes whose VAT counts in 5a; rounded down."""
CODES = (*TURNOVER, "5a", "5b", "5c", "5d", "5g")


@dataclass(frozen=True, slots=True)
class VatDocument:
    """An invoice or receipt with consistent lines, as the return reads it."""

    item_id: int
    doc_date: date
    counterparty: str | None
    title: str
    direction: Direction
    lines: tuple[Line, ...]


@dataclass(frozen=True, slots=True)
class Entry:
    """An amount a user entered for a period: private use (1d) or a KOR reduction (5d)."""

    net: int
    vat: int
    by: str
    at: datetime


@dataclass(frozen=True, slots=True)
class Contribution:
    """One part of a box: a document's line, or an entry (VAT-010)."""

    code: str
    net: int
    vat: int
    document: VatDocument | None = None
    rate_bp: int | None = None
    computation: str | None = None
    """How self-assessed VAT was computed, ``500.00 [times] 21% = 105.00``."""
    note: str | None = None


@dataclass(frozen=True, slots=True)
class Box:
    code: str
    label: str
    net: int | None
    vat: int | None
    net_whole: int | None
    vat_whole: int | None
    contributions: tuple[Contribution, ...] = ()
    rounding: tuple[str, ...] = ()
    note: str | None = None


@dataclass(frozen=True, slots=True)
class VatReturn:
    boxes: Mapping[str, Box] = field(default_factory=dict[str, Box])

    def __getitem__(self, code: str) -> Box:
        return self.boxes[code]


def _computed(net: int, rate_bp: int) -> tuple[int, str]:
    vat = self_assessed(net, rate_bp)
    return vat, f"{money(net)} {TIMES} {rate_text(rate_bp)} = {money(vat)}"


def contributions(doc: VatDocument) -> list[Contribution]:
    """Where each line of ``doc`` counts (VAT-008, VAT-016)."""
    found: list[Contribution] = []
    for line in doc.lines:
        if doc.direction is Direction.SALES:
            if line.kind is Kind.DOMESTIC:
                if line.rate_bp == 0:
                    found.append(Contribution("1e", line.net, 0, doc, 0))
                    continue
                code = {HIGH_BP: "1a", LOW_BP: "1b"}.get(line.rate_bp, "1c")
                found.append(Contribution(code, line.net, line.vat, doc, line.rate_bp))
            elif line.kind is Kind.REVERSE_CHARGE:
                found.append(Contribution("1e", line.net, 0, doc, line.rate_bp))
            elif line.kind is Kind.EU:
                found.append(Contribution("3b", line.net, 0, doc, line.rate_bp))
            else:
                found.append(Contribution("3a", line.net, 0, doc, line.rate_bp))
            continue
        if line.kind is Kind.DOMESTIC:
            if line.vat:
                found.append(Contribution("5b", 0, line.vat, doc, line.rate_bp))
            continue
        code = {Kind.REVERSE_CHARGE: "2a", Kind.OUTSIDE_EU: "4a", Kind.EU: "4b"}[line.kind]
        vat, how = _computed(line.net, line.rate_bp)
        found.append(Contribution(code, line.net, vat, doc, line.rate_bp, how))
        found.append(Contribution("5b", 0, vat, doc, line.rate_bp, how, f"self-assessed in {code}"))
    return found


def _entered(entry: Entry, what: str) -> str:
    return f"{what} entered by {entry.by} on {entry.at:%Y-%m-%d %H:%M}"


def build(
    documents: Iterable[VatDocument],
    private_use: Entry | None = None,
    reduction: Entry | None = None,
) -> VatReturn:
    """The return from consistent documents and the period's entries (VAT-008, VAT-009)."""
    parts: dict[str, list[Contribution]] = {code: [] for code in CODES}
    for doc in sorted(documents, key=lambda d: (d.doc_date, d.item_id)):
        for part in contributions(doc):
            parts[part.code].append(part)
    if private_use is not None:
        parts["1d"].append(
            Contribution(
                "1d", private_use.net, private_use.vat, note=_entered(private_use, "Private use")
            )
        )
    boxes: dict[str, Box] = {}
    for code in TURNOVER:
        net = sum(p.net for p in parts[code])
        has_vat = code in DUE
        vat = sum(p.vat for p in parts[code]) if has_vat else None
        rounding = [f"{money(net)} rounded down to {down(net)}"]
        if vat is not None:
            rounding.append(f"{money(vat)} rounded down to {down(vat)}")
        boxes[code] = Box(
            code,
            LABELS[code],
            net,
            vat,
            down(net),
            None if vat is None else down(vat),
            tuple(parts[code]),
            tuple(rounding),
        )
    due = sum(boxes[c].vat_whole or 0 for c in DUE)
    due_exact = sum(boxes[c].vat or 0 for c in DUE)
    boxes["5a"] = Box("5a", LABELS["5a"], None, due_exact, None, due)
    deductible = sum(p.vat for p in parts["5b"])
    boxes["5b"] = Box(
        "5b",
        LABELS["5b"],
        None,
        deductible,
        None,
        up(deductible),
        tuple(parts["5b"]),
        (f"{money(deductible)} rounded up to {up(deductible)}",),
    )
    subtotal = due - up(deductible)
    boxes["5c"] = Box("5c", LABELS["5c"], None, due_exact - deductible, None, subtotal)
    entered = 0 if reduction is None else up(reduction.vat)
    cap = max(subtotal, 0)
    applied = min(max(entered, 0), cap)
    note = None
    reduction_parts: tuple[Contribution, ...] = ()
    if reduction is not None:
        reduction_parts = (
            Contribution("5d", 0, reduction.vat, note=_entered(reduction, "Reduction")),
        )
        if applied != entered:
            note = f"The entry of {money(reduction.vat)} was capped at 5c ({cap})."
    boxes["5d"] = Box(
        "5d",
        LABELS["5d"],
        None,
        None if reduction is None else reduction.vat,
        None,
        applied,
        reduction_parts,
        () if reduction is None else (f"{money(reduction.vat)} rounded up to {entered}",),
        note,
    )
    boxes["5g"] = Box("5g", LABELS["5g"], None, None, None, subtotal - applied)
    return VatReturn(boxes)


__all__ = [
    "CODES",
    "CURRENCY",
    "DUE",
    "LABELS",
    "TURNOVER",
    "VATABLE",
    "Box",
    "Contribution",
    "Direction",
    "Entry",
    "Kind",
    "Length",
    "Line",
    "Period",
    "VatDocument",
    "VatReturn",
    "VatState",
    "build",
    "check",
    "contributions",
    "down",
    "money",
    "parse_period",
    "parse_rate",
    "period_of",
    "rate_text",
    "recent_periods",
    "self_assessed",
    "up",
]
