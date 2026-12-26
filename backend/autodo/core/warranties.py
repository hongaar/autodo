"""Warranties: the day a thing was bought and the day its warranty ends (WRT).

A receipt for something that lasts is its proof of purchase. Its thing holds two dates, both
plain facts without a deadline rule, so no todo is made for them (WRT-001). When the paper states
no end, the warranty runs two years from the day of purchase, the EU legal minimum (WRT-005).
"""

from __future__ import annotations

from datetime import date

from autodo.core.assistant.keys import FactKey, ValueType

MODULE = "warranties"
BOUGHT_ON = "warranty.bought_on"
UNTIL = "warranty.until"
KEYS: tuple[FactKey, ...] = (
    FactKey(BOUGHT_ON, ValueType.DATE, module=MODULE, label="Bought on", dutch="Gekocht op"),
    FactKey(
        UNTIL, ValueType.DATE, module=MODULE, label="Under warranty until", dutch="Garantie tot"
    ),
)
BY_LAW_YEARS = 2
FLOOR_CURRENCY = "EUR"
FLOOR_MINOR = 5000
"""A purchase below € 50 makes no thing (WRT-002); another currency has no floor."""
DEFAULT_KIND = "thing"
PURCHASES = ("invoice", "receipt")
MANUAL = "manual"


def by_law(bought: date) -> date:
    """Two years after the purchase; 29 February gives 28 February (WRT-005.a)."""
    year = bought.year + BY_LAW_YEARS
    try:
        return bought.replace(year=year)
    except ValueError:
        return date(year, 2, 28)


def counts(amount_minor: int | None, currency: str | None) -> bool:
    """Whether a purchase is worth a thing: € 50 or more, or any amount in another currency."""
    if amount_minor is None or currency is None:
        return False
    return currency != FLOOR_CURRENCY or amount_minor >= FLOOR_MINOR
