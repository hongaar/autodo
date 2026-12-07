"""Bank statement sources: files (and later APIs) turned into statements (constitution P6).

A source knows one format; the ledger knows none. Amounts are already integer minor units with an
ISO 4217 currency (P10), signed: positive for a credit, negative for a debit.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol


class StatementError(Exception):
    """A file the source refuses. The message names what is wrong and is user-facing."""


@dataclass(frozen=True, slots=True)
class Balance:
    amount_minor: int
    currency: str
    on: date


@dataclass(frozen=True, slots=True)
class Entry:
    position: int
    """The entry's 1-based position in the file, counted over all statements."""
    booked: date
    value: date | None
    amount_minor: int
    currency: str
    counterparty: str | None
    counterparty_iban: str | None
    description: str
    ref: str | None
    """The bank's own reference for the entry, when the file gives one."""


@dataclass(frozen=True, slots=True)
class Statement:
    iban: str
    currency: str
    statement_id: str
    start: date | None
    end: date | None
    opening: Balance
    closing: Balance
    entries: tuple[Entry, ...]


class StatementSource(Protocol):
    name: str
    version: str
    label: str
    """The format's name as users know it, such as ``CAMT.053``."""

    def recognises(self, data: bytes) -> bool:
        """Whether ``data`` looks like this source's format: a cheap check, not a full read."""
        ...

    def read(self, data: bytes) -> list[Statement]:
        """Every statement in ``data``, booked entries only; raises :class:`StatementError`."""
        ...
