"""What a bank adds to a balance without a transaction (LED-029, LED-038, LED-040).

An account read by a bank connection has a start: a balance and its day. Every balance a fetch
reported since should be that start, the payments since and the interest counted so far. What is
left is the account's difference. It is worked out from what is stored each time, so a payment that
comes late, a statement file or an undo changes it without anything to keep in step. Integer minor
units only (P10).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

PAYMENT, BALANCE = "payment", "balance"
WAYS = (PAYMENT, BALANCE)
"""How interest comes in, as a user said (LED-040, LED-041)."""
YEARLY_PERCENT = 5
GRACE_DAYS = 10
"""Banks catch up after weekends and holidays."""
ASK_AFTER_DAYS = 7
"""How long a difference waits before the account asks what it is (LED-040)."""
LOOK_BACK = timedelta(days=10)
"""How much further back a fetch asks while something may still be explained by a late payment."""


@dataclass(frozen=True, slots=True)
class Reported:
    """A balance a fetch reported; ``row`` is its statement, in the order they came."""

    row: int
    day: date
    minor: int


@dataclass(frozen=True, slots=True)
class Part:
    """A payment, or interest that was counted, with the statement it came with."""

    row: int
    day: date
    minor: int


@dataclass(frozen=True, slots=True)
class Difference:
    minor: int
    """Above zero: the bank has more than the payments explain."""
    since: date


def _rest(start: int, balance: Reported, parts: Sequence[Part], last: bool) -> int:
    """What is left at ``balance``. A payment of its day may have been booked after that fetch;
    for the latest balance everything of that day counts, as a file may bring what was missing."""
    known = (
        p.minor
        for p in parts
        if p.day < balance.day or (p.day == balance.day and (last or p.row <= balance.row))
    )
    return balance.minor - start - sum(known)


def difference(
    start: int, balances: Sequence[Reported], parts: Sequence[Part]
) -> Difference | None:
    """What the latest of ``balances`` (oldest first) holds that nothing explains, and since which
    fetch; ``None`` when it adds up."""
    if not balances:
        return None
    latest = balances[-1]
    left = _rest(start, latest, parts, True)
    if left == 0:
        return None
    since = latest.day
    for b in reversed(balances[:-1]):
        if _rest(start, b, parts, False) == 0:
            break
        since = b.day
    return Difference(left, since)


def fits(minor: int, balance: int, days: int) -> bool:
    """Whether ``minor`` is at most what 5% a year of ``balance`` gives over ``days`` and the days
    of grace, rounded up to a whole cent (LED-038). It may be negative."""
    most = max(balance, 0) * YEARLY_PERCENT * (max(days, 0) + GRACE_DAYS)
    return abs(minor) <= -(-most // (100 * 365))
