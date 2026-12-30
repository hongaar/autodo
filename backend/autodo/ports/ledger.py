"""What the ledger stores and shows (ledger/accounts-ledger). Money in integer minor units (P10)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from autodo.ports.statements import EVERYDAY


@dataclass(frozen=True, slots=True)
class Account:
    id: int
    scope_id: int
    iban: str
    """Empty for an account without one (LED-008)."""
    currency: str
    balance_minor: int | None
    """The closing balance of the latest statement, ``None`` before any (LED-012)."""
    balance_on: date | None
    transactions: int
    added_on: date
    """The day it was added to the instance, in UTC."""
    reference: str = ""
    """What tells an account without an IBAN apart."""
    number: str = ""
    """The number the bank shows for an account without an IBAN, if any."""
    name: str = ""
    """What the bank calls it, if anything."""
    given: str | None = None
    """What a user called it (LED-033)."""
    kind: str = EVERYDAY
    earlier_minor: int = 0
    """What a user says was put in before its first transaction (LED-036)."""
    interest_in: str | None = None
    """How interest comes in, as a user said: ``payment`` or ``balance`` (LED-040, LED-041)."""

    @property
    def key(self) -> str:
        return self.iban or self.reference

    @property
    def last4(self) -> str:
        """The last four characters of its IBAN, else of its number; empty without either."""
        return (self.iban or self.number)[-4:]

    @property
    def called(self) -> str | None:
        return self.given or self.name or None


@dataclass(frozen=True, slots=True)
class Transaction:
    item_id: int
    account_id: int
    scope_id: int
    booked: date
    value_date: date | None
    amount_minor: int
    currency: str
    counterparty: str | None
    """The other side as the bank named it (LED-011)."""
    counterparty_iban: str | None
    description: str
    bank_ref: str | None
    payee: str | None
    """Who it was really with, read from all the bank says (LED-031)."""
    payee_iban: str | None
    """The payee's own account; never the account the transaction is on."""
    type: str | None = None
    """What the source of an investment account says it is (LED-035)."""


@dataclass(frozen=True, slots=True)
class Trace:
    """Where a transaction came from (LED-011, constitution P4)."""

    filename: str
    statement_id: str
    position: int
    object_sha: str
    imported_at: datetime
    imported_by: str
    adapter: str
    adapter_version: str
    source_item: int | None
    also: tuple[str, ...] = ()
    """Other statement files and bank fetches that held the same transaction (LED-028)."""


@dataclass(frozen=True, slots=True)
class Interest:
    """Interest worked out from the balance of one fetch (LED-038)."""

    id: int
    account_id: int
    link_id: int
    statement_row: int
    bank: str
    fetched_at: datetime
    """The fetch it was worked out from."""
    day: date
    minor: int
    balance_minor: int
    """The balance that fetch reported."""
