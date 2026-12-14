"""Money's endpoints (LED-016 to LED-021): every one a ``GET``; nothing here changes anything."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Money
from autodo.adapters.web.api.contracts._common import Link
from autodo.adapters.web.api.contracts.money import (
    Account,
    BankSays,
    Behind,
    MoneyHome,
    PaidPaper,
    PaymentDetail,
    PaymentRow,
    Payments,
    Sentence,
)
from autodo.adapters.web.api.today import asking_about
from autodo.core.reconciliation import MATCHER
from autodo.instance import Instance
from autodo.money import Figure, Holder, MoneyView, Page, Row

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


def in_view(areas: _deps.Areas) -> list[int] | None:
    """The area in view; ``None`` for All areas."""
    if areas.chosen is None:
        return None
    return [areas.chosen]


def _money(minor: int, currency: str) -> Money:
    return Money(minor=minor, currency=currency)


def _sentence(figure: Figure) -> Sentence:
    return Sentence(
        kind=figure.kind,  # type: ignore[arg-type]
        amount=_money(figure.minor, figure.currency),
        due=figure.due,
        change=None if figure.change is None else _money(figure.change, figure.currency),
        behind=[
            Behind(
                text=b.text,
                amount=_money(b.minor, b.currency),
                link=None
                if b.document is None
                else Link(place="papers", id=str(b.document.item_id), title=b.document.title),
                account=b.account,
            )
            for b in figure.behind
        ],
    )


def _account(holder: Holder, areas: _deps.Areas) -> Account:
    return Account(
        id=holder.id,
        kind=holder.kind,  # type: ignore[arg-type]
        area=areas.area_of(holder.scope_id),
        name=holder.name,
        number=holder.number,
        balance=None if holder.minor is None else _money(holder.minor, holder.currency),
        on=holder.on,
    )


def _row(row: Row, areas: _deps.Areas) -> PaymentRow:
    t = row.transaction
    return PaymentRow(
        id=str(t.item_id),
        account=f"bank:{t.account_id}",
        area=areas.area_of(t.scope_id),
        who=t.counterparty,
        day=t.booked,
        matched=None if row.matched is None else row.matched.title,
        amount=_money(t.amount_minor, t.currency),
        state=row.state,  # type: ignore[arg-type]
        on_today=row.on_today,
    )


def _page(page: Page, areas: _deps.Areas) -> Payments:
    return Payments(rows=[_row(r, areas) for r in page.rows], more=page.more, next=page.next)


@router.get("/money", response_model=MoneyHome)
def home(_user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> MoneyHome:
    view = MoneyView(instance)
    ids = in_view(areas)
    return MoneyHome(
        sentences=[_sentence(f) for f in view.figures(ids)],
        accounts=[_account(h, areas) for h in view.accounts(ids)],
        payments=_page(view.payments(ids), areas),
    )


@router.get("/money/payments", response_model=Payments)
def payments(
    _user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    account: Annotated[str | None, Query()] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Payments:
    return _page(MoneyView(instance).payments(in_view(areas), account, offset), areas)


@router.get("/money/payments/{payment}", response_model=PaymentDetail)
def payment(
    payment: int, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> PaymentDetail:
    opened = MoneyView(instance).opened(payment)
    if opened is None:
        raise ApiError(404, "not_found")
    t = opened.row.transaction
    return PaymentDetail(
        row=_row(opened.row, areas),
        bank=BankSays(
            description=t.description,
            counterparty=t.counterparty,
            booked=t.booked,
            account=opened.number,
        ),
        papers=[
            PaidPaper(
                paper=Link(place="papers", id=str(p.document.item_id), title=p.document.title),
                how="by_hand" if p.by_hand else "unique" if p.matcher == MATCHER else "other",
            )
            for p in opened.papers
        ],
        folder=opened.folder,
        asks=asking_about(instance, payment),
    )
