"""What the net worth module stores and shows (finance/net-worth). Money in integer minor units
(constitution P10)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, slots=True)
class Payee:
    """A payee of the user's payments, by what it is known by (CAT-002)."""

    key: str
    name: str


@dataclass(frozen=True, slots=True)
class Holding:
    """An asset, a liability or a pension a user added by hand (NW-001)."""

    id: int
    """The holding's item id."""
    scope_id: int
    name: str
    kind: str
    currency: str
    created_by: str
    created_at: datetime
    account_kind: str | None = None
    """``savings`` or ``investments`` for an account kept by hand (NW-011)."""
    put_minor: int | None = None
    """What the user said was put in, on ``put_on``."""
    put_on: date | None = None
    payees: tuple[Payee, ...] = ()
    """Who in the user's payments pays into it."""


@dataclass(frozen=True, slots=True)
class Valuation:
    """A holding's value on a date; never edited, a correction is a new one (NW-002, NW-006)."""

    id: int
    holding_id: int
    on: date
    amount_minor: int | None
    """The value, or the amount owed for a liability; a pension's accrued capital, if recorded."""
    payout_minor: int | None
    """A pension's expected gross yearly payout (NW-006)."""
    payout_from: date | None
    """The date a pension's payout starts (NW-006)."""
    note: str
    document_id: int | None
    """The archived document the value comes from, if a user named one (NW-008)."""
    recorded_by: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Balance:
    """A bank account's balance on a date: the closing balance of its latest statement closing on
    or before that date (NW-003)."""

    account_id: int
    scope_id: int
    name: str
    """What a user or the bank calls it; empty without a name."""
    number: str
    """Its IBAN, or the number the bank shows."""
    currency: str
    balance_minor: int | None
    """``None`` when no statement closes on or before the date."""
    on: date | None
    statement_row: int | None
    filename: str | None
