"""Money (screens.md 6): up to four sentences, accounts, in and out, a payment opened. Read only."""

from __future__ import annotations

from datetime import date
from typing import Literal

from autodo.adapters.web.api.contracts import Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import Fact, Link, WhereAndWhy


class MoneyQuery(Model):
    area: int | None = None
    account: str | None = None


class Sentence(Model):
    kind: Literal["to_pay", "owed", "vat", "worth"]
    amount: Money
    due: date | None
    change: Money | None
    """For ``worth``: the change since last month."""


class Account(Model):
    id: str
    area: int | None
    name: str
    number: str
    """Masked: only the last four characters are shown."""
    balance: Money


class PaymentRow(Model):
    id: str
    area: int | None
    who: str
    day: date
    matched: str | None
    amount: Money
    on_today: bool


class MoneyHome(Model):
    sentences: list[Sentence]
    """``vat`` only while a business area is in view."""
    accounts: list[Account]
    rows: list[PaymentRow]


class PaymentDetail(Model):
    row: PaymentRow
    state: Literal["matched", "needs_you", "no_paper"]
    bank: list[Fact]
    paper: Link | None
    where: WhereAndWhy | None


ENDPOINTS = [
    Endpoint("money.home", "GET", "/money", MoneyHome, query=MoneyQuery),
    Endpoint("money.get", "GET", "/money/payments/{payment}", PaymentDetail),
]
