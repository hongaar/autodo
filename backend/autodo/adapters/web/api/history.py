"""What happened to an item (ACT-015 to ACT-017): its steps, Put it back and its undo."""

from __future__ import annotations

import dataclasses
from typing import Annotated

from fastapi import APIRouter, Depends

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.history import History
from autodo.history import History as Steps
from autodo.instance import Instance
from autodo.scopes import ActionRefused

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


@router.get("/items/{item}/history", response_model=History)
def history(item: int, _user: _deps.User, instance: Inst) -> History:
    try:
        steps = Steps(instance).steps(item)
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    return History.model_validate({"steps": [dataclasses.asdict(s) for s in steps]})


@router.post("/items/{item}/history/{action}/put-back", response_model=Done)
def put_back(item: int, action: int, user: _deps.User, instance: Inst) -> Done:
    try:
        Steps(instance).put_back(user, item, action)
    except ActionRefused:
        raise ApiError(409, "put_back_failed") from None
    return Done()


@router.post("/items/{item}/history/{action}/undo", response_model=Done)
def undo(item: int, action: int, user: _deps.User, instance: Inst) -> Done:
    try:
        Steps(instance).undo(user, item, action)
    except ActionRefused:
        raise ApiError(409, "gone") from None
    return Done()
