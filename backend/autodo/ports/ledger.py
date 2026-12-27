"""What the ledger stores and shows (ledger/accounts-ledger). Money in integer minor units (P10)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, slots=True)
class Account:
    id: int
    scope_id: int
    iban: str
    currency: str
    balance_minor: int | None
    """The closing balance of the latest statement, ``None`` before any (LED-012)."""
    balance_on: date | None
    transactions: int
    added_on: date
    """The day it was added to the instance, in UTC."""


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
