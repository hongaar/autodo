"""The write lease (spec STO-003, ADR 0007). Step 1 knows only the permanent lease."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

SINGLE_INSTANCE_TEXT = "this instance holds the write lease (single instance)"

StandingCode = Literal["single", "holder", "claiming", "forked", "reader", "reader_of"]


@dataclass(frozen=True, slots=True)
class Standing:
    """Where this instance stands with the lease, for the app to say in the page's language."""

    code: StandingCode
    user: str | None = None
    """For ``reader_of``: who makes changes, when known."""
    machine: str | None = None
    """For ``reader_of``: on which computer."""
    heartbeat: datetime | None = None
    """For ``reader_of``: the holder's last heartbeat."""


class Lease(Protocol):
    def holds_lease(self) -> bool: ...
    def describe(self) -> str: ...
    def standing(self) -> Standing: ...


class PermanentLease:
    """An instance on a local backend is the permanent holder of its own lease (STO-003)."""

    def holds_lease(self) -> bool:
        return True

    def describe(self) -> str:
        return SINGLE_INSTANCE_TEXT

    def standing(self) -> Standing:
        return Standing("single")
