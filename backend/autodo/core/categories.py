"""Categories of payments and what went out per month (finance/categorisation and budgeting).

Pure rules: which category a payment gets without a model (CAT-002), the spending of a calendar
month per category with what is usual (BUD-001), and what is left of a limit (BUD-002). No IO;
amounts are minor units (P10). Categories are data (CAT-001): nothing here looks at a category's
name, only at its key.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from autodo.core.subscriptions import clean_name

MODULE = "categories"
NAME_MAX = 40
BATCH = 50
"""Payments per ``ledger.categorise`` request (CAT-003)."""
USUAL_MONTHS = 3
"""What is usual is the mean over this many calendar months before (BUD-001)."""

FIXED: tuple[tuple[str, str], ...] = (
    ("housing", "Housing"),
    ("energy", "Energy and water"),
    ("phone", "Phone and internet"),
    ("groceries", "Groceries"),
    ("eating_out", "Eating out"),
    ("transport", "Transport"),
    ("insurance", "Insurance"),
    ("health", "Health"),
    ("children", "Children"),
    ("shopping", "Shopping"),
    ("leisure", "Leisure"),
    ("taxes", "Taxes"),
    ("gifts", "Gifts and giving"),
    ("office", "Office and supplies"),
    ("software", "Software and services"),
    ("other", "Other"),
)
"""The spending categories a new instance starts with, by key (CAT-001)."""
INCOME, OWN = "income", "own"
APART: tuple[tuple[str, str], ...] = ((INCOME, "Income"), (OWN, "Between your accounts"))
"""Categories that never count as spending (CAT-001)."""

FIXED_ORIGIN, MODEL_ORIGIN, USER_ORIGIN = "fixed", "model", "user"
SOURCES = ("own", "rule", "plan", "income", "model", "user")
CHOSEN = ("user", "rule")
"""Sources that follow what a user said, which autodo never overrides (CAT-004, CAT-006)."""
PLAN_KINDS: Mapping[str, str] = {
    "energy": "energy",
    "phone": "phone",
    "internet": "phone",
    "insurance": "insurance",
}
"""The category of a payment of a plan, by the plan's kind (CAT-002, SUB-011)."""


class CategoryRejected(Exception):
    """A category a user may not add. The message is user-facing."""


def check_name(raw: str) -> str:
    name = " ".join(str(raw or "").split())
    if not name:
        raise CategoryRejected("a category needs a name")
    if len(name) > NAME_MAX:
        raise CategoryRejected(f"a category name has at most {NAME_MAX} characters")
    return name


def name_key(name: str) -> str:
    """The key a category made by a user or the model is known by: its name, ignoring case."""
    return "my:" + " ".join(name.casefold().split())


def rule_keys(name: str | None, iban: str | None) -> list[str]:
    """The keys a remembered choice is found by, IBAN first, then the name (CAT-002, CAT-004)."""
    keys: list[str] = []
    if iban and iban.strip():
        keys.append("iban:" + "".join(iban.split()).upper())
    cleaned = clean_name(name)
    if cleaned:
        keys.append(f"name:{cleaned}")
    return keys


@dataclass(frozen=True, slots=True)
class Payment:
    """A transaction as the rules see it."""

    item_id: int
    minor: int
    """Signed: below zero goes out."""
    counterparty: str | None
    counterparty_iban: str | None
    plan_kind: str | None = None
    """The kind of the plan it is a payment of, if any (SUB-011)."""
    moved: bool = False
    """A move between own accounts that has no IBAN to show it (CAT-006)."""
    earned: bool = False
    """Interest or a dividend, by what its source says (CAT-007)."""


def to_own(iban: str | None, own_ibans: Iterable[str]) -> bool:
    """Whether a payee's IBAN is one of the user's own accounts (CAT-002)."""
    own = {"".join(i.split()).upper() for i in own_ibans}
    return "".join((iban or "").split()).upper() in own


def place(
    payment: Payment, own_ibans: Iterable[str], rules: Mapping[str, str]
) -> tuple[str, str] | None:
    """The category key and source the first rule gives, or ``None`` for the model (CAT-002,
    CAT-006, CAT-007)."""
    if to_own(payment.counterparty_iban, own_ibans):
        return OWN, "own"
    for key in rule_keys(payment.counterparty, payment.counterparty_iban):
        if key in rules:
            return rules[key], "rule"
    if payment.moved:
        return OWN, "own"
    if payment.earned:
        return INCOME, "income"
    kind = payment.plan_kind
    if payment.minor < 0 and kind is not None and kind in PLAN_KINDS:
        return PLAN_KINDS[kind], "plan"
    if payment.minor > 0:
        return INCOME, "income"
    return None


def month_of(day: date) -> tuple[int, int]:
    return day.year, day.month


def months_before(day: date, count: int) -> list[tuple[int, int]]:
    """The ``count`` calendar months before the one ``day`` is in, nearest first."""
    year, month = day.year, day.month
    found: list[tuple[int, int]] = []
    for _ in range(count):
        month -= 1
        if month == 0:
            year, month = year - 1, 12
        found.append((year, month))
    return found


@dataclass(frozen=True, slots=True)
class Spent:
    """One payment that went out, as spending sees it."""

    booked: date
    minor: int
    """Positive: what went out."""
    category: str | None
    """The category key; ``None`` is not sorted yet."""


@dataclass(frozen=True, slots=True)
class Line:
    """A category's spending this month (BUD-001)."""

    category: str | None
    minor: int
    usual: int | None


def spending(paid: Sequence[Spent], today: date, apart: Iterable[str]) -> list[Line]:
    """This month's spending per category, largest first, each with its usual amount (BUD-001)."""
    skip = set(apart)
    now = month_of(today)
    before = set(months_before(today, USUAL_MONTHS))
    this: dict[str | None, int] = {}
    earlier: dict[str | None, dict[tuple[int, int], int]] = {}
    for p in paid:
        if p.category in skip or p.minor <= 0:
            continue
        month = month_of(p.booked)
        if month == now and p.booked <= today:
            this[p.category] = this.get(p.category, 0) + p.minor
        elif month in before:
            per = earlier.setdefault(p.category, {})
            per[month] = per.get(month, 0) + p.minor
    lines: list[Line] = []
    for category, minor in this.items():
        months = earlier.get(category, {})
        usual = round(sum(months.values()) / len(months)) if months else None
        lines.append(Line(category, minor, usual))
    return sorted(lines, key=lambda line: (-line.minor, line.category or "~"))


@dataclass(frozen=True, slots=True)
class Left:
    """What is left of a limit this month, or how far it is over (BUD-002)."""

    limit: int
    left: int
    """Below zero: over by that much."""

    @property
    def over(self) -> bool:
        return self.left < 0


def left_of(limit: int, spent: int) -> Left:
    return Left(limit, limit - spent)


def pressing(lefts: Mapping[str, Left]) -> tuple[str, Left] | None:
    """The limit the sentence names: furthest over, else the one with least left (BUD-003)."""
    if not lefts:
        return None
    over = [(k, v) for k, v in lefts.items() if v.over]
    if over:
        return min(over, key=lambda kv: (kv[1].left, kv[0]))
    return min(lefts.items(), key=lambda kv: (kv[1].left, kv[0]))
