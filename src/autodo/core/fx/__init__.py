"""Converting amounts with exchange rates (finance/fx-rates). Pure rules, no I/O.

Rates are quoted per euro (``1 EUR = r X``), so an amount is converted through the euro: divided by
its own currency's rate and multiplied by the target's, the euro's rate being 1 (FX-006). The rate
used for a currency on a date is its latest one dated on or before that date and at most 7 days
before it (FX-007). Everything is ``Decimal`` and integer minor units, rounded once, half to even
(constitution P10).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from autodo.core.ledger.money import exponent
from autodo.ports.fx_rates import Rate

EUR = "EUR"
MAX_AGE = timedelta(days=7)
"""How old a rate may be on the date it converts for (FX-007)."""
OVERLAP = timedelta(days=7)
"""A fetch after the first starts this long before the latest stored rate (FX-003.b)."""
PRECISION = 60


class NoRate(ValueError):
    """A currency without a usable rate on a date. The message is user-facing (FX-007)."""

    def __init__(self, currency: str, day: date) -> None:
        self.currency = currency
        self.day = day
        super().__init__(f"{currency} has no exchange rate within 7 days of {day.isoformat()}")


def usable(rates: Iterable[Rate], day: date) -> Rate | None:
    """The rate that holds on ``day``: the latest dated on or before it and no more than
    :data:`MAX_AGE` before it, the later fetch winning a tie (FX-005.b, FX-007)."""
    found: Rate | None = None
    for r in rates:
        if r.on > day or day - r.on > MAX_AGE:
            continue
        if found is None or (r.on, r.fetch_id) > (found.on, found.fetch_id):
            found = r
    return found


@dataclass(frozen=True, slots=True)
class Conversion:
    minor: int
    currency: str
    rates: tuple[Rate, ...]
    """The rates used, with their dates and source (FX-006)."""


def convert(
    minor: int, source: str, target: str, day: date, rate_for: Callable[[str], Rate | None]
) -> Conversion:
    """``minor`` units of ``source`` in ``target`` on ``day`` (FX-006, FX-007).

    ``rate_for`` gives the usable rate of a currency other than the euro. A currency without one is
    refused with :class:`NoRate`. Converting to the same currency returns the amount unchanged.
    """
    if source == target:
        return Conversion(minor, target, ())
    used: list[Rate] = []

    def per_euro(currency: str) -> Decimal:
        if currency == EUR:
            return Decimal(1)
        found = rate_for(currency)
        if found is None:
            raise NoRate(currency, day)
        used.append(found)
        return found.rate

    divide, multiply = per_euro(source), per_euro(target)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        exact = Decimal(minor).scaleb(exponent(target) - exponent(source)) / divide * multiply
        rounded = exact.quantize(Decimal(1), rounding=ROUND_HALF_EVEN)
    return Conversion(int(rounded), target, tuple(used))


def fetch_start(latest: date | None) -> date | None:
    """Where the next fetch starts: the whole history first, then an overlap (FX-003)."""
    return None if latest is None else latest - OVERLAP


__all__ = ["EUR", "MAX_AGE", "Conversion", "NoRate", "convert", "fetch_start", "usable"]
