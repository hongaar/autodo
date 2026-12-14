"""Money (screens.md 6): up to four sentences, accounts, in and out, a payment opened. Read only:
every endpoint is a ``GET`` (LED-021)."""

from __future__ import annotations

from datetime import date
from typing import Literal

from autodo.adapters.web.api.contracts import Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import Link
from autodo.adapters.web.api.contracts.today import Card

PaymentState = Literal["matched", "needs_you", "no_paper_needed", "no_paper_yet"]
"""``matched``: a confirmed pays link; ``needs_you``: a card on Today is about it;
``no_paper_needed``: its area files no VAT return; ``no_paper_yet``: it does and there is none."""


class MoneyQuery(Model):
    area: int | None = None


class PaymentsQuery(Model):
    area: int | None = None
    account: str | None = None
    """An account's ``id`` from the home answer: only its payments."""
    offset: int = 0
    """Where the page starts: ``next`` of the page before."""


class Behind(Model):
    """One item behind a figure: a bill, an invoice, a VAT box, an account."""

    text: str
    """As autodo has it: a document's title, a VAT box, a holding's name, or the last four
    characters of a bank account's IBAN."""
    amount: Money
    link: Link | None
    account: str | None
    """For ``worth``: the account's ``id``, as in ``accounts``."""


class Sentence(Model):
    kind: Literal["to_pay", "owed", "vat", "worth"]
    amount: Money
    due: date | None
    """For ``vat``: the day the return is due."""
    change: Money | None
    """For ``worth``: the change over 30 days, when both days can be computed."""
    behind: list[Behind]


class Account(Model):
    id: str
    """``bank:<n>`` for a bank account, ``holding:<n>`` for a holding."""
    kind: Literal["bank", "holding"]
    area: int | None
    name: str | None
    """A holding's name; ``None`` for a bank account, which is known by its number."""
    number: str | None
    """The last four characters of a bank account's IBAN."""
    balance: Money | None
    """The latest balance or value; ``None`` before any."""
    on: date | None


class PaymentRow(Model):
    id: str
    account: str
    area: int | None
    who: str | None
    day: date
    matched: str | None
    """The title of the document it pays, when matched."""
    amount: Money
    state: PaymentState
    on_today: bool


class Payments(Model):
    """Newest first, 50 at a time (LED-019)."""

    rows: list[PaymentRow]
    more: int
    """How many come after this page."""
    next: int | None
    """The ``offset`` of the next page, ``None`` on the last."""


class MoneyHome(Model):
    sentences: list[Sentence]
    """``owed`` and ``vat`` only while an area that files a VAT return is in view."""
    accounts: list[Account]
    payments: Payments


class PaidPaper(Model):
    """A document the payment pays, and how autodo matched it."""

    paper: Link
    how: Literal["unique", "by_hand", "other"]
    """``unique``: the only candidate on both ends, same counterparty (REC-005); ``by_hand``: a
    person linked it."""


class BankSays(Model):
    """What the bank says, as imported (LED-011)."""

    description: str
    counterparty: str | None
    booked: date
    account: str
    """The account's number: the last four characters of its IBAN."""


class PaymentDetail(Model):
    row: PaymentRow
    bank: BankSays
    papers: list[PaidPaper]
    folder: str | None
    """Where it was put: the folder of the first document it pays, in that document's area."""
    asks: list[Card]
    """The questions on Today about it, as cards, answered right on the payment (LED-023.a)."""


ENDPOINTS = [
    Endpoint("money.home", "GET", "/money", MoneyHome, query=MoneyQuery),
    Endpoint("money.payments", "GET", "/money/payments", Payments, query=PaymentsQuery),
    Endpoint("money.get", "GET", "/money/payments/{payment}", PaymentDetail),
]
