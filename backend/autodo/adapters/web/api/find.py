"""Find or ask's endpoints (SRH-013 to SRH-017, CHT-017 to CHT-019): they call the Find service."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Money
from autodo.adapters.web.api.contracts._common import Fact, Link, Place
from autodo.adapters.web.api.contracts.find import (
    Answered,
    Asked,
    AskedBefore,
    AskOn,
    Group,
    Known,
    Match,
    Matches,
    Opened,
    Question,
    Step,
    Subject,
    Turn,
)
from autodo.adapters.web.api.today import asking_about
from autodo.find import RECENT_CHATS, Answer, Found, Groups, Missing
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
        turns=[
            Turn(
                question=t.question,
                state=t.state,
                text=t.text,
                known=t.known,
                sources=[Link(place=s.place, id=str(s.id), title=s.title) for s in t.sources],
                steps=[
                    Step(tool=s.tool, about=s.about, summary=s.summary, failed=s.failed)
                    for s in t.steps
                ],
            )
            for t in a.turns
        ],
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
        questions=asking_about(instance, found.id, pays=found.place != "money"),
        facts=[Fact.of(k, v) for k, v in found.facts],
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


@router.post("/find/answers/{conversation}/ask", response_model=Answered)
def ask_on(
    conversation: int, body: AskOn, user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> Answered:
    try:
        found = instance.find.ask_on(user, conversation, body.question)
    except Missing:
        raise ApiError(404, "not_found") from None
    except ActionRefused:
        raise ApiError(409, "conflict", {"question": "refused"}) from None
    return _answered(found, areas)


@router.post("/find/answers/{conversation}/stop", response_model=Answered)
def stop(conversation: int, user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Answered:
    try:
        instance.find.stop(user, conversation)
        found = instance.find.answer(user, conversation)
    except (ActionRefused, Missing):
        raise ApiError(404, "not_found") from None
    return _answered(found, areas)


@router.get("/find/answers/{conversation}/events")
def events(
    conversation: int, user: _deps.User, instance: Inst, after: int = 0
) -> StreamingResponse:
    """The running answer's events as server-sent events, from number ``after`` (CHT-021)."""
    try:
        instance.find.answer(user, conversation)
    except (ActionRefused, Missing):
        raise ApiError(404, "not_found") from None

    def stream() -> Iterator[str]:
        for number, event in instance.find.follow(user, conversation, after):
            yield ": keep-alive\n\n" if event is None else f"id: {number}\n{event.encode()}"

    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


@router.get("/find/asked", response_model=AskedBefore)
def asked(
    user: _deps.User, instance: Inst, every: Annotated[bool, Query(alias="all")] = False
) -> AskedBefore:
    chats = instance.find.asked(user)
    shown = chats if every else chats[:RECENT_CHATS]
    return AskedBefore(
        asked=[Asked(id=str(a.id), question=a.question, at=a.at) for a in shown],
        more=len(chats) - len(shown),
        tries=instance.find.tries(),
    )
