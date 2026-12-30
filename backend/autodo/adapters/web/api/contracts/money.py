"""Money (screens.md 6): up to five sentences, accounts, in and out, what comes back, a payment or
a subscription opened. Money never pays (LED-024): the only changes are which papers a payment pays
(confirm, not this, link a paper; LED-025, LED-026), a user's answers about a subscription (not
a subscription, it has stopped, its dates; SUB-007) and what a user says about an account (LED-033,
NW-011 to NW-013), each with its undo."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import Field

from autodo.adapters.web.api.contracts import Done, Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import Link
from autodo.adapters.web.api.contracts.history import Step
from autodo.adapters.web.api.contracts.office import SubjectRef
from autodo.adapters.web.api.contracts.today import Card

PaymentState = Literal["matched", "needs_you", "no_paper_needed", "no_paper_yet"]
"""``matched``: a confirmed pays link; ``needs_you``: a card on Today is about it;
``no_paper_needed``: its area files no VAT return, or it is on a savings or investment account;
``no_paper_yet``: its area does and there is none."""


class MoneyQuery(Model):
    area: int | None = None


class PaymentsQuery(Model):
    area: int | None = None
    account: str | None = None
    """An account's ``id`` from the home answer: only its payments."""
    category: int | None = None
    """A category's ``id``: only its payments (LED-019.c); ``0`` for the ones not sorted yet."""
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


Every = Literal["month", "quarter", "year"]
"""How often a subscription is paid (SUB-001)."""


class Sentence(Model):
    kind: Literal["to_pay", "comes_back", "owed", "vat", "worth"]
    """``comes_back``: what goes out every month on subscriptions; ``behind`` holds each one's
    monthly share, largest first, and its length is how many (SUB-008)."""
    amount: Money
    due: date | None
    """For ``vat``: the day the return is due."""
    change: Money | None
    """For ``worth``: the change over 30 days, when both days can be computed."""
    behind: list[Behind]


AccountKind = Literal["everyday", "savings", "investments"]
"""What an account is for (LED-033)."""


class PayeeRef(Model):
    """A payee whose payments go to an account by hand (NW-011)."""

    key: str = Field(min_length=1, max_length=200)
    name: str = Field(min_length=1, max_length=200)


class Did(Model):
    """What a savings or investment account did (LED-036), or one kept by hand (NW-012)."""

    interest: Money
    """This calendar year, like ``dividends``."""
    dividends: Money
    moved: Money
    """Moved in less moved out, this calendar year."""
    put_in: Money | None
    """What was put in so far, for an investment account, or one by hand when the user said."""
    up: Money | None
    """Its value less what was put in; below zero when it is down."""
    earlier: Money | None
    """The part of ``put_in`` from before the first payment, as a user gave it."""
    given: Money | None
    """By hand: the value the user gave, on the account's ``on``."""
    added: Money
    """By hand: what was moved in since then."""


InterestIn = Literal["payment", "balance"]
"""How interest comes in: as a payment, or only in the balance (LED-038)."""


class Difference(Model):
    """What the bank's balance has more, or less, than an account's payments explain (LED-040)."""

    amount: Money
    since: date
    asks: bool
    """It has been there for a week, so the account asks what it is."""


class Account(Model):
    id: str
    """``bank:<n>`` for a bank account, ``holding:<n>`` for a holding."""
    kind: Literal["bank", "holding"]
    """A ``holding`` with an ``account_kind`` is an account kept by hand."""
    area: int | None
    name: str | None
    """What a user or the bank calls it, or a holding's name; ``None`` without one."""
    number: str | None
    """The last four characters of a bank account's IBAN, or of the number its bank shows."""
    balance: Money | None
    """The latest balance or value; ``None`` before any."""
    on: date | None
    fetched_from: str | None = None
    """The bank connection that reads the account; ``None`` for statement files, whose latest
    statement is of ``on`` (LED-030)."""
    fetched_at: datetime | None = None
    account_kind: AccountKind | None = None
    """``None`` for a holding that is not an account."""
    did: Did | None = None
    """For a savings or investment account."""
    payees: list[PayeeRef] = Field(default=[])
    """By hand: whose payments go there."""
    difference: Difference | None = None
    interest_in: InterestIn | None = None
    """What a user said; ``None``: nothing yet, so as a payment."""
    interest: Money | None = None
    """This calendar year's interest from the balance; ``None`` without any (LED-039)."""
    can_ask: bool = False
    """Whether a bank connection reads it, so how its interest comes in can be said."""


class Maybe(Model):
    """A paper proposed for a payment (REC-005), to confirm or turn down (LED-025)."""

    link: int
    """The proposed pays link."""
    paper: Link
    day: date | None
    amount: Money | None
    area: int | None


class Choice(Model):
    """A paper a payment may be linked to (LED-026)."""

    paper: Link
    day: date | None
    amount: Money | None
    area: int | None
    same_amount: bool


class CategoryRef(Model):
    """A category (CAT-001). The screen says a ``fixed`` one in its own words, by ``key``."""

    id: int
    key: str
    """``groceries`` and the like for the fixed list; ``my:<name>`` for one that was added."""
    name: str
    """As stored: the English name of a fixed one, else the name it was given."""
    fixed: bool
    new: bool
    """Added this calendar month (CAT-001)."""
    spending: bool
    """``False`` for Income and Between your accounts."""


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
    maybe: list[Maybe]
    """The papers proposed for it; the row offers Confirm and Not this when there is one."""
    every: Every | None = None
    """How often it comes back, when it is a payment of a subscription (SUB-008)."""
    category: CategoryRef | None = None
    """``None``: not sorted yet (CAT-003)."""
    interest: Literal["growing", "whole"] | None = None
    """Interest worked out from the balance: one line for the month of ``day``, ``growing`` until
    that month is over (LED-039). Its ``id`` is ``interest:<account>:<YYYY-MM>``."""


class Payments(Model):
    """Newest first, 50 at a time (LED-019)."""

    rows: list[PaymentRow]
    more: int
    """How many come after this page."""
    next: int | None
    """The ``offset`` of the next page, ``None`` on the last."""


class Plan(Model):
    """A subscription as Comes back lists it (SUB-008)."""

    id: str
    area: int | None
    who: str
    what: str | None
    """Its contract's title, else who it is about."""
    kind: Literal["energy", "phone", "internet", "insurance", "other"] | None
    """Its contract's kind, which the screen says as what it is before ``what`` (SUB-008)."""
    every: Every
    next: date | None
    """The day its next payment is expected; ``None`` before its first payment (SUB-012)."""
    amount: Money
    """What it costs each time."""
    tag: Literal["new", "went_up", "cancel_by", "fixed_until", "runs_on"] | None
    cancel_by: date | None
    fixed_until: date | None
    """The end of its contract's fixed term, for the tag ``fixed_until`` (SUB-008)."""


class Left(Model):
    """A monthly limit and what is left of it this month (BUD-002)."""

    limit: Money
    left: Money
    """Below zero: over by that much."""
    area: int
    """The area the limit is for."""


class SpentLine(Model):
    """A category's spending this month (BUD-001)."""

    category: CategoryRef | None
    """``None``: payments not sorted yet."""
    amount: Money
    usual: Money | None
    """The mean of the months with spending in it among the three before."""
    left: Left | None
    areas: list[int]
    """The areas it was spent in this month."""


class Spent(Model):
    """What went out this calendar month (BUD-001, BUD-003): the sentence and its rows."""

    amount: Money
    lines: list[SpentLine]
    """Largest first."""
    other: list[Money]
    """Spending in other currencies, never added in."""


class MoneyHome(Model):
    spent: Spent | None = None
    """``None`` before anything went out this month."""
    sentences: list[Sentence]
    """``owed`` and ``vat`` only while an area that files a VAT return is in view."""
    accounts: list[Account]
    payments: Payments
    plans: list[Plan]
    """What comes back, the dearest per month first (SUB-008)."""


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
    """The last four characters of its account's number, or empty without one."""
    account_name: str | None = None
    """What that account is called, if anything."""


class Before(Model):
    """The payments of its area with the same other side, going the same way (LED-032)."""

    count: int
    """How many in the payment's calendar month, itself too."""
    amount: Money
    """What they add up to."""
    day: date | None
    """The day of the one before it, whatever its month."""
    last: Money | None


class PaymentDetail(Model):
    row: PaymentRow
    bank: BankSays
    papers: list[PaidPaper]
    folder: str | None
    """Where it was put: the folder of the first document it pays, in that document's area."""
    asks: list[Card]
    """The questions on Today about it, as cards, answered right on the payment (LED-023.a). A
    proposed paper comes in ``row.maybe`` instead."""
    choices: list[Choice]
    """What Link a paper offers, when it pays no paper yet (LED-026)."""
    placed_by: Literal["own", "rule", "plan", "income", "model", "user"] | None = None
    """Why it is in its category (CAT-002 to CAT-004); ``None`` while not sorted yet."""
    plan: str | None = None
    """For ``plan``: the name of the plan whose kind placed it."""
    next: date | None = None
    """When its subscription is paid next; ``None`` when it isn't one's, or that day is gone."""
    before: Before | None = None
    """``None`` between the user's own accounts, or when the bank gave no name."""


class InterestDetail(Model):
    """A month's interest, opened: how it was worked out from the balance (LED-039.b)."""

    row: PaymentRow
    balance: Money
    """What the bank last reported in that time."""
    without: Money
    """The same without this interest."""
    start: date | None
    """The day interest was counted before, or the account started."""
    end: date
    account: str
    account_name: str | None
    bank: str
    steps: list[Step]
    """The fetches it was worked out from, newest first."""


class PlanPayment(Model):
    id: str
    day: date
    amount: Money
    up: bool
    """More than 5% above the payment before it (SUB-006)."""


class PlanDates(Model):
    """Renews on and Cancel by, each with where it came from (SUB-001)."""

    renews_on: date | None
    renews_from: Literal["paper", "user"] | None
    cancel_by: date | None
    cancel_from: Literal["paper", "user"] | None
    todo: bool
    """Whether a todo comes before the date: only for a plan that is not monthly (SUB-004)."""


class PlanContract(Model):
    """The terms of the contract behind a plan (SUB-009, SUB-011)."""

    kind: Literal["energy", "phone", "internet", "insurance", "other"]
    fixed_until: date | None
    fixed_from: Literal["paper", "user"] | None
    notice: str | None
    after_term: Literal["monthly", "renews"] | None
    device_paid_off: date | None
    compare_on: date | None
    """When a Compare offers todo falls, if one comes (SUB-013)."""
    paid_off_todo: bool
    """Whether a todo comes before the phone is paid off (SUB-014)."""


class PlanDetail(Model):
    """A subscription, opened (SUB-009)."""

    row: Plan
    name: str
    """What its payments say; ``row.who`` is the name a user gave it, if any (SUB-019)."""
    since: date | None
    """Its first payment; ``None`` before any (SUB-012)."""
    account: str
    """The last four characters of the account it is paid from."""
    account_name: str | None = None
    """What that account is called, if anything."""
    previous: Money | None
    """The payment before the newest, for Went up."""
    asks: list[Card]
    """Its question or todo from Today, answered right here."""
    dates: PlanDates
    contract: PlanContract | None
    """Shown instead of the dates when a contract set its terms (SUB-009)."""
    about: list[SubjectRef]
    """Who or what it is for (SUB-001): opens in What I know."""
    payments: list[PlanPayment]
    """The latest four, newest first."""
    papers: list[Link]


class SetName(Model):
    """The name a user calls a subscription by; an empty one takes it away (SUB-019)."""

    name: str = Field(max_length=60)


class SetDates(Model):
    renews_on: date | None
    cancel_by: date | None


class SetTerms(Model):
    """Change the contract (SUB-016): an empty value clears it."""

    fixed_until: date | None
    notice: str | None = Field(default=None, max_length=40)
    device_paid_off: date | None = None


class Categories(Model):
    """Every category, in the order they were made (CAT-001)."""

    categories: list[CategoryRef]


class SetCategory(Model):
    """Put a payment, and every payment to the same name, in a category (CAT-004)."""

    category: int | None = None
    new: str | None = Field(default=None, max_length=40)
    """A new category's name, instead of ``category``."""


class SetLimit(Model):
    """A monthly limit for a category in an area; ``None`` removes it (BUD-002)."""

    area: int
    category: int
    amount: Money | None


class ChoicesQuery(Model):
    narrow: str = ""
    """A part of a paper's title."""


class Choices(Model):
    choices: list[Choice]


class LinkPaper(Model):
    paper: int


class AddAccount(Model):
    """A savings or investment account by hand (NW-011)."""

    name: str = Field(min_length=1, max_length=120)
    kind: Literal["savings", "investments"]
    area: int
    value: Money
    on: date
    put: int | None = Field(default=None, ge=0)
    """What was put in so far, in minor units of ``value``'s currency."""
    payees: list[PayeeRef] = Field(default=[], max_length=20)


class ChangeAccount(Model):
    """The name and kind of an account (LED-033, NW-013)."""

    name: str = Field(max_length=120)
    """Empty takes a user's name for a bank account away."""
    kind: AccountKind
    put: int | None = Field(default=None, ge=0)
    """By hand: what was put in so far. For an investment account a bank or broker gives: what was
    put in before the first payment (LED-036)."""
    payees: list[PayeeRef] = Field(default=[], max_length=20)
    """By hand only."""
    interest: InterestIn | None = None
    """How interest comes in, for an account a bank connection reads; ``None`` leaves it."""


class SayDifference(Model):
    """What a difference is (LED-040): interest, or nothing to explain: start again from the
    bank's balance."""

    what: Literal["interest", "balance"]


class SetValue(Model):
    """What an account by hand was worth on a day (NW-012)."""

    value: Money
    on: date


class PayeesQuery(Model):
    narrow: str = ""
    """A part of a payee's name."""


class Payees(Model):
    payees: list[PayeeRef]


class Pressed(Model):
    """What a press did, and how to undo it (LED-025, LED-026)."""

    undo: str
    """Hand it to ``money.undo`` to take the press back."""


class Undo(Model):
    undo: str


ENDPOINTS = [
    Endpoint("money.home", "GET", "/money", MoneyHome, query=MoneyQuery),
    Endpoint("money.payments", "GET", "/money/payments", Payments, query=PaymentsQuery),
    Endpoint("money.get", "GET", "/money/payments/{payment}", PaymentDetail),
    Endpoint(
        "money.choices", "GET", "/money/payments/{payment}/papers", Choices, query=ChoicesQuery
    ),
    Endpoint("money.link", "POST", "/money/payments/{payment}/papers", Pressed, body=LinkPaper),
    Endpoint("money.confirm", "POST", "/money/matches/{link}/confirm", Pressed),
    Endpoint("money.dismiss", "POST", "/money/matches/{link}/dismiss", Pressed),
    Endpoint("money.plan", "GET", "/money/plans/{plan}", PlanDetail),
    Endpoint("money.not_a_plan", "POST", "/money/plans/{plan}/not-one", Pressed),
    Endpoint("money.plan_stopped", "POST", "/money/plans/{plan}/stopped", Pressed),
    Endpoint("money.plan_name", "POST", "/money/plans/{plan}/name", Pressed, body=SetName),
    Endpoint("money.plan_dates", "POST", "/money/plans/{plan}/dates", Pressed, body=SetDates),
    Endpoint("money.plan_terms", "POST", "/money/plans/{plan}/terms", Pressed, body=SetTerms),
    Endpoint("money.categories", "GET", "/money/categories", Categories),
    Endpoint(
        "money.category", "POST", "/money/payments/{payment}/category", Pressed, body=SetCategory
    ),
    Endpoint("money.limit", "POST", "/money/limits", Pressed, body=SetLimit),
    Endpoint("money.payees", "GET", "/money/payees", Payees, query=PayeesQuery),
    Endpoint("money.add_account", "POST", "/money/accounts", Pressed, body=AddAccount),
    Endpoint(
        "money.change_account", "POST", "/money/accounts/{account}", Pressed, body=ChangeAccount
    ),
    Endpoint("money.set_value", "POST", "/money/accounts/{account}/value", Pressed, body=SetValue),
    Endpoint(
        "money.difference",
        "POST",
        "/money/accounts/{account}/difference",
        Pressed,
        body=SayDifference,
    ),
    Endpoint("money.interest", "GET", "/money/interest/{account}/{month}", InterestDetail),
    Endpoint("money.remove_account", "POST", "/money/accounts/{account}/remove", Pressed),
    Endpoint("money.undo", "POST", "/money/undo", Done, body=Undo),
]
