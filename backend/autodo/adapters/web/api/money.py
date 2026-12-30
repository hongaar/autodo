"""Money's endpoints (LED-016 to LED-026, SUB-008 to SUB-010). Money never pays (LED-024): the only
changes are which papers a payment pays, through reconciliation (LED-025, LED-026), and a user's
answers about a subscription (SUB-007) or an account (LED-033, NW-011 to NW-013), each with its
undo."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done, Money
from autodo.adapters.web.api.contracts._common import Link
from autodo.adapters.web.api.contracts.history import Step
from autodo.adapters.web.api.contracts.money import (
    Account,
    AddAccount,
    BankSays,
    Before,
    Behind,
    Categories,
    CategoryRef,
    ChangeAccount,
    Choice,
    Choices,
    Difference,
    InterestDetail,
    Left,
    LinkPaper,
    Maybe,
    MoneyHome,
    PaidPaper,
    PayeeRef,
    Payees,
    PaymentDetail,
    PaymentRow,
    Payments,
    Plan,
    PlanContract,
    PlanDates,
    PlanDetail,
    PlanPayment,
    Pressed,
    SayDifference,
    Sentence,
    SetCategory,
    SetDates,
    SetLimit,
    SetName,
    SetTerms,
    SetValue,
    Spent,
    SpentLine,
    Undo,
)
from autodo.adapters.web.api.contracts.money import Did as DidRow
from autodo.adapters.web.api.contracts.office import SubjectRef
from autodo.adapters.web.api.today import asking_about, todos_following
from autodo.categories import Spending
from autodo.core.assistant.tools import InvalidInput
from autodo.core.ledger.money import to_text
from autodo.core.reconciliation import MATCHER
from autodo.history import AUTODO
from autodo.instance import Instance
from autodo.money import NO_PAPER_NEEDED, Figure, Holder, InterestRow, MoneyView, Page, Row
from autodo.money import Before as Earlier
from autodo.money import Plan as Found
from autodo.ports.archive import Document
from autodo.ports.categories import Category
from autodo.ports.net_worth import Payee
from autodo.reconciliation import ActionRefused
from autodo.scopes import ActionRefused as LinkRefused
from autodo.subscriptions import DATES, DISMISS, RENAME, STOP, TERMS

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


def _category(instance: Instance, category: Category) -> CategoryRef:
    return CategoryRef(
        id=category.id,
        key=category.key,
        name=category.name,
        fixed=category.origin == "fixed",
        new=instance.categories.is_new(category),
        spending=category.spending,
    )


def _spent(instance: Instance, found: Spending | None, areas: _deps.Areas) -> Spent | None:
    if found is None:
        return None
    currency = found.currency
    return Spent(
        amount=_money(found.minor, currency),
        lines=[
            SpentLine(
                category=None if line.category is None else _category(instance, line.category),
                amount=_money(line.minor, currency),
                usual=None if line.usual is None else _money(line.usual, currency),
                left=None
                if line.left is None or line.limit_scope is None
                else Left(
                    limit=_money(line.left.limit, currency),
                    left=_money(line.left.left, currency),
                    area=line.limit_scope,
                ),
                areas=[a for a in line.areas if areas.area_of(a) is not None],
            )
            for line in found.lines
        ],
        other=[_money(minor, c) for c, minor in found.other],
    )


def _did(holder: Holder) -> DidRow | None:
    did = holder.did
    if did is None:
        return None

    def money(minor: int | None) -> Money | None:
        return None if minor is None else _money(minor, holder.currency)

    up = None if did.put_in is None or holder.minor is None else holder.minor - did.put_in
    return DidRow(
        interest=_money(did.interest, holder.currency),
        dividends=_money(did.dividends, holder.currency),
        moved=_money(did.moved, holder.currency),
        put_in=money(did.put_in),
        up=money(up),
        earlier=money(did.earlier),
        given=money(did.given),
        added=_money(did.added, holder.currency),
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
        fetched_from=holder.fetched_from,
        fetched_at=holder.fetched_at,
        account_kind=holder.account_kind,  # type: ignore[arg-type]
        did=_did(holder),
        payees=[PayeeRef(key=p.key, name=p.name) for p in holder.payees],
        difference=None
        if holder.difference is None
        else Difference(
            amount=_money(holder.difference.minor, holder.currency),
            since=holder.difference.since,
            asks=holder.asks,
        ),
        interest_in=holder.interest_in,  # type: ignore[arg-type]
        interest=None if holder.interest is None else _money(holder.interest, holder.currency),
        can_ask=holder.can_ask,
    )


def _interest_row(row: InterestRow, areas: _deps.Areas, instance: Instance) -> PaymentRow:
    """A month's interest among the payments (LED-039); the frontend names it."""
    return PaymentRow(
        id=row.id,
        account=f"bank:{row.account.id}",
        area=areas.area_of(row.account.scope_id),
        who=None,
        day=row.day,
        matched=None,
        amount=_money(row.minor, row.account.currency),
        state=NO_PAPER_NEEDED,  # type: ignore[arg-type]
        on_today=False,
        maybe=[],
        category=None if row.category is None else _category(instance, row.category),
        interest="growing" if row.growing else "whole",
    )


def _row(row: Row, areas: _deps.Areas, instance: Instance) -> PaymentRow:
    t = row.transaction
    return PaymentRow(
        category=None if row.category is None else _category(instance, row.category),
        id=str(t.item_id),
        account=f"bank:{t.account_id}",
        area=areas.area_of(t.scope_id),
        who=row.called or t.payee,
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
        who=sub.called,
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


def _page(page: Page, areas: _deps.Areas, instance: Instance) -> Payments:
    rows = [
        _interest_row(r, areas, instance)
        if isinstance(r, InterestRow)
        else _row(r, areas, instance)
        for r in page.rows
    ]
    return Payments(rows=rows, more=page.more, next=page.next)


@router.get("/money", response_model=MoneyHome)
def home(_user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> MoneyHome:
    view = MoneyView(instance)
    ids = in_view(areas)
    return MoneyHome(
        spent=_spent(instance, view.spent(ids), areas),
        sentences=[_sentence(f) for f in view.figures(ids)],
        accounts=[_account(h, areas) for h in view.accounts(ids)],
        payments=_page(view.payments(ids), areas, instance),
        plans=[_plan(p, areas) for p in view.plans(ids)],
    )


@router.get("/money/payments", response_model=Payments)
def payments(
    _user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    account: Annotated[str | None, Query()] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    category: Annotated[int | None, Query()] = None,
) -> Payments:
    found = MoneyView(instance).payments(in_view(areas), account, offset, category)
    return _page(found, areas, instance)


def _before(found: Earlier, currency: str) -> Before:
    last = found.last
    return Before(
        count=found.count,
        amount=_money(found.minor, currency),
        day=None if last is None else last.booked,
        last=None if last is None else _money(last.amount_minor, last.currency),
    )


@router.get("/money/payments/{payment}", response_model=PaymentDetail)
def payment(
    payment: int, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> PaymentDetail:
    opened = MoneyView(instance).opened(payment)
    if opened is None:
        raise ApiError(404, "not_found")
    t = opened.row.transaction
    return PaymentDetail(
        row=_row(opened.row, areas, instance),
        placed_by=None if opened.row.placed is None else opened.row.placed.source,  # type: ignore[arg-type]
        plan=opened.plan,
        next=opened.next,
        before=None if opened.before is None else _before(opened.before, t.currency),
        bank=BankSays(
            description=t.description,
            counterparty=t.counterparty or t.payee,
            booked=t.booked,
            account=opened.number,
            account_name=opened.account,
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


@router.get("/money/interest/{account}/{month}", response_model=InterestDetail)
def interest(
    account: int, month: str, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> InterestDetail:
    """A month's interest, opened: how it was worked out, and from which fetches (LED-039.b)."""
    view = MoneyView(instance)
    row = view.interest_of(account, month)
    if row is None:
        raise ApiError(404, "not_found")
    last, currency = row.parts[-1], row.account.currency
    return InterestDetail(
        row=_interest_row(row, areas, instance),
        balance=_money(last.balance_minor, currency),
        without=_money(last.balance_minor - row.minor, currency),
        start=view.interest_start(row),
        end=row.day,
        account=row.account.last4,
        account_name=row.account.called,
        bank=last.bank,
        steps=[
            Step(
                id=f"interest:{p.id}",
                at=p.fetched_at,
                who=AUTODO,
                code="interest.counted",
                facts={"minor": str(p.minor), "currency": currency, "bank": p.bank},
                reason="",
                learned=0,
                how=None,
                undo="never",
                action=None,
            )
            for p in reversed(row.parts)
        ],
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
        name=sub.name,
        since=sub.first_paid,
        account=opened.number,
        account_name=opened.account,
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


@router.post("/money/plans/{plan}/name", response_model=Pressed)
def plan_name(plan: int, body: SetName, user: _deps.User, instance: Inst) -> Pressed:
    """Give it another name; an empty one takes it away (SUB-019)."""
    return _answer(user, instance, RENAME, plan, name=body.name)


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


@router.get("/money/categories", response_model=Categories)
def categories(_user: _deps.User, instance: Inst) -> Categories:
    found = instance.categories.categories()
    return Categories(categories=[_category(instance, c) for c in found])


@router.post("/money/payments/{payment}/category", response_model=Pressed)
def set_category(payment: int, body: SetCategory, user: _deps.User, instance: Inst) -> Pressed:
    """Put a payment, and every payment to the same name, in a category (CAT-004)."""
    if body.category is None and not (body.new or "").strip():
        raise ApiError(422, "invalid", {"category": "required"})
    try:
        action = instance.categories.set(user, payment, body.category, body.new or "")
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"category:{action}")


@router.post("/money/limits", response_model=Pressed)
def set_limit(body: SetLimit, user: _deps.User, instance: Inst) -> Pressed:
    """Set, change or remove a category's monthly limit in an area (BUD-002)."""
    amount = body.amount
    try:
        action = instance.categories.set_limit(
            user,
            body.area,
            body.category,
            None if amount is None else amount.minor,
            "" if amount is None else amount.currency,
        )
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"category:{action}")


@router.get("/money/payees", response_model=Payees)
def payees(
    _user: _deps.User, instance: Inst, narrow: Annotated[str, Query(max_length=200)] = ""
) -> Payees:
    """Who payments may go to an account by hand through (NW-011)."""
    found = instance.net_worth.by_hand.payees(narrow)
    return Payees(payees=[PayeeRef(key=p.key, name=p.name) for p in found])


def _payees(refs: list[PayeeRef]) -> list[Payee]:
    return [Payee(p.key, p.name) for p in refs]


@router.post("/money/accounts", response_model=Pressed)
def add_account(body: AddAccount, user: _deps.User, instance: Inst) -> Pressed:
    """Add a savings or investment account by hand (NW-011)."""
    if body.value.minor < 0:
        raise ApiError(422, "invalid", {"value": "negative"})
    if body.on > instance.net_worth.today():
        raise ApiError(422, "invalid", {"on": "future"})
    try:
        action = instance.net_worth.by_hand.add(
            user,
            body.area,
            body.name,
            body.kind,
            body.value.currency,
            body.value.minor,
            body.on,
            body.put,
            _payees(body.payees),
        )
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"hand:{action}")


def _held(account: str) -> tuple[str, int]:
    """An account's id apart: ``bank`` or ``holding``, and its number."""
    kind, _, key = account.partition(":")
    if kind not in ("bank", "holding") or not key.isdigit():
        raise ApiError(404, "not_found")
    return kind, int(key)


@router.post("/money/accounts/{account}", response_model=Pressed)
def change_account(account: str, body: ChangeAccount, user: _deps.User, instance: Inst) -> Pressed:
    """Give an account another name or kind (LED-033, NW-013)."""
    kind, key = _held(account)
    try:
        if kind == "bank":
            action = instance.ledger.change_account(
                user, key, body.name, body.kind, body.put or 0, body.interest
            )
            return Pressed(undo=f"account:{action}")
        action = instance.net_worth.by_hand.change(
            user, key, body.name, body.kind, body.put, _payees(body.payees)
        )
    except (ActionRefused, LinkRefused, InvalidInput):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"hand:{action}")


@router.post("/money/accounts/{account}/difference", response_model=Pressed)
def say_difference(account: str, body: SayDifference, user: _deps.User, instance: Inst) -> Pressed:
    """What a difference with the bank's balance is (LED-040)."""
    kind, key = _held(account)
    if kind != "bank":
        raise ApiError(409, "conflict")
    try:
        action = instance.ledger.say_interest(user, key, difference=body.what)
    except (ActionRefused, LinkRefused, InvalidInput):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"account:{action}")


@router.post("/money/accounts/{account}/value", response_model=Pressed)
def set_value(account: str, body: SetValue, user: _deps.User, instance: Inst) -> Pressed:
    """What an account by hand was worth on a day (NW-012.b)."""
    kind, key = _held(account)
    if kind != "holding":
        raise ApiError(409, "conflict")
    if body.on > instance.net_worth.today():
        raise ApiError(422, "invalid", {"on": "future"})
    by_hand = instance.net_worth.by_hand
    try:
        if by_hand.get(key).currency != body.value.currency or body.value.minor < 0:
            raise ApiError(422, "invalid", {"value": "currency"})
        amount = to_text(body.value.minor, body.value.currency)
        action = by_hand.value(user, key, body.on, amount)
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"hand:{action}")


@router.post("/money/accounts/{account}/remove", response_model=Pressed)
def remove_account(account: str, user: _deps.User, instance: Inst) -> Pressed:
    """Remove an account by hand (NW-013)."""
    kind, key = _held(account)
    if kind != "holding":
        raise ApiError(409, "conflict")
    try:
        action = instance.net_worth.by_hand.remove(user, key)
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Pressed(undo=f"hand:{action}")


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
        elif kind == "category":
            instance.categories.undo(user, int(key))
        elif kind == "account":
            instance.ledger.undo_change(user, int(key))
        elif kind == "hand":
            instance.net_worth.by_hand.undo(user, int(key))
        else:
            raise ApiError(422, "invalid", {"undo": "unknown"})
    except (ActionRefused, LinkRefused):
        raise ApiError(409, "conflict") from None
    return Done()
