"""Money: fetching exchange rates (FX-001)."""

from __future__ import annotations

from autodo.core.settings import Definition, Kind
from autodo.fx_rates import ENABLED
from autodo.settings import Entry
from autodo.settings.backings import Stored

SETTINGS = [
    Entry(
        Definition(
            "money.exchange_rates",
            Kind.SWITCH,
            False,
            "Money",
            "Fetch exchange rates",
            "Daily rates from the ECB, to show amounts in other currencies.",
        ),
        Stored(ENABLED),
    ),
]
