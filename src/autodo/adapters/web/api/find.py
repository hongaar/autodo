"""Find or ask's endpoints (SRH-013 to SRH-017, CHT-017 to CHT-019): they call the Find service."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Money
from autodo.adapters.web.api.contracts._common import Fact, Link, Place
from autodo.adapters.web.api.contracts.find import (
    Answered,
    Asked,
    AskedBefore,
    Group,
    Known,
    Match,
    Matches,
    Opened,
    Question,
    Subject,
)
from autodo.find import Answer, Found, Groups, Missing
from autodo.find import Match as FoundMatch
from autodo.instance import Instance
from autodo.scopes import ActionRefused

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


def _match(m: FoundMatch, areas: _deps.Areas) -> Match:
    return Match(
        id=str(m.id),
        area=areas.area_of(m.scope_id),
        kind=m.kind,
        title=m.title,
        line=m.line,
        day=m.day,
        amount=None
        if m.amount is None
        else Money(minor=m.amount.minor, currency=m.amount.currency),
    )


def _group(found: Found, areas: _deps.Areas) -> Group:
    return Group(matches=[_match(m, areas) for m in found.matches], more=found.more)


def _matches(found: Groups, areas: _deps.Areas) -> Matches:
    return Matches(
        subjects=_group(found.subjects, areas),
        mail=_group(found.mail, areas),
        papers=_group(found.papers, areas),
        money=_group(found.money, areas),
        can_ask=found.can_ask,
    )


def _answered(a: Answer, areas: _deps.Areas) -> Answered:
    return Answered(
        id=str(a.id),
        area=areas.area_of(a.scope_id),
        question=a.question,
        state=a.state,
        text=a.text,
        known=a.known,
        sources=[Link(place=s.place, id=str(s.id), title=s.title) for s in a.sources],
    )


@router.get("/find", response_model=Matches)
def search(
    user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    q: Annotated[str, Query(max_length=200)] = "",
    place: Place | None = None,
) -> Matches:
    found = instance.find.find(user, q, areas.chosen, place)
    return _matches(found, areas)


@router.get("/find/items/{item}", response_model=Opened)
def item(item: int, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Opened:
    try:
        found = instance.find.opened(item)
    except (ActionRefused, Missing):
        raise ApiError(404, "not_found") from None
    return Opened(
        id=str(found.id),
        area=areas.area_of(found.scope_id),
        place=found.place,
        title=found.title,
        short=found.short,
        facts=[Fact(key=k, value=v) for k, v in found.facts],
        link=Link(place=found.place, id=str(found.id), title=found.title),
    )


@router.get("/find/subjects/{subject}", response_model=Subject)
def subject(subject: int, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Subject:
    try:
        found = instance.find.subject(subject)
    except (ActionRefused, Missing):
        raise ApiError(404, "not_found") from None
    return Subject(
        id=str(found.id),
        area=areas.area_of(found.scope_id),
        name=found.name,
        kind=found.kind,
        knows=[
            Known(id=str(k.id), label=k.label, text=k.text, sensitive=k.sensitive)
            for k in found.knows
        ],
        mail=found.counts["mail"],
        papers=found.counts["papers"],
        money=found.counts["money"],
    )


@router.post("/find/ask", response_model=Answered)
def ask(body: Question, user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Answered:
    if body.area is not None and body.area not in areas.ids:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        found = instance.find.ask(user, body.question, body.area)
    except (ActionRefused, Missing):
        raise ApiError(422, "invalid", {"question": "refused"}) from None
    return _answered(found, areas)


@router.get("/find/answers/{conversation}", response_model=Answered)
def answer(
    conversation: int, user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> Answered:
    try:
        found = instance.find.answer(user, conversation)
    except (ActionRefused, Missing):
        raise ApiError(404, "not_found") from None
    return _answered(found, areas)


@router.get("/find/asked", response_model=AskedBefore)
def asked(user: _deps.User, instance: Inst) -> AskedBefore:
    return AskedBefore(
        asked=[
            Asked(id=str(a.id), question=a.question, at=a.at) for a in instance.find.asked(user)
        ],
        tries=instance.find.tries(),
    )
