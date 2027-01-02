"""The receipt's endpoints (ACT-009 to ACT-012): the lines by day, a line's members, Put it back
and its undo."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.receipt import Members, Receipt
from autodo.instance import Instance
from autodo.receipt import DONE, ReceiptLine
from autodo.receipt import Receipt as Lines
from autodo.scopes import ActionRefused

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]
STAMPS = {"file_paper": "filed", "file_inbox": "filed", "match_payment": "done"}


def _line(found: ReceiptLine, areas: _deps.Areas) -> dict[str, object]:
    return {
        "id": found.id,
        "area": areas.area_of(found.scope_id),
        "place": found.place,
        "at": found.at,
        "how": found.how,
        "code": found.code,
        "titles": list(found.titles),
        "count": found.count,
        "payments": found.payments,
        "reason": found.reason,
        "stamp": "put_back" if found.undo == DONE else STAMPS.get(found.code, "put_away"),
        "undo": found.undo,
        "error": found.error,
    }


@router.get("/receipt", response_model=Receipt)
def receipt(
    _user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    place: Annotated[Literal["mail", "papers", "money"] | None, Query()] = None,
    how: Annotated[Literal["own", "asked"] | None, Query()] = None,
) -> Receipt:
    counts, recent, days = Lines(instance).view(areas.keeps, place, how)
    return Receipt.model_validate(
        {
            "counts": {"all": sum(counts.values()), **counts},
            "since_yesterday": {"all": sum(recent.values()), **recent},
            "days": [
                {"day": day, "lines": [_line(line, areas) for line in lines]} for day, lines in days
            ],
        }
    )


def _found(instance: Instance, line: str) -> ReceiptLine:
    try:
        return Lines(instance).line(line)
    except ActionRefused:
        raise ApiError(404, "not_found") from None


@router.get("/receipt/lines/{line}/members", response_model=Members)
def members(line: str, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Members:
    found = _found(instance, line)
    lines = [
        {
            **_line(found, areas),
            "id": f"{found.id}-{m.action.id}",
            "titles": [m.title] if m.title else [],
            "count": 1,
            "payments": None,
        }
        for m in found.members
    ]
    return Members.model_validate({"lines": lines})


@router.post("/receipt/lines/{line}/put-back", response_model=Done)
def put_back(line: str, user: _deps.User, instance: Inst) -> Done:
    _found(instance, line)
    try:
        Lines(instance).put_back(user, line)
    except ActionRefused:
        raise ApiError(409, "put_back_failed") from None
    return Done()


@router.post("/receipt/lines/{line}/undo", response_model=Done)
def undo(line: str, user: _deps.User, instance: Inst) -> Done:
    _found(instance, line)
    try:
        Lines(instance).undo(user, line)
    except ActionRefused:
        raise ApiError(409, "gone") from None
    return Done()
