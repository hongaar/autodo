"""Money in a few sentences: a read model over the ledger, reconciliation, VAT and net worth
(ledger/accounts-ledger LED-016 to LED-020, redesign-money design D1).

Nothing is stored here: every figure is worked out on request from what the other services hold.
The only changes Money makes go through reconciliation: which papers a payment pays (LED-025,
LED-026). No bank is called (P3, LED-024); amounts stay integer minor units (P10).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING

from autodo.core.archive.folders import Tree
from autodo.core.assistant.links import CONFIRMED, PROPOSED
from autodo.core.reconciliation import MATCHER, PAYABLE, Status
from autodo.core.vat import Direction, Length, Period
from autodo.net_worth import Line as WorthLine

if TYPE_CHECKING:
    from autodo.instance import Instance
    from autodo.ports.archive import Document
    from autodo.ports.ledger import Account, Transaction
    from autodo.vat import Filer

PAGE = 50
"""Payments per page (LED-019)."""
CHOICES = 20
"""Papers offered under Link a paper (LED-026)."""
CHANGE_DAYS = 30
"""Net worth's change is over this many days (design D4)."""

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


@dataclass(frozen=True, slots=True)
class Page:
    rows: tuple[Row, ...]
    more: int
    next: int | None


@dataclass(frozen=True, slots=True)
class Paper:
    document: Document
    matcher: str | None
    by_hand: bool


@dataclass(frozen=True, slots=True)
class Opened:
    row: Row
    number: str
    papers: tuple[Paper, ...]
    folder: str | None
    choices: tuple[Document, ...]
    """The papers it may be linked to, when it pays none yet (LED-026)."""


def due_day(period: Period, length: Length) -> date:
    """The last day of the month after the period; a yearly return by the end of March (D3)."""
    if length is Length.YEAR:
        return date(period.end.year + 1, 3, 31)
    first = period.end + timedelta(days=1)
    following = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    return following - timedelta(days=1)


def last_four(iban: str) -> str:
    return iban.replace(" ", "")[-4:]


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
        if before is not None and before[1] == currency:
            change = minor - before[0]
        behind = tuple(
            Behind(
                last_four(line.name) if line.kind == "account" else line.name,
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
        found = [
            Holder(
                f"bank:{a.id}",
                "bank",
                a.scope_id,
                None,
                last_four(a.iban),
                a.balance_minor,
                a.currency,
                a.balance_on,
            )
            for a in self.instance.ledger.accounts(ids)
        ]
        day = self.today()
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
                    )
                )
        return found

    # ── payments (LED-018, LED-019) ────────────────────────────────────────
    def payments(
        self, scope_ids: Sequence[int] | None, account: str | None = None, offset: int = 0
    ) -> Page:
        ids = self._ids(scope_ids)
        accounts = self.instance.ledger.accounts(ids)
        if account is not None:
            accounts = [a for a in accounts if f"bank:{a.id}" == account]
        transactions: list[Transaction] = []
        for a in accounts:
            transactions += self.instance.ledger.transactions(a.id)
        transactions.sort(key=lambda t: (t.booked, t.item_id), reverse=True)
        start = max(offset, 0)
        page = transactions[start : start + PAGE]
        more = max(len(transactions) - start - PAGE, 0)
        rows = self._rows(page)
        return Page(tuple(rows), more, start + PAGE if more else None)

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
        filing = self._filing()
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
            elif t.scope_id not in filing:
                state = NO_PAPER_NEEDED
            else:
                state = NO_PAPER_YET
            maybe = tuple(
                Maybe(link.id, found)
                for link in mine
                if link.state == PROPOSED and (found := documents.get(link.document)) is not None
            )
            rows.append(Row(t, state, document, on_today, maybe))
        return rows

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
        return Opened(row, last_four(account.iban) if account else "", papers, folder, choices)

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
    "Maybe",
    "MoneyView",
    "Opened",
    "Page",
    "Row",
    "due_day",
]
