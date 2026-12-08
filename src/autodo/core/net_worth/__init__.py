"""Net worth: what a scope owns and owes on a date, and its pensions (finance/net-worth).

Pure rules, no I/O. A holding's value on a date is its latest valuation dated on or before that
date, the one recorded last winning a tie (NW-002). Totals are kept per currency in integer minor
units here; a converted total is computed apart, from exchange rates (NW-004, NW-009, P10).
Pensions are shown apart and never counted in the totals (NW-006).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol

ASSET = "asset"
LIABILITY = "liability"
PENSION = "pension"
KINDS = (ASSET, LIABILITY, PENSION)
"""The kinds of holding (NW-001)."""

HOLDING_KIND = "holding"
"""The item kind of a holding (NW-001, constitution P11)."""

STALE_AFTER = timedelta(days=365)
"""A value or balance dated longer before the page's date than this is marked stale (NW-008.b)."""

MAX_NAME = 120


class Dated(Protocol):
    @property
    def on(self) -> date: ...

    @property
    def id(self) -> int: ...


def value_on[T: Dated](valuations: Iterable[T], day: date) -> T | None:
    """The valuation that holds on ``day``: the latest dated on or before it; of several on that
    date, the one recorded last (the highest id) (NW-002.a/b)."""
    found: T | None = None
    for v in valuations:
        if v.on > day:
            continue
        if found is None or (v.on, v.id) > (found.on, found.id):
            found = v
    return found


def is_stale(on: date, day: date) -> bool:
    """Whether a value dated ``on`` is more than 365 days older than ``day`` (NW-008.b)."""
    return day - on > STALE_AFTER


@dataclass(frozen=True, slots=True)
class Totals:
    """One currency's totals in minor units (NW-004)."""

    currency: str
    assets: int
    liabilities: int

    @property
    def net(self) -> int:
        return self.assets - self.liabilities


def totals(amounts: Iterable[tuple[str, int]]) -> list[Totals]:
    """Per currency, sorted by code: a positive signed amount is an asset, a negative one a
    liability (NW-003, NW-004). Integers only; nothing is converted."""
    assets: dict[str, int] = {}
    owed: dict[str, int] = {}
    for currency, signed in amounts:
        assets.setdefault(currency, 0)
        owed.setdefault(currency, 0)
        if signed >= 0:
            assets[currency] += signed
        else:
            owed[currency] -= signed
    return [Totals(c, assets[c], owed[c]) for c in sorted(assets)]


def payouts(amounts: Sequence[tuple[str, int]]) -> list[tuple[str, int]]:
    """The expected yearly pension payouts per currency, sorted by code (NW-006)."""
    found: dict[str, int] = {}
    for currency, minor in amounts:
        found[currency] = found.get(currency, 0) + minor
    return sorted(found.items())


def signed(kind: str, minor: int) -> int:
    """A holding's value as it counts: a liability's amount owed counts negative (NW-002)."""
    return -minor if kind == LIABILITY else minor


__all__ = [
    "ASSET",
    "HOLDING_KIND",
    "KINDS",
    "LIABILITY",
    "MAX_NAME",
    "PENSION",
    "STALE_AFTER",
    "Totals",
    "is_stale",
    "payouts",
    "signed",
    "totals",
    "value_on",
]
