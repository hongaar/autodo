"""Banks read through an API: their accounts and booked payments (constitution P3, P6).

A bank source only reads: it fetches an account's booked balance and booked entries since a day.
How the accounts are found differs per provider, so connecting is the adapter's own business.
Amounts are integer minor units with an ISO 4217 currency (P10), signed like statement entries.
``raw`` keeps the bank's answers as they came, for the raw object of the import (P4).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from autodo.ports.statements import Balance, Entry


class BankError(Exception):
    """A bank or provider that refused or could not be reached. The message is user-facing and
    never holds a key or token."""


class BankUnreachable(BankError):
    """The provider could not be reached or did not answer in time; the next try may work."""


class BankRefused(BankError):
    """A credential or permission the bank refused: the person has to act."""


@dataclass(frozen=True, slots=True)
class BankAccount:
    uid: str
    """The provider's own id for the account."""
    iban: str
    currency: str
    name: str
    business: bool = False


@dataclass(frozen=True, slots=True)
class Fetched:
    balance: Balance
    """The booked balance the bank reports, with its date."""
    entries: tuple[Entry, ...]
    """Booked entries only, oldest first."""
    raw: bytes
    """The bank's answers, as one JSON document."""


class BankSource(Protocol):
    name: str
    version: str
    host: str

    def fetch(self, account: BankAccount, since: date) -> Fetched: ...


@dataclass(frozen=True, slots=True)
class BankLink:
    """One account of a bank connection; ``scope_id`` ``None`` means it is left out (SEB-007)."""

    id: int
    connection_id: int
    uid: str
    iban: str
    currency: str
    name: str
    business: bool
    scope_id: int | None
    base_minor: int | None
    """The balance the next fetch starts from: the last booked balance less the entries booked on
    or after its day, which the next fetch asks for again (LED-029)."""
    base_day: date | None
    last_fetch_at: datetime | None

    def account(self) -> BankAccount:
        return BankAccount(self.uid, self.iban, self.currency, self.name, self.business)


@dataclass(frozen=True, slots=True)
class BankConnection:
    id: int
    adapter: str
    bank: str
    country: str
    session_id: str | None
    valid_until: datetime | None
    last_fetch_at: datetime | None
    last_error: str | None
    renew_todo_id: int | None
    created_at: datetime
    removed: bool
    links: tuple[BankLink, ...]
