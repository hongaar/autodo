"""Categories of payments and monthly limits as the store holds them (finance/categorisation
CAT-001, finance/budgeting BUD-002)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Category:
    id: int
    key: str
    """``groceries`` for a fixed one; ``my:<name>`` for one a user or the model added."""
    name: str
    origin: str
    """``fixed``, ``model`` or ``user``."""
    spending: bool
    made_on: date


@dataclass(frozen=True, slots=True)
class Placed:
    """A transaction's category and why it is there (CAT-002, CAT-003, CAT-004)."""

    item_id: int
    category_id: int
    source: str
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class Limit:
    """A monthly limit for one category in one area (BUD-002)."""

    scope_id: int
    category_id: int
    minor: int
    currency: str
