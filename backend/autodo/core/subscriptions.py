"""Subscriptions found in payments, without a model (finance/subscriptions, SUB-002, SUB-006).

Pure rules: grouping payments by counterparty, the cadence of a group, the latest run of steady
payments, a price rise, and what a plan costs per month. No IO; amounts are minor units (P10).
"""

from __future__ import annotations

import calendar
import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from statistics import median

from autodo.core.assistant.keys import FactKey, ValueType

MODULE = "subscriptions"
KIND = "subscription"
MONTH, QUARTER, YEAR = "month", "quarter", "year"
CADENCES: dict[str, int] = {MONTH: 30, QUARTER: 91, YEAR: 365}
"""Each cadence and its length in days; the median gap picks one (SUB-002)."""
MONTHS: dict[str, int] = {MONTH: 1, QUARTER: 3, YEAR: 12}
WEEK = 7
"""Weekly payments are recognised only to be left out (groceries and the like)."""
TOLERANCE_PCT = 20
"""Each gap within this share of the cadence's length; each amount within it of the latest."""
RISE_PCT = 5
"""A newest payment more than this share above the one before has gone up (SUB-006)."""
MIN_PAYMENTS = 3
MIN_YEARLY = 2

ACTIVE, STOPPED, DISMISSED = "active", "stopped", "dismissed"
STATES = (ACTIVE, STOPPED, DISMISSED)
PAPER, USER = "paper", "user"

CANCEL_BY = "subscription.cancel_by"
RENEWS_ON = "subscription.renews_on"
CANCEL_KEY = FactKey(
    CANCEL_BY,
    ValueType.DATE,
    lead_days=30,
    module=MODULE,
    label="Last day to cancel",
    dutch="Laatste dag om op te zeggen",
)
RENEW_KEY = FactKey(
    RENEWS_ON,
    ValueType.DATE,
    lead_days=14,
    module=MODULE,
    label="Decide on renewal",
    dutch="Beslissen over verlengen",
)
FIXED_UNTIL = "contract.fixed_until"
DEVICE_PAID_OFF = "contract.device_paid_off"
COMPARE_KEY = FactKey(
    FIXED_UNTIL,
    ValueType.DATE,
    lead_days=60,
    module=MODULE,
    label="Compare offers",
    dutch="Aanbiedingen vergelijken",
)
DEVICE_KEY = FactKey(
    DEVICE_PAID_OFF,
    ValueType.DATE,
    lead_days=30,
    module=MODULE,
    label="Phone paid off, consider SIM-only",
    dutch="Toestel afbetaald, denk aan sim-only",
)
KEYS = (CANCEL_KEY, RENEW_KEY, COMPARE_KEY, DEVICE_KEY)
UTILITY_KINDS = ("energy", "phone", "internet")
ENERGY, PHONE, RENEWS = "energy", "phone", "renews"

_NOT_LETTERS = re.compile(r"[^a-z ]+")


def clean_name(name: str | None) -> str:
    """A name ignoring case, digits and punctuation: ``Example-Gym 042`` → ``example gym``."""
    return " ".join(_NOT_LETTERS.sub(" ", (name or "").casefold()).split())


def group_key(name: str | None, iban: str | None) -> str | None:
    """The key payments are grouped by: the payee's IBAN, else its cleaned name (SUB-002)."""
    if iban and iban.strip():
        return "iban:" + "".join(iban.split()).upper()
    cleaned = clean_name(name)
    return f"name:{cleaned}" if cleaned else None


@dataclass(frozen=True, slots=True)
class Payment:
    """One outgoing payment, its amount as a positive number of minor units."""

    item_id: int
    booked: date
    minor: int
    currency: str
    name: str
    """The payee (LED-031), and its own account if the bank gave it."""
    iban: str | None
    bank_key: str | None = None
    """The key of the other side as the bank named it."""


@dataclass(frozen=True, slots=True)
class Found:
    """A group of payments that is a subscription: its latest steady run."""

    key: str
    name: str
    cadence: str
    currency: str
    minor: int
    previous: int | None
    """The payment before the newest, for a rise (SUB-006)."""
    first: date
    last: date
    payments: tuple[Payment, ...]
    """The run, newest first."""


def _within(value: float, target: float) -> bool:
    return abs(value - target) * 100 <= target * TOLERANCE_PCT


def _cadence(gaps: Sequence[int]) -> str | None:
    middle = median(gaps)
    if _within(middle, WEEK):
        return None
    for cadence, days in CADENCES.items():
        if _within(middle, days):
            return cadence
    return None


def _run(newest_first: Sequence[Payment], cadence: str) -> list[Payment]:
    """The newest payments whose gaps fit the cadence and whose amounts are near the latest."""
    days = CADENCES[cadence]
    latest = newest_first[0]
    run = [latest]
    for payment in newest_first[1:]:
        gap = (run[-1].booked - payment.booked).days
        if not _within(gap, days) or not _within(payment.minor, latest.minor):
            break
        run.append(payment)
    return run


def find(payments: Sequence[Payment]) -> list[Found]:
    """The subscriptions in one account's outgoing payments (SUB-002)."""
    groups: dict[tuple[str, str], list[Payment]] = defaultdict(list)
    for payment in payments:
        key = group_key(payment.name, payment.iban)
        if key is not None and payment.minor > 0:
            groups[(key, payment.currency)].append(payment)
    found: list[Found] = []
    for (key, currency), group in sorted(groups.items()):
        newest_first = sorted(group, key=lambda p: (p.booked, p.item_id), reverse=True)
        if len(newest_first) < MIN_YEARLY:
            continue
        gaps = [(a.booked - b.booked).days for a, b in pairwise(newest_first)]
        cadence = _cadence(gaps)
        if cadence is None:
            continue
        run = _run(newest_first, cadence)
        if len(run) < (MIN_YEARLY if cadence == YEAR else MIN_PAYMENTS):
            continue
        found.append(
            Found(
                key,
                run[0].name,
                cadence,
                currency,
                run[0].minor,
                run[1].minor,
                run[-1].booked,
                run[0].booked,
                tuple(run),
            )
        )
    return found


def is_new(payments: Sequence[Payment], key: str, cadence: str, added: date) -> bool:
    """A group that began while its account was here (SUB-005): its first payment is not before the
    day the account was added, and the account holds an older payment from more than one period
    before it. Without that, the first payment may only be where the history starts."""
    first = min((p.booked for p in payments if group_key(p.name, p.iban) == key), default=None)
    if first is None or first < added:
        return False
    history = (first - min(p.booked for p in payments)).days
    return history * 100 > CADENCES[cadence] * (100 + TOLERANCE_PCT)


def went_up(previous: int | None, latest: int) -> bool:
    """More than 5% above the payment before (SUB-006)."""
    return previous is not None and latest * 100 > previous * (100 + RISE_PCT)


def per_month(minor: int, cadence: str) -> int:
    """What a plan costs per month, rounded to whole minor units (SUB-008)."""
    months = MONTHS[cadence]
    return (minor + months // 2) // months


def next_date(last: date, cadence: str) -> date:
    """The day the next payment is expected: the latest plus the cadence, in calendar months."""
    months = last.month - 1 + MONTHS[cadence]
    year, month = last.year + months // 12, months % 12 + 1
    return date(year, month, min(last.day, calendar.monthrange(year, month)[1]))


def deadline(
    cadence: str, state: str, cancel_by: date | None, renews_on: date | None
) -> tuple[str, date] | None:
    """The date fact a plan keeps: none when monthly or not active; Cancel by before Renews on
    (SUB-004)."""
    if cadence == MONTH or state != ACTIVE:
        return None
    if cancel_by is not None:
        return CANCEL_BY, cancel_by
    if renews_on is not None:
        return RENEWS_ON, renews_on
    return None


def anniversary(day: date, year: int) -> date:
    """``day`` in ``year``; 29 February becomes the 28th in a year without it."""
    return date(year, day.month, min(day.day, calendar.monthrange(year, day.month)[1]))


def compare_on(
    kind: str | None,
    fixed_until: date | None,
    after_term: str | None,
    today: date,
    current: date | None,
) -> date | None:
    """When an energy, phone or internet plan's Compare offers falls (SUB-013): the end of its
    fixed term while that is ahead, or kept once set; for energy that runs on after its term, the
    next anniversary of the term's end that is ahead. ``None`` for other plans."""
    if kind not in UTILITY_KINDS or fixed_until is None:
        return None
    if fixed_until >= today or current == fixed_until:
        return fixed_until
    if kind != ENERGY or after_term == RENEWS:
        return None
    year = today.year
    while anniversary(fixed_until, year) < today:
        year += 1
    return anniversary(fixed_until, year)


def paid_off_on(
    kind: str | None, device_paid_off: date | None, today: date, current: date | None
) -> date | None:
    """The day a phone's handset is paid off, while it is ahead or once set (SUB-014)."""
    if kind != PHONE or device_paid_off is None:
        return None
    if device_paid_off >= today or current == device_paid_off:
        return device_paid_off
    return None
