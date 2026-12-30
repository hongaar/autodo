"""Money in a few sentences: a read model over the ledger, reconciliation, VAT and net worth
(ledger/accounts-ledger LED-016 to LED-020, redesign-money design D1).

Nothing is stored here: every figure is worked out on request from what the other services hold.
The only changes Money makes go through reconciliation: which papers a payment pays (LED-025,
LED-026). No bank is called (P3, LED-024); amounts stay integer minor units (P10).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from autodo.categories import side
from autodo.core.archive.folders import Tree
from autodo.core.assistant.links import CONFIRMED, PROPOSED
from autodo.core.categories import INCOME, OWN
from autodo.core.ledger.fetches import links_by_account
from autodo.core.ledger.interest import ASK_AFTER_DAYS, BALANCE, Difference
from autodo.core.ledger.moves import arrivals
from autodo.core.reconciliation import MATCHER, PAYABLE, Status
from autodo.core.subscriptions import MONTH, group_key, next_date, per_month, went_up
from autodo.core.vat import Direction, Length, Period
from autodo.interest import standings
from autodo.net_worth import Line as WorthLine
from autodo.ports.statements import DIVIDEND, EVERYDAY, INVESTMENTS
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.categories import Spending
    from autodo.hand_accounts import Worth
    from autodo.instance import Instance
    from autodo.ports.archive import Document
    from autodo.ports.assistant import Subject
    from autodo.ports.banks import BankConnection
    from autodo.ports.categories import Category, Placed
    from autodo.ports.ledger import Account, Interest, Transaction
    from autodo.ports.net_worth import Payee
    from autodo.ports.subscriptions import Subscription
    from autodo.vat import Filer

PAGE = 50
"""Payments per page (LED-019)."""
UNSORTED = 0
"""In place of a category's id: the payments that have none yet (LED-022)."""
CHOICES = 20
"""Papers offered under Link a paper (LED-026)."""
CHANGE_DAYS = 30
"""Net worth's change is over this many days (design D4)."""

COMES_BACK = "comes_back"
"""The sentence of what goes out every month on subscriptions (SUB-008)."""
NEW, WENT_UP, CANCEL_BY = "new", "went_up", "cancel_by"
FIXED_UNTIL, RUNS_ON = "fixed_until", "runs_on"
LATEST = 4
"""Payments an opened subscription shows (SUB-009)."""

MATCHED, NEEDS_YOU, NO_PAPER_NEEDED, NO_PAPER_YET = (
    "matched",
    "needs_you",
    "no_paper_needed",
    "no_paper_yet",
)


@dataclass(frozen=True, slots=True)
class Behind:
    """One item behind a figure."""

    text: str
    minor: int
    currency: str
    document: Document | None = None
    account: str | None = None
    """The holder's id (``bank:<n>``, ``holding:<n>``) for a line behind net worth."""


@dataclass(frozen=True, slots=True)
class Figure:
    kind: str
    """``to_pay``, ``owed``, ``vat`` or ``worth``."""
    minor: int
    currency: str
    behind: tuple[Behind, ...]
    due: date | None = None
    change: int | None = None


@dataclass(frozen=True, slots=True)
class Did:
    """What a savings or investment account did (LED-036), or one kept by hand (NW-012)."""

    interest: int
    """This calendar year."""
    dividends: int
    """This calendar year."""
    moved: int
    """Moved in less moved out, this calendar year."""
    put_in: int | None
    """What was put in so far, for an investment account or one by hand."""
    earlier: int | None = None
    """The part of it from before the first payment, as a user gave it."""
    given: int | None = None
    """By hand: the value the user gave, on ``Holder.on``."""
    added: int = 0
    """By hand: what was moved in since then."""


@dataclass(frozen=True, slots=True)
class Holder:
    """A bank account or a holding, with its latest balance or value."""

    id: str
    kind: str
    """``bank`` or ``holding``."""
    scope_id: int
    name: str | None
    number: str | None
    minor: int | None
    currency: str
    on: date | None
    fetched_from: str | None = None
    """The bank connection that reads the account; ``None`` for statement files (LED-030)."""
    fetched_at: datetime | None = None
    account_kind: str | None = None
    """``everyday``, ``savings`` or ``investments`` (LED-033); ``None`` for another holding."""
    did: Did | None = None
    payees: tuple[Payee, ...] = ()
    """Who pays into it, for an account by hand (NW-011)."""
    difference: Difference | None = None
    """What its payments do not explain (LED-040)."""
    asks: bool = False
    """Whether that has been there long enough to ask what it is."""
    interest_in: str | None = None
    interest: int | None = None
    """This year's interest from the balance; ``None`` without any (LED-039)."""
    can_ask: bool = False
    """Whether a bank connection reads it."""


@dataclass(frozen=True, slots=True)
class Maybe:
    """A paper proposed for a payment, by its pays link (REC-005)."""

    link_id: int
    document: Document


@dataclass(frozen=True, slots=True)
class Row:
    transaction: Transaction
    state: str
    matched: Document | None
    on_today: bool
    maybe: tuple[Maybe, ...] = ()
    every: str | None = None
    """How often it comes back, when it is a payment of an active subscription (SUB-008)."""
    called: str | None = None
    """The name a user gave that subscription (SUB-019)."""
    category: Category | None = None
    placed: Placed | None = None
    """Why it is in its category (CAT-002 to CAT-004); ``None`` while not sorted yet."""


@dataclass(frozen=True, slots=True)
class InterestRow:
    """A calendar month of interest worked out from an account's balance (LED-039)."""

    account: Account
    parts: tuple[Interest, ...]
    """Oldest first, never empty."""
    before: date | None
    """The day interest was counted before these."""
    category: Category | None
    growing: bool
    """The month is not over yet."""

    @property
    def day(self) -> date:
        return self.parts[-1].day

    @property
    def minor(self) -> int:
        return sum(p.minor for p in self.parts)

    @property
    def id(self) -> str:
        return f"interest:{self.account.id}:{self.day:%Y-%m}"


@dataclass(frozen=True, slots=True)
class Plan:
    """A subscription as Comes back lists it (SUB-008)."""

    subscription: Subscription
    what: str | None
    """What it is: its contract's title, else who it is about; a contract's kind says it first."""
    next: date | None
    """``None`` for a plan made from a paper that has no payments yet (SUB-012)."""
    tag: str | None
    """``new``, ``went_up``, ``cancel_by``, ``fixed_until`` or ``runs_on``; at most one."""


@dataclass(frozen=True, slots=True)
class PlanPayment:
    transaction: Transaction
    up: bool
    """More than 5% above the payment before it (SUB-006)."""


@dataclass(frozen=True, slots=True)
class OpenedPlan:
    """A subscription, opened (SUB-009)."""

    plan: Plan
    number: str
    """The last four characters of the account it is paid from."""
    account: str | None
    """What that account is called, if anything."""
    about: tuple[Subject, ...]
    payments: tuple[PlanPayment, ...]
    papers: tuple[Document, ...]
    date_todo: bool
    """Whether its dates bring a todo: it is not monthly and has a date (SUB-004)."""
    compare_on: date | None = None
    """When its Compare offers todo falls, if one comes (SUB-013)."""
    paid_off_todo: bool = False
    """Whether a todo comes before its phone is paid off (SUB-014)."""


@dataclass(frozen=True, slots=True)
class Page:
    rows: tuple[Row | InterestRow, ...]
    more: int
    next: int | None


@dataclass(frozen=True, slots=True)
class Paper:
    document: Document
    matcher: str | None
    by_hand: bool


@dataclass(frozen=True, slots=True)
class Before:
    """The payments with the same other side, for In short (LED-032)."""

    count: int
    """How many in the payment's calendar month, itself too."""
    minor: int
    """What they add up to."""
    last: Transaction | None
    """The one before it, whatever its month."""


@dataclass(frozen=True, slots=True)
class Opened:
    row: Row
    number: str
    account: str | None
    """What its account is called, if anything."""
    papers: tuple[Paper, ...]
    folder: str | None
    choices: tuple[Document, ...]
    """The papers it may be linked to, when it pays none yet (LED-026)."""
    plan: str | None = None
    """The plan whose kind put it in its category (CAT-002)."""
    before: Before | None = None
    """``None`` for a payment between the user's own accounts, or without a name."""
    next: date | None = None
    """When its subscription is paid next (SUB-008)."""


def due_day(period: Period, length: Length) -> date:
    """The last day of the month after the period; a yearly return by the end of March (D3)."""
    if length is Length.YEAR:
        return date(period.end.year + 1, 3, 31)
    first = period.end + timedelta(days=1)
    following = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    return following - timedelta(days=1)


def last_four(iban: str) -> str:
    return iban.replace(" ", "")[-4:]


def _known(lines: Sequence[WorthLine]) -> set[tuple[str, int]]:
    """The accounts and holdings whose worth is known: one added later is not a change."""
    return {(line.kind, line.id) for line in lines if line.minor is not None}


class MoneyView:
    """Money for the scopes in view: ``None`` is all of them."""

    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    def today(self) -> date:
        return self.instance.clock().date()

    # ── which scopes ───────────────────────────────────────────────────────
    def _ids(self, scope_ids: Sequence[int] | None) -> list[int]:
        if scope_ids is not None:
            return list(scope_ids)
        return [s.id for s in self.instance.scopes.scopes()]

    def _filers(self, scope_ids: Sequence[int] | None) -> list[Filer]:
        """The scopes that file a VAT return, in view (VAT-019)."""
        ids = set(self._ids(scope_ids))
        return [f for f in self.instance.vat.filers() if f.scope.id in ids]

    def _filing(self) -> set[int]:
        """Every area that files a VAT return."""
        return {f.scope.id for f in self.instance.vat.filers()}

    # ── the figures (LED-016) ──────────────────────────────────────────────
    def figures(self, scope_ids: Sequence[int] | None) -> list[Figure]:
        ids = self._ids(scope_ids)
        filers = self._filers(scope_ids)
        pay, owed = self._open_documents(ids)
        found = [self._sum("to_pay", pay)]
        plans = self.instance.subscriptions.listed(ids)
        if plans:
            monthly = [Behind(p.called, per_month(p.minor, p.cadence), p.currency) for p in plans]
            found.append(self._sum(COMES_BACK, sorted(monthly, key=lambda b: -b.minor)))
        if filers:
            found.append(self._sum("owed", owed))
            found += [self._vat(f) for f in filers]
        worth = self._worth(scope_ids)
        if worth is not None:
            found.append(worth)
        return found

    def _open_documents(self, ids: list[int]) -> tuple[list[Behind], list[Behind]]:
        """What is left on open and partly paid invoices: to pay, and owed on ``sales`` (D2)."""
        with self.instance.store.session() as session:
            documents = [
                d
                for d in session.documents(ids)
                if d.doc_type in PAYABLE and d.amount_minor is not None
            ]
            paid = session.paid_amounts([d.item_id for d in documents])
            states = session.vat_states([d.item_id for d in documents])
        statuses = self.instance.reconciliation.statuses(documents)
        pay: list[Behind] = []
        owed: list[Behind] = []
        for d in sorted(documents, key=lambda d: (d.date or date.min, d.item_id)):
            if statuses.get(d.item_id) is Status.PAID:
                continue
            left = (d.amount_minor or 0) - sum(abs(a) for a in paid.get(d.item_id, []))
            item = Behind(d.title, left, d.currency or "EUR", d)
            state = states.get(d.item_id)
            sales = state is not None and state.direction == Direction.SALES.value
            (owed if sales else pay).append(item)
        return pay, owed

    @staticmethod
    def _sum(kind: str, items: list[Behind]) -> Figure:
        currency = items[0].currency if items else "EUR"
        same = [i for i in items if i.currency == currency]
        return Figure(kind, sum(i.minor for i in same), currency, tuple(same))

    def _vat(self, filer: Filer) -> Figure:
        """The VAT of the current period so far, and the day it is due (VAT-008, D3)."""
        prepared = self.instance.vat.prepare(filer.scope.id)
        boxes = prepared.result.boxes

        def exact(code: str) -> int:
            box = boxes.get(code)
            return 0 if box is None or box.vat is None else box.vat

        behind = (
            Behind(boxes["5a"].label, exact("5a"), "EUR"),
            Behind(boxes["5b"].label, -exact("5b"), "EUR"),
        )
        return Figure(
            "vat",
            exact("5c") - exact("5d"),
            "EUR",
            behind,
            due=due_day(prepared.period, filer.length),
        )

    def _worth(self, scope_ids: Sequence[int] | None) -> Figure | None:
        """Net worth with its change over 30 days (NW-004, NW-009, D4)."""
        day = self.today()
        now = self._worth_on(scope_ids, day)
        if now is None:
            return None
        minor, currency, lines = now
        before = self._worth_on(scope_ids, day - timedelta(days=CHANGE_DAYS))
        change = None
        if before is not None and before[1] == currency and _known(before[2]) >= _known(lines):
            change = minor - before[0]
        behind = tuple(
            Behind(
                last_four(line.number) if line.number else line.name,
                -line.minor if line.kind == "liability" else line.minor,
                currency,
                account=f"bank:{line.id}" if line.kind == "account" else f"holding:{line.id}",
            )
            for line in lines
            if line.minor is not None and line.currency == currency
        )
        return Figure("worth", minor, currency, behind, change=change)

    def _worth_on(
        self, scope_ids: Sequence[int] | None, day: date
    ) -> tuple[int, str, list[WorthLine]] | None:
        areas = self._areas(scope_ids)
        totals: dict[str, int] = {}
        converted: dict[str, int] = {}
        lines: list[WorthLine] = []
        complete = True
        for area in areas:
            overview = self.instance.net_worth.overview(area, day)
            for t in overview.totals:
                totals[t.currency] = totals.get(t.currency, 0) + t.net
            if overview.converted is not None:
                c = overview.converted
                converted[c.currency] = converted.get(c.currency, 0) + c.net
            elif overview.totals:
                complete = False
            lines += [*overview.accounts, *overview.assets, *overview.liabilities]
        if converted and complete and len(converted) == 1:
            currency, minor = next(iter(converted.items()))
            return minor, currency, lines
        if len(totals) == 1:
            currency, minor = next(iter(totals.items()))
            return minor, currency, lines
        if "EUR" in totals:
            return totals["EUR"], "EUR", lines
        return None

    def _areas(self, scope_ids: Sequence[int] | None) -> list[int | None]:
        """The areas of ``scope_ids`` for the net worth overview, one at a time."""
        if scope_ids is None:
            return [None]
        return list(dict.fromkeys(scope_ids))

    # ── accounts (LED-017) ─────────────────────────────────────────────────
    def accounts(self, scope_ids: Sequence[int] | None) -> list[Holder]:
        ids = self._ids(scope_ids)
        reads = links_by_account(self.instance.banks.connections())
        accounts = self.instance.ledger.accounts(ids)
        today = self.today()
        with self.instance.store.session() as session:
            stands = {i: s for i, (_, s) in standings(session, accounts).items()}
            counted = session.bank_interest([a.id for a in accounts])
        from_balance: dict[int, int] = {}
        for i in counted:
            if i.day.year == today.year:
                from_balance[i.account_id] = from_balance.get(i.account_id, 0) + i.minor

        def off(a: Account) -> Difference | None:
            return stands[a.id].difference if a.id in stands else None

        def asks(a: Account) -> bool:
            found = off(a)
            return found is not None and (today - found.since).days >= ASK_AFTER_DAYS

        found = [
            Holder(
                f"bank:{a.id}",
                "bank",
                a.scope_id,
                a.called,
                a.last4 or None,
                a.balance_minor,
                a.currency,
                a.balance_on,
                *_fetched(reads.get((a.key, a.currency)), a.key, a.currency),
                a.kind,
                self._did(a, from_balance.get(a.id, 0)),
                difference=off(a),
                asks=asks(a),
                interest_in=a.interest_in,
                interest=from_balance.get(a.id, 0 if a.interest_in == BALANCE else None),
                can_ask=a.id in stands and a.kind != INVESTMENTS,
            )
            for a in accounts
        ]
        day = self.today()
        by_hand = self.instance.net_worth.by_hand
        with self.instance.store.session() as session:
            holdings = {h.id: h for h in session.holdings(ids)}
        worths = by_hand.worths(list(holdings.values()), day)
        for area in self._areas(scope_ids):
            overview = self.instance.net_worth.overview(area, day)
            for line in (*overview.assets, *overview.liabilities):
                minor = None if line.minor is None else line.minor
                if minor is not None and line.kind == "liability":
                    minor = -minor
                found.append(
                    Holder(
                        f"holding:{line.id}",
                        "holding",
                        line.scope_id,
                        line.name,
                        None,
                        minor,
                        line.currency,
                        line.on,
                        account_kind=holdings[line.id].account_kind,
                        did=_by_hand(worths.get(line.id)),
                        payees=holdings[line.id].payees,
                    )
                )
        return found

    def _did(self, a: Account, from_balance: int) -> Did | None:
        """Interest, dividends and moves of a savings or investment account (LED-036)."""
        if a.kind == EVERYDAY:
            return None
        txs = self.instance.ledger.transactions(a.id)
        moved = self._own([t.item_id for t in txs])
        year = [t for t in txs if t.booked.year == self.today().year]
        dividends = sum(t.amount_minor for t in year if t.type == DIVIDEND)
        put_in = None
        if a.kind == INVESTMENTS:
            put_in = a.earlier_minor + sum(t.amount_minor for t in txs if t.item_id in moved)
        return Did(
            sum(t.amount_minor for t in year if t.item_id not in moved) - dividends + from_balance,
            dividends,
            sum(t.amount_minor for t in year if t.item_id in moved),
            put_in,
            a.earlier_minor if a.kind == INVESTMENTS else None,
        )

    def _own(self, item_ids: list[int]) -> set[int]:
        """The payments of these that are in Between your accounts."""
        placed = self.instance.categories.placed(item_ids)
        return {i for i, (category, _) in placed.items() if category.key == OWN}

    # ── payments (LED-018, LED-019) ────────────────────────────────────────
    def payments(
        self,
        scope_ids: Sequence[int] | None,
        account: str | None = None,
        offset: int = 0,
        category: int | None = None,
    ) -> Page:
        ids = self._ids(scope_ids)
        accounts = self.instance.ledger.accounts(ids)
        transactions: list[Transaction] = []
        if account is not None and account.startswith("holding:"):
            transactions = self.instance.net_worth.by_hand.moves(account, ids)
        for a in accounts:
            if account in (None, f"bank:{a.id}"):
                transactions += self.instance.ledger.transactions(a.id)
        if account is None:  # a move shows once, as it left (LED-037)
            own = self._own([t.item_id for t in transactions])
            into = arrivals(side(t) for t in transactions if t.item_id in own)
            transactions = [t for t in transactions if t.item_id not in into]
        if category is not None:
            placed = self.instance.categories.placed([t.item_id for t in transactions])
            transactions = [
                t
                for t in transactions
                if ((p := placed.get(t.item_id)) and p[0].id == category)
                or (p is None and category == UNSORTED)
            ]
        interest = [
            r
            for r in self.interest([a for a in accounts if account in (None, f"bank:{a.id}")])
            if category is None or (r.category and r.category.id == category)
        ]

        def order(line: Transaction | InterestRow) -> tuple[date, int]:
            if isinstance(line, InterestRow):
                return line.day, 0
            return line.booked, line.item_id

        lines = sorted([*transactions, *interest], key=order, reverse=True)
        start = max(offset, 0)
        page = lines[start : start + PAGE]
        more = max(len(lines) - start - PAGE, 0)
        rows = iter(self._rows([x for x in page if not isinstance(x, InterestRow)]))
        shown = tuple(x if isinstance(x, InterestRow) else next(rows) for x in page)
        return Page(shown, more, start + PAGE if more else None)

    # ── interest from the balance (LED-039) ────────────────────────────────
    def interest(self, accounts: Sequence[Account]) -> list[InterestRow]:
        """One line per account and calendar month; a month that adds up to nothing has none."""
        by_id = {a.id: a for a in accounts}
        with self.instance.store.session() as session:
            counted = session.bank_interest(list(by_id))
            income = session.category_by_key(INCOME) if counted else None
        this = f"{self.today():%Y-%m}"
        months: dict[tuple[int, str], list[Interest]] = {}
        for i in counted:
            months.setdefault((i.account_id, f"{i.day:%Y-%m}"), []).append(i)
        found: list[InterestRow] = []
        last: dict[int, date] = {}
        for (account_id, month), parts in months.items():
            row = InterestRow(
                by_id[account_id], tuple(parts), last.get(account_id), income, month >= this
            )
            last[account_id] = row.day
            if row.minor:
                found.append(row)
        return found

    def interest_of(self, account_id: int, month: str) -> InterestRow | None:
        account = self.instance.ledger.account(account_id)
        rows = [] if account is None else self.interest([account])
        return next((r for r in rows if f"{r.day:%Y-%m}" == month), None)

    def interest_start(self, row: InterestRow) -> date | None:
        """The day the first of a month's interest was counted from: the one before it, or the
        start of its account at the bank."""
        if row.before is not None:
            return row.before
        first = row.parts[0].link_id
        return next(
            (
                link.base_day
                for c in self.instance.banks.connections()
                for link in c.links
                if link.id == first
            ),
            None,
        )

    def _rows(self, transactions: Sequence[Transaction]) -> list[Row]:
        if not transactions:
            return []
        ids = [t.item_id for t in transactions]
        with self.instance.store.session() as session:
            links = session.pays_links(transactions=ids)
            documents = {
                link.document: session.get_document(link.document)
                for link in links
                if link.state in (CONFIRMED, PROPOSED)
            }
        asked = {q.item_id for q in self.instance.chat.questions() if q.item_id is not None}
        placed = self.instance.categories.placed(ids)
        filing = self._filing()
        everyday = {a.id for a in self.instance.ledger.accounts() if a.kind == EVERYDAY}
        plans = {(s.account_id, s.key, s.currency): s for s in self.instance.subscriptions.listed()}
        rows: list[Row] = []
        for t in transactions:
            mine = [link for link in links if link.transaction == t.item_id]
            confirmed = [link for link in mine if link.state == CONFIRMED]
            on_today = t.item_id in asked or any(link.state == PROPOSED for link in mine)
            document = documents.get(confirmed[0].document) if confirmed else None
            if confirmed:
                state = MATCHED
            elif on_today:
                state = NEEDS_YOU
            elif t.scope_id not in filing or t.account_id not in everyday:
                state = NO_PAPER_NEEDED
            else:
                state = NO_PAPER_YET
            maybe = tuple(
                Maybe(link.id, found)
                for link in mine
                if link.state == PROPOSED and (found := documents.get(link.document)) is not None
            )
            key = group_key(t.payee, t.payee_iban) if t.amount_minor < 0 else None
            plan = plans.get((t.account_id, key or "", t.currency))
            every, called = (plan.cadence, plan.given) if plan else (None, None)
            cat, why = placed.get(t.item_id, (None, None))
            rows.append(Row(t, state, document, on_today, maybe, every, called, cat, why))
        return rows

    # ── what comes back (SUB-008, SUB-009) ─────────────────────────────────
    def plans(self, scope_ids: Sequence[int] | None) -> list[Plan]:
        return [self._plan(s) for s in self.instance.subscriptions.listed(self._ids(scope_ids))]

    def _plan(self, sub: Subscription) -> Plan:
        service = self.instance.subscriptions
        with self.instance.store.session() as session:
            papers = [d for i in service.contracts(sub) if (d := session.get_document(i))]
        about = [s.name for s in self.instance.subjects.about(sub.item_id)]
        what = (papers[0].title if papers else None) or ", ".join(about) or None
        new = any(
            not t.closed and t.source == "subscriptions"
            for t in self.instance.todos.following(sub.item_id)
        )
        if new:
            tag: str | None = NEW
        elif went_up(sub.previous, sub.minor):
            tag = WENT_UP
        elif sub.cadence != MONTH and sub.cancel_by is not None:
            tag = CANCEL_BY
        elif sub.kind is not None and sub.fixed_until is not None:
            tag = FIXED_UNTIL if sub.fixed_until >= self.instance.clock().date() else RUNS_ON
        else:
            tag = None
        last = sub.last_paid
        return Plan(sub, what, None if last is None else next_date(last, sub.cadence), tag)

    def opened_plan(self, item_id: int) -> OpenedPlan | None:
        service = self.instance.subscriptions
        try:
            sub = service.get(item_id)
        except ActionRefused:
            return None
        account = None if sub.account_id is None else self.instance.ledger.account(sub.account_id)
        txs = service.payments(sub)[:LATEST]
        older = [*(-t.amount_minor for t in txs[1:]), None]
        payments = tuple(
            PlanPayment(t, went_up(before, -t.amount_minor))
            for t, before in zip(txs, older, strict=True)
        )
        with self.instance.store.session() as session:
            papers = tuple(d for i in service.contracts(sub) if (d := session.get_document(i)))
        date_todo = sub.cadence != MONTH and (sub.cancel_by or sub.renews_on) is not None
        with self.instance.store.session() as session:
            compare = session.get_fact(sub.compare_fact) if sub.compare_fact else None
            paid = session.get_fact(sub.device_fact) if sub.device_fact else None
        return OpenedPlan(
            self._plan(sub),
            account.last4 if account else "",
            account.called if account else None,
            tuple(self.instance.subjects.about(sub.item_id)),
            payments,
            papers,
            date_todo,
            date.fromisoformat(compare.value) if compare and compare.value else None,
            paid is not None,
        )

    # ── a payment, opened (LED-020) ────────────────────────────────────────
    def opened(self, item_id: int, scope_ids: Sequence[int] | None = None) -> Opened | None:
        found = self.instance.ledger.transaction(item_id)
        if found is None:
            return None
        transaction = found[0]
        if scope_ids is not None and transaction.scope_id not in scope_ids:
            return None
        account: Account | None = self.instance.ledger.account(transaction.account_id)
        row = self._rows([transaction])[0]
        paid = self.instance.reconciliation.paid_by(item_id)
        papers = tuple(
            Paper(document, link.matcher, link.created_by.startswith("user:"))
            for link, document in paid.confirmed
        )
        folder = None
        if papers:
            first = papers[0].document
            tree: Tree = self.instance.archive.tree(first.scope_id)
            folder = tree.path(first.folder_id)
        choices = () if papers else self.choices(transaction)
        plan = self._plan_of(transaction)
        by_plan = row.placed is not None and row.placed.source == "plan"
        return Opened(
            row,
            account.last4 if account else "",
            account.called if account else None,
            papers,
            folder,
            choices,
            plan.called if plan is not None and by_plan else None,
            self._before(row),
            None if plan is None else self._coming(plan),
        )

    def _coming(self, plan: Subscription) -> date | None:
        """The day a subscription is paid next, unless that day is already gone."""
        found = None if plan.last_paid is None else next_date(plan.last_paid, plan.cadence)
        return None if found is None or found < self.today() else found

    def _plan_of(self, t: Transaction) -> Subscription | None:
        """The active subscription a payment is one of (SUB-008)."""
        key = group_key(t.payee, t.payee_iban) if t.amount_minor < 0 else None
        return next(
            (
                s
                for s in self.instance.subscriptions.listed()
                if (s.account_id, s.key, s.currency) == (t.account_id, key, t.currency)
            ),
            None,
        )

    def _before(self, row: Row) -> Before | None:
        """The payments of its area with the same other side, going the same way (LED-032)."""
        this = row.transaction
        key = group_key(this.payee, this.payee_iban)
        if key is None or (row.placed is not None and row.placed.source == OWN):
            return None
        same = [
            t
            for a in self.instance.ledger.accounts([this.scope_id])
            for t in self.instance.ledger.transactions(a.id)
            if (t.amount_minor < 0) == (this.amount_minor < 0)
            and t.currency == this.currency
            and group_key(t.payee, t.payee_iban) == key
        ]
        month = [
            t
            for t in same
            if (t.booked.year, t.booked.month) == (this.booked.year, this.booked.month)
        ]
        older = [t for t in same if (t.booked, t.item_id) < (this.booked, this.item_id)]
        return Before(
            len(month),
            sum(t.amount_minor for t in month),
            max(older, key=lambda t: (t.booked, t.item_id), default=None),
        )

    # ── where the money went (BUD-001) ─────────────────────────────────────
    def spent(self, scope_ids: Sequence[int] | None) -> Spending | None:
        found = self.instance.categories.spending(self._ids(scope_ids))
        return found if found.lines or found.other else None

    # ── link a paper (LED-026) ─────────────────────────────────────────────
    def choices(self, transaction: Transaction, narrow: str = "") -> tuple[Document, ...]:
        """Open invoices and receipts in its currency, any area: the same amount first, then the
        closest date, narrowed by a part of the title."""
        paid = self.instance.reconciliation.paid_by(transaction.item_id)
        words = narrow.casefold().strip()
        amount = abs(transaction.amount_minor)

        def order(d: Document) -> tuple[int, int, int]:
            days = abs((d.date - transaction.booked).days) if d.date else 10**6
            return (d.amount_minor != amount, days, d.item_id)

        found = [d for d in paid.choices if not words or words in d.title.casefold()]
        return tuple(sorted(found, key=order)[:CHOICES])


__all__ = [
    "CHOICES",
    "MATCHER",
    "PAGE",
    "Figure",
    "Holder",
    "InterestRow",
    "Maybe",
    "MoneyView",
    "Opened",
    "Page",
    "Row",
    "due_day",
]


def _by_hand(worth: Worth | None) -> Did | None:
    if worth is None:
        return None
    return Did(0, 0, 0, worth.put_in, None, worth.given, worth.added)


def _fetched(
    connection: BankConnection | None, key: str, currency: str
) -> tuple[str | None, datetime | None]:
    """Which connection reads an account and when it last did (LED-030)."""
    if connection is None:
        return None, None
    at = next(
        (
            link.last_fetch_at
            for link in connection.links
            if (link.key, link.currency) == (key, currency)
        ),
        None,
    )
    return connection.bank, at
