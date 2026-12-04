"""The write lease (spec STO-003, ADR 0007). Step 1 knows only the permanent lease."""

from __future__ import annotations

from typing import Protocol

SINGLE_INSTANCE_TEXT = "this instance holds the write lease (single instance)"


class Lease(Protocol):
    def holds_lease(self) -> bool: ...
    def describe(self) -> str: ...


class PermanentLease:
    """An instance on a local backend is the permanent holder of its own lease (STO-003)."""

    def holds_lease(self) -> bool:
        return True

    def describe(self) -> str:
        return SINGLE_INSTANCE_TEXT
