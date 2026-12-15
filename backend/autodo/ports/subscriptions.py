"""What the subscriptions store holds (finance/subscriptions SUB-001); money in minor units."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from typing import Any


@dataclass(frozen=True, slots=True)
class Subscription:
    item_id: int
    scope_id: int
    name: str
    """The counterparty, as its latest payment names it; the item's title."""
    account_id: int
    key: str
    """The group key: ``iban:<IBAN>`` or ``name:<cleaned name>`` (SUB-002)."""
    cadence: str
    minor: int
    currency: str
    previous: int | None
    first_paid: date
    last_paid: date
    state: str
    renews_on: date | None = None
    renews_from: str | None = None
    cancel_by: date | None = None
    cancel_from: str | None = None
    todo_asked: bool = False
    rise_asked: int | None = None
    """The amount a price-rise question was raised for (SUB-006)."""
    fact_item: int | None = None
    """The date fact it keeps for a deadline (SUB-004)."""

    def changed(self, **values: Any) -> Subscription:
        return replace(self, **values)
