"""Exchange rates: where they come from and how they are kept (finance/fx-rates).

A rate is how much of a currency one euro buys on a reference date, as the exact decimal its source
publishes (FX-005, constitution P10). A rate source fetches rates from one declared host (FX-002).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Rate:
    """One euro is worth ``rate`` of ``currency`` on ``on``, according to ``source``."""

    currency: str
    on: date
    rate: Decimal
    source: str
    fetch_id: int = 0
    """The fetch the rate came from; of two rates for one currency and date, the later fetch's
    wins (FX-005.b)."""


@dataclass(frozen=True, slots=True)
class Fetched:
    """What a fetch read: the answer as received, and the rates in it."""

    body: bytes
    start: date
    rates: tuple[tuple[str, date, Decimal], ...]


@dataclass(frozen=True, slots=True)
class Fetch:
    """A recorded fetch (FX-003, FX-004)."""

    id: int
    started_at: datetime
    finished_at: datetime
    ok: bool
    reason: str
    start: date | None
    end: date | None
    added: int
    size: int


class FetchFailed(Exception):
    """A fetch that got no usable answer. The message is user-facing and names the reason."""


class RateSource(Protocol):
    name: str
    """The source as rates name it, ``ECB``."""
    host: str
    """The one host the source declares (FX-001, constitution P1)."""
    version: str

    def fetch(self, since: date | None) -> Fetched:
        """The rates of every currency from ``since`` on, or the whole history for ``None``."""
        ...
