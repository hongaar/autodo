"""Bank statement sources: files (and later APIs) turned into statements (constitution P6).

A source knows one format; the ledger knows none. Amounts are already integer minor units with an
ISO 4217 currency (P10), signed: positive for a credit, negative for a debit.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol

EVERYDAY, SAVINGS, INVESTMENTS = "everyday", "savings", "investments"
ACCOUNT_KINDS = (EVERYDAY, SAVINGS, INVESTMENTS)
"""The kinds of account (LED-033)."""

DEPOSIT, WITHDRAWAL, DIVIDEND, INTEREST = "deposit", "withdrawal", "dividend", "interest"
ENTRY_TYPES = (DEPOSIT, WITHDRAWAL, DIVIDEND, INTEREST)
"""What an entry of an investment account is, as its source says (LED-035)."""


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
    type: str | None = None
    """One of ``ENTRY_TYPES``, for an investment account (LED-035)."""


@dataclass(frozen=True, slots=True)
class Statement:
    iban: str
    """Empty for an account without one, which ``reference`` then tells apart (LED-008)."""
    currency: str
    statement_id: str
    start: date | None
    end: date | None
    opening: Balance
    closing: Balance
    entries: tuple[Entry, ...]
    reference: str = ""
    """How its bank or provider identifies an account without an IBAN."""
    number: str = ""
    """The number the bank shows for an account without an IBAN, if any."""
    name: str = ""
    """What the bank calls the account, if anything."""
    kind: str = EVERYDAY
    """The kind the bank gives the account (LED-033)."""

    @property
    def label(self) -> str:
        """How a message names the account."""
        return self.iban or self.number or self.name or self.reference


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
