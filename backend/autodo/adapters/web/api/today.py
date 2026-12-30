"""Today's endpoints (BRF-006): one read, and one call per press that answers with Today as it
is now. The rules are in the Today service; this module only maps them to the contract."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api._events import event_line
from autodo.adapters.web.api._mailtext import from_mail
from autodo.adapters.web.api._updates import update_of
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts._common import Fact, Update
from autodo.adapters.web.api.contracts.today import (
    AnswerChoice,
    Card,
    CardDetail,
    Change,
    Changed,
    Choices,
    Later,
    Pressed,
    ShowUpdate,
    Today,
    Wrote,
)
from autodo.adapters.web.app import Web
from autodo.core.assistant.today import Card as Found
from autodo.core.reconciliation import PAYS
from autodo.instance import Instance
from autodo.scopes import ActionRefused
from autodo.today import CardGone, Health, PressRefused, Report
from autodo.today import Choices as FoundChoices
from autodo.todos import ActionRefused as TodoRefused

router = APIRouter()
REFUSED = (CardGone, PressRefused, ActionRefused, TodoRefused)
Inst = Annotated[Instance, Depends(_deps.instance)]
WebApp = Annotated[Web, Depends(_deps.web)]


def _news(request: Request, user: _deps.User, instance: Inst) -> Update | None:
    """A newer version of autodo for this user, on the page they opened (REL-024)."""
    return update_of(instance.release_check.notice(user, _deps.page(request)[0]))


News = Annotated[Update | None, Depends(_news)]


def _health(web: Web) -> Health:
    return web.health_report


def card_of(c: Found) -> Card:
    return Card.model_validate(
        {
            "id": c.id,
            "area": c.area,
            "kind": c.kind,
            "problem": c.problem,
            "title": c.title,
            "why": c.why,
            "due": c.due,
            "since": c.since,
            "open_label": c.open_words,
            "done_label": c.done_words,
            "answers": [{"id": a.id, "label": a.label} for a in c.answers],
            "stamp": c.stamp,
            "can_later": c.can_later,
            "can_drop": c.can_drop,
            "can_skip": c.can_skip,
            "goes_to": None if c.goes_to is None else {"place": c.goes_to[0], "id": c.goes_to[1]},
            "fix": c.fix,
            "cause": None
            if c.cause is None
            else {"kind": c.cause.kind, "name": c.cause.name, "until": c.cause.until},
            "proposal": None
            if c.proposal is None
            else {"code": c.proposal.code, "facts": c.proposal.facts},
            "asks": None
            if c.asks is None
            else {
                "kind": c.asks.kind,
                "one": c.asks.one,
                "other": c.asks.other,
                "amount": None
                if c.asks.amount is None
                else {"minor": c.asks.amount[0], "currency": c.asks.amount[1]},
            },
            "later": c.later,
        }
    )


def _today(instance: Instance, report: Report, areas: _deps.Areas, news: Update | None) -> Today:
    return Today.model_validate(
        {
            "today": report.today,
            "weather": report.weather,
            "without_fog": report.without_fog,
            "cards": [card_of(c) for c in report.cards],
            "outlook": [
                {
                    "day": c.day,
                    "kind": c.kind,
                    "title": c.title,
                    "what": c.what,
                    "key": c.key,
                    "area": c.area,
                    "vat": None
                    if c.vat_minor is None
                    else {"minor": c.vat_minor, "currency": "EUR"},
                    "link": None
                    if c.link is None
                    else {"place": c.link[0], "id": str(c.link[1]), "title": c.link[2]},
                    "event": str(c.item_id) if c.kind == "event" else None,
                }
                for c in report.outlook
            ],
            "outlook_more": report.outlook_more,
            "events": [event_line(instance, e, areas) for e in report.events],
            "update": news,
            "put_away": {
                "mail": report.put_away.mail,
                "papers": report.put_away.papers,
                "money": report.put_away.money,
                "noise": report.put_away.noise,
            },
        }
    )


def _pressed(
    instance: Instance, web: Web, areas: _deps.Areas, news: Update | None, done: bool = True
) -> Pressed:
    return Pressed(
        today=_today(instance, instance.today.report(areas, _health(web)), areas, news), done=done
    )


def _refused(exc: Exception) -> ApiError:
    if isinstance(exc, CardGone):
        return ApiError(409, "conflict")
    return ApiError(422, "invalid", {"card": "refused"})


def cards(instance: Instance, ids: list[str]) -> list[Card]:
    """The cards with these ids that still wait, in that order; gone ones left out."""
    found: list[Card] = []
    for card_id in ids:
        try:
            found.append(card_of(instance.today.card(card_id)))
        except CardGone:
            continue
    return found


def todos_following(instance: Instance, item_id: int) -> list[Card]:
    """The cards of the open todos that follow an item up, put off or not (MTR-030.a, ARC-030.a)."""
    return cards(
        instance, [f"todo:{t.item_id}" for t in instance.todos.following(item_id) if not t.closed]
    )


def asking_about(instance: Instance, item_id: int, *, pays: bool = True) -> list[Card]:
    """The question cards on Today about an item, for its sheet (BRF-025). ``pays=False`` leaves
    out proposed pays links, which a payment shows as its own (LED-025)."""
    found = instance.today.asking(item_id)
    if not pays:
        with instance.store.session() as session:
            matches = {f"link:{x.id}" for x in session.proposed_links() if x.type == PAYS}
        found = [c for c in found if c.id not in matches]
    return [card_of(c) for c in found]


@router.get("/today", response_model=Today)
def today(
    _user: _deps.User, instance: Inst, web: WebApp, areas: _deps.AreaFilter, news: News
) -> Today:
    return _today(instance, instance.today.report(areas, _health(web)), areas, news)


def _choices(found: FoundChoices | None) -> Choices | None:
    if found is None:
        return None
    return Choices(sender=found.sender)


def _detail(instance: Instance, web: Web, card: str) -> CardDetail:
    try:
        found = instance.today.card(card, _health(web))
    except CardGone:
        raise ApiError(404, "not_found") from None
    opened = instance.today.opened(found)
    mail = next((from_mail(instance, i) for p, i, _ in opened.sources if p == "mail"), None)
    return CardDetail.model_validate(
        {
            "card": card_of(found),
            "body": opened.body,
            "facts": [Fact.of(k, v) for k, v in opened.facts],
            "steps": [
                {
                    "text": step.text,
                    "actions": [
                        {
                            "kind": o.kind.value,
                            "value": o.value,
                            "label": o.label,
                            "came_from": o.came_from,
                        }
                        for o in step.offers
                    ],
                }
                for step in opened.steps
            ],
            "go": None if opened.link is None else {"url": opened.link, "label": opened.link_label},
            "copy_values": [{"key": k, "value": v} for k, v in opened.copy],
            "draft": None
            if opened.draft is None
            else {"to": opened.draft_to, "subject": opened.draft_subject, "body": opened.draft},
            "sources": [
                {"place": p, "id": str(i), "title": t}
                for p, i, t in opened.sources
                if not (p == "mail" and mail is not None and str(i) == mail.id)
            ],
            "mail": mail,
            "writes_how": instance.today.writes_how(found),
            "choices": _choices(instance.today.choices(found)),
        }
    )


@router.get("/today/cards/{card}", response_model=CardDetail)
def card(card: str, _user: _deps.User, instance: Inst, web: WebApp) -> CardDetail:
    return _detail(instance, web, card)


@router.post("/today/cards/{card}/how", response_model=Wrote)
def how(card: str, _user: _deps.User, instance: Inst, web: WebApp) -> Wrote:
    """Steps for a todo without them, written once (TDO-012)."""
    try:
        written = instance.today.write_how(card)
    except REFUSED as exc:
        raise _refused(exc) from None
    return Wrote(detail=_detail(instance, web, card), written=written)


@router.post("/today/cards/{card}/change", response_model=Changed)
def change(card: str, choice: Change, user: _deps.User, instance: Inst) -> Changed:
    """One choice of ``Improve this`` (BRF-029)."""
    try:
        what, value = instance.today.change(user, card, choice.what, choice.value)
    except REFUSED as exc:
        raise _refused(exc) from None
    return Changed.model_validate({"undo": {"what": what, "value": value}})


@router.post("/today/cards/{card}/done", response_model=Pressed)
def done(
    card: str, user: _deps.User, instance: Inst, web: WebApp, areas: _deps.AreaFilter, news: News
) -> Pressed:
    try:
        worked = instance.today.done(user, card, _health(web))
    except REFUSED as exc:
        raise _refused(exc) from None
    return _pressed(instance, web, areas, news, worked)


@router.post("/today/cards/{card}/answer", response_model=Pressed)
def answer(
    card: str,
    choice: AnswerChoice,
    user: _deps.User,
    instance: Inst,
    web: WebApp,
    areas: _deps.AreaFilter,
    news: News,
) -> Pressed:
    try:
        instance.today.answer(user, card, choice.answer)
    except REFUSED as exc:
        raise _refused(exc) from None
    return _pressed(instance, web, areas, news)


@router.post("/today/cards/{card}/later", response_model=Pressed)
def later(
    card: str,
    choice: Later,
    user: _deps.User,
    instance: Inst,
    web: WebApp,
    areas: _deps.AreaFilter,
    news: News,
) -> Pressed:
    try:
        instance.today.later(user, card, choice.until)
    except REFUSED as exc:
        raise _refused(exc) from None
    return _pressed(instance, web, areas, news)


@router.post("/today/cards/{card}/not-needed", response_model=Pressed)
def not_needed(
    card: str, user: _deps.User, instance: Inst, web: WebApp, areas: _deps.AreaFilter, news: News
) -> Pressed:
    try:
        instance.today.not_needed(user, card)
    except REFUSED as exc:
        raise _refused(exc) from None
    return _pressed(instance, web, areas, news)


@router.post("/today/cards/{card}/not-for-me", response_model=Pressed)
def not_for_me(
    card: str, user: _deps.User, instance: Inst, web: WebApp, areas: _deps.AreaFilter, news: News
) -> Pressed:
    try:
        instance.today.not_for_me(user, card)
    except REFUSED as exc:
        raise _refused(exc) from None
    return _pressed(instance, web, areas, news)


@router.post("/today/cards/{card}/undo", response_model=Pressed)
def undo(
    card: str, user: _deps.User, instance: Inst, web: WebApp, areas: _deps.AreaFilter, news: News
) -> Pressed:
    try:
        instance.today.undo(user, card)
    except REFUSED as exc:
        raise _refused(exc) from None
    return _pressed(instance, web, areas, news)


@router.put("/today/update", response_model=Done)
def show_update(body: ShowUpdate, user: _deps.User, instance: Inst) -> Done:
    """Not now on the notice of a newer version, and its Undo (REL-024.c)."""
    if body.show:
        instance.release_check.undismiss(user)
    else:
        instance.release_check.dismiss(user)
    return Done()
