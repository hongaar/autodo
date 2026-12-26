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
    account_id: int | None
    """The account it is paid from; ``None`` for a plan made from a paper before any payment
    (SUB-012)."""
    key: str
    """The group key: ``iban:<IBAN>`` or ``name:<cleaned name>`` (SUB-002)."""
    cadence: str
    minor: int
    currency: str
    previous: int | None
    first_paid: date | None
    last_paid: date | None
    state: str
    renews_on: date | None = None
    renews_from: str | None = None
    cancel_by: date | None = None
    cancel_from: str | None = None
    todo_asked: bool = False
    """Whether it was looked at for its one todo, made only for a new one (SUB-005)."""
    rise_asked: int | None = None
    """The amount a price-rise question was raised for (SUB-006)."""
    fact_item: int | None = None
    """The date fact it keeps for a deadline (SUB-004)."""
    kind: str | None = None
    """Its contract's kind, when a contract or policy joined it (SUB-011)."""
    fixed_until: date | None = None
    fixed_from: str | None = None
    notice: str | None = None
    after_term: str | None = None
    """``monthly`` or ``renews``: what follows the fixed term."""
    device_paid_off: date | None = None
    device_from: str | None = None
    compare_fact: int | None = None
    """The fact ``contract.fixed_until`` it keeps for Compare offers (SUB-013)."""
    device_fact: int | None = None
    """The fact ``contract.device_paid_off`` it keeps (SUB-014)."""

    @property
    def title(self) -> str:
        """The item's title: ``<counterparty>, <kind>`` for an energy, phone or internet plan, so
        its deadline todos say what it is (SUB-013, TSK-004)."""
        if self.kind in ("energy", "phone", "internet"):
            return f"{self.name}, {self.kind}"
        return self.name

    def changed(self, **values: Any) -> Subscription:
        return replace(self, **values)
