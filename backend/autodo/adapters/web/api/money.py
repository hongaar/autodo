"""Money's endpoints (LED-016 to LED-026, SUB-008 to SUB-010). Money never pays (LED-024): the only
changes are which papers a payment pays, through reconciliation (LED-025, LED-026), and a user's
answers about a subscription (SUB-007), each with its undo."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done, Money
from autodo.adapters.web.api.contracts._common import Link
from autodo.adapters.web.api.contracts.money import (
    Account,
    BankSays,
    Behind,
    Choice,
    Choices,
    LinkPaper,
    Maybe,
    MoneyHome,
    PaidPaper,
    PaymentDetail,
    PaymentRow,
    Payments,
    Plan,
    PlanContract,
    PlanDates,
    PlanDetail,
    PlanPayment,
    Pressed,
    Sentence,
    SetDates,
    SetTerms,
    Undo,
)
from autodo.adapters.web.api.contracts.office import SubjectRef
from autodo.adapters.web.api.today import asking_about, todos_following
from autodo.core.reconciliation import MATCHER
from autodo.instance import Instance
from autodo.money import Figure, Holder, MoneyView, Page, Row
from autodo.money import Plan as Found
from autodo.ports.archive import Document
from autodo.reconciliation import ActionRefused
from autodo.scopes import ActionRefused as LinkRefused
from autodo.subscriptions import DATES, DISMISS, STOP, TERMS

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
        every=row.every,  # type: ignore[arg-type]
        maybe=[
            Maybe(
                link=m.link_id,
                paper=_paper(m.document),
                day=m.document.date,
                amount=_amount(m.document),
                area=areas.area_of(m.document.scope_id),
            )
            for m in row.maybe
        ],
    )


def _plan(found: Found, areas: _deps.Areas) -> Plan:
    sub = found.subscription
    return Plan(
        id=str(sub.item_id),
        area=areas.area_of(sub.scope_id),
        who=sub.name,
        what=found.what,
        kind=sub.kind,  # type: ignore[arg-type]
        every=sub.cadence,  # type: ignore[arg-type]
        next=found.next,
        amount=_money(sub.minor, sub.currency),
        tag=found.tag,  # type: ignore[arg-type]
        cancel_by=sub.cancel_by,
        fixed_until=sub.fixed_until if sub.kind else None,
    )


def _paper(document: Document) -> Link:
    return Link(place="papers", id=str(document.item_id), title=document.title)


def _amount(document: Document) -> Money | None:
    if document.amount_minor is None or document.currency is None:
        return None
    return _money(document.amount_minor, document.currency)


def _choice(document: Document, amount: int, areas: _deps.Areas) -> Choice:
    return Choice(
        paper=_paper(document),
        day=document.date,
        amount=_amount(document),
        area=areas.area_of(document.scope_id),
        same_amount=document.amount_minor == abs(amount),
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
        plans=[_plan(p, areas) for p in view.plans(ids)],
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
                paper=_paper(p.document),
                how="by_hand" if p.by_hand else "unique" if p.matcher == MATCHER else "other",
            )
            for p in opened.papers
        ],
        folder=opened.folder,
        asks=asking_about(instance, payment, pays=False),
        choices=[_choice(d, t.amount_minor, areas) for d in opened.choices],
    )


@router.get("/money/payments/{payment}/papers", response_model=Choices)
def choices(
    payment: int,
    _user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    narrow: Annotated[str, Query(max_length=200)] = "",
) -> Choices:
    """What Link a paper offers, narrowed by a part of the title (LED-026.a)."""
    found = instance.ledger.transaction(payment)
    if found is None:
        raise ApiError(404, "not_found")
    t = found[0]
    view = MoneyView(instance)
    return Choices(choices=[_choice(d, t.amount_minor, areas) for d in view.choices(t, narrow)])


@router.post("/money/payments/{payment}/papers", response_model=Pressed)
def link(payment: int, body: LinkPaper, user: _deps.User, instance: Inst) -> Pressed:
    """Link a paper by hand, confirmed, with Undo (REC-009, LED-026.b)."""
    if instance.ledger.transaction(payment) is None:
        raise ApiError(404, "not_found")
    try:
        link_id = instance.reconciliation.link(user, payment, body.paper)
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    if link_id is None:
        raise ApiError(409, "conflict")
    return Pressed(undo=f"link:{link_id}")


@router.post("/money/matches/{link}/confirm", response_model=Pressed)
def confirm(link: int, user: _deps.User, instance: Inst) -> Pressed:
    """Confirm a proposed paper (LED-025.a)."""
    try:
        instance.reconciliation.confirm(user, link)
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"confirm:{link}")


@router.post("/money/matches/{link}/dismiss", response_model=Pressed)
def dismiss(link: int, user: _deps.User, instance: Inst) -> Pressed:
    """Not this: the proposed paper goes and is not proposed again (REC-003, LED-025.b)."""
    try:
        action = instance.reconciliation.dismiss(user, link)
    except ActionRefused:
        raise ApiError(409, "conflict") from None
    if action is None:
        raise ApiError(409, "conflict")
    return Pressed(undo=f"dismiss:{action}")


@router.get("/money/plans/{plan}", response_model=PlanDetail)
def plan(plan: int, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> PlanDetail:
    """A subscription, opened (SUB-009)."""
    opened = MoneyView(instance).opened_plan(plan)
    if opened is None:
        raise ApiError(404, "not_found")
    sub = opened.plan.subscription
    return PlanDetail(
        row=_plan(opened.plan, areas),
        since=sub.first_paid,
        account=opened.number,
        previous=None if sub.previous is None else _money(sub.previous, sub.currency),
        asks=asking_about(instance, plan, pays=False) + todos_following(instance, plan),
        dates=PlanDates(
            renews_on=sub.renews_on,
            renews_from=sub.renews_from,  # type: ignore[arg-type]
            cancel_by=sub.cancel_by,
            cancel_from=sub.cancel_from,  # type: ignore[arg-type]
            todo=opened.date_todo,
        ),
        contract=None
        if sub.kind is None
        else PlanContract(
            kind=sub.kind,  # type: ignore[arg-type]
            fixed_until=sub.fixed_until,
            fixed_from=sub.fixed_from,  # type: ignore[arg-type]
            notice=sub.notice,
            after_term=sub.after_term,  # type: ignore[arg-type]
            device_paid_off=sub.device_paid_off,
            compare_on=opened.compare_on,
            paid_off_todo=opened.paid_off_todo,
        ),
        about=[SubjectRef(id=str(s.item_id), name=s.name) for s in opened.about],
        payments=[
            PlanPayment(
                id=str(p.transaction.item_id),
                day=p.transaction.booked,
                amount=_money(p.transaction.amount_minor, p.transaction.currency),
                up=p.up,
            )
            for p in opened.payments
        ],
        papers=[_paper(d) for d in opened.papers],
    )


def _answer(user: str, instance: Instance, tool: str, plan: int, **inputs: object) -> Pressed:
    try:
        action = instance.subscriptions.answer(user, tool, plan, **inputs)
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"plan:{action}")


@router.post("/money/plans/{plan}/not-one", response_model=Pressed)
def not_a_plan(plan: int, user: _deps.User, instance: Inst) -> Pressed:
    """Not a subscription: it leaves the list and is never found again (SUB-007.a)."""
    return _answer(user, instance, DISMISS, plan)


@router.post("/money/plans/{plan}/stopped", response_model=Pressed)
def plan_stopped(plan: int, user: _deps.User, instance: Inst) -> Pressed:
    """It has stopped: out of the list until it is paid again (SUB-007.b)."""
    return _answer(user, instance, STOP, plan)


@router.post("/money/plans/{plan}/dates", response_model=Pressed)
def plan_dates(plan: int, body: SetDates, user: _deps.User, instance: Inst) -> Pressed:
    """Set Renews on and Cancel by (SUB-007.c)."""
    return _answer(
        user,
        instance,
        DATES,
        plan,
        renews_on=body.renews_on.isoformat() if body.renews_on else "",
        cancel_by=body.cancel_by.isoformat() if body.cancel_by else "",
    )


@router.post("/money/plans/{plan}/terms", response_model=Pressed)
def plan_terms(plan: int, body: SetTerms, user: _deps.User, instance: Inst) -> Pressed:
    """Change the contract: the end of its fixed term, the notice, a phone's paid-off date
    (SUB-016)."""
    return _answer(
        user,
        instance,
        TERMS,
        plan,
        fixed_until=body.fixed_until.isoformat() if body.fixed_until else "",
        notice=body.notice or "",
        device_paid_off=body.device_paid_off.isoformat() if body.device_paid_off else "",
    )


@router.post("/money/undo", response_model=Done)
def undo(body: Undo, user: _deps.User, instance: Inst) -> Done:
    """Take a press back: the proposal or the payment is as it was (LED-025.c, LED-026.b)."""
    kind, _, key = body.undo.partition(":")
    if not key.isdigit():
        raise ApiError(422, "invalid", {"undo": "unknown"})
    reconciliation = instance.reconciliation
    try:
        if kind == "confirm":
            reconciliation.unconfirm(user, int(key))
        elif kind == "dismiss":
            reconciliation.undismiss(user, int(key))
        elif kind == "link":
            reconciliation.unlink(user, int(key))
        elif kind == "plan":
            instance.subscriptions.undo(user, int(key))
        else:
            raise ApiError(422, "invalid", {"undo": "unknown"})
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Done()
