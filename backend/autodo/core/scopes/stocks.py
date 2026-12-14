"""An area's paper stock (SCP-010). Only how an area is drawn depends on it."""

from __future__ import annotations

from collections.abc import Iterable

STOCKS = ("mint", "sky", "butter", "lilac")
"""The stocks an area can have, in the order new areas get them. Pink belongs to All areas."""


class StockRejected(Exception):
    """A stock that an area may not have. The message is user-facing."""


def next_stock(used: Iterable[str | None]) -> str:
    """The first stock no other area uses, else ``mint`` again."""
    taken = set(used)
    return next((s for s in STOCKS if s not in taken), STOCKS[0])


def check_stock(stock: str) -> str:
    if stock not in STOCKS:
        raise StockRejected(f"an area's paper is one of {', '.join(STOCKS)}")
    return stock
