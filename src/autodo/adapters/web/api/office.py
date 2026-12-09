"""The Back office's endpoints. What I may do (AUT-009 to AUT-012): the setting, each kind of
action with its level, and the row for money that no call changes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.office import LevelChoice, May, OfferAnswer, TrustChoice
from autodo.assistant import LOCKED, NEVER, KindRow
from autodo.core.assistant.tools import Level
from autodo.instance import Instance
from autodo.scopes import ActionRefused

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]
SHOWN = {Level.OFF: "off", Level.SUGGEST: "ask"}


def _kind(row: KindRow) -> dict[str, object]:
    tool = row.tool
    return {
        "id": tool.name,
        "code": tool.name_code,
        "place": tool.place.value if tool.place else "mail",
        "level": row.level.value,
        "by_hand": row.by_hand,
        "stepped_down": row.stepped_down,
        "offered": row.offered,
        "lock": "always_ask" if tool.locked else None,
        "reason": "cannot_undo" if tool.locked else None,
        "overrides": [
            {"area": area, "level": SHOWN.get(level, "do")} for area, level in row.overrides
        ],
    }


NEVER_ROW: dict[str, object] = {
    "id": NEVER,
    "code": "pay",
    "place": "money",
    "level": "never",
    "by_hand": False,
    "stepped_down": False,
    "offered": False,
    "lock": "never",
    "reason": "no_money",
    "overrides": [],
}


@router.get("/office/may", response_model=May)
def may(_user: _deps.User, instance: Inst) -> May:
    assistant = instance.assistant
    kinds = [_kind(row) for row in assistant.kinds()]
    return May.model_validate({"trust": assistant.trust().value, "kinds": [*kinds, NEVER_ROW]})


@router.put("/office/may/trust", response_model=Done)
def trust(choice: TrustChoice, user: _deps.User, instance: Inst) -> Done:
    instance.assistant.set_trust(user, choice.trust)
    return Done()


def _refused(exc: ActionRefused) -> ApiError:
    if str(exc) == LOCKED:
        return ApiError(409, "locked")
    return ApiError(404, "not_found")


@router.put("/office/may/kinds/{kind}", response_model=Done)
def level(kind: str, choice: LevelChoice, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.assistant.set_kind(user, kind, choice.level)
    except ActionRefused as exc:
        raise _refused(exc) from None
    return Done()


@router.put("/office/may/places/{place}", response_model=Done)
def place(place: str, choice: LevelChoice, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.assistant.set_place(user, place, choice.level)
    except ActionRefused as exc:
        raise _refused(exc) from None
    return Done()


@router.post("/office/may/reset", response_model=Done)
def reset(user: _deps.User, instance: Inst) -> Done:
    instance.assistant.reset_kinds(user)
    return Done()


@router.post("/office/may/kinds/{kind}/offer", response_model=Done)
def offer(kind: str, answer: OfferAnswer, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.assistant.answer_offer(user, kind, answer.accept)
    except ActionRefused as exc:
        raise _refused(exc) from None
    return Done()
