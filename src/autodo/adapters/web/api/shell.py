"""The shell's endpoints (API-006): who is here, the areas, the area in view, an area's paper."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.shell import AreaChoice, Shell, StockChoice
from autodo.core.scopes.stocks import STOCKS
from autodo.instance import ActionRefused, Instance

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


@router.get("/shell", response_model=Shell)
def shell(user: _deps.User, instance: Inst) -> Shell:
    return Shell.model_validate(
        {
            "user": user,
            "name": instance.setting_store.get(user, "you.name"),
            "language": instance.language(),
            "theme": instance.theme(user),
            "areas": [
                {"id": a.id, "name": a.name, "stock": a.stock or STOCKS[0]}
                for a in instance.scopes.areas()
            ],
            "area": instance.chosen_area(user),
        }
    )


@router.put("/shell/area", response_model=Done)
def choose_area(choice: AreaChoice, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.choose_area(user, choice.area)
    except ActionRefused:
        raise ApiError(422, "invalid", {"area": "unknown"}) from None
    return Done()


@router.put("/shell/areas/{area}", response_model=Done)
def set_stock(area: int, choice: StockChoice, user: _deps.User, instance: Inst) -> Done:
    if area not in {a.id for a in instance.scopes.areas()}:
        raise ApiError(404, "not_found")
    instance.scopes.set_stock(user, area, choice.stock)
    return Done()


@router.post("/shell/logout", response_model=Done)
def logout(request: Request, user: _deps.User, instance: Inst) -> Response:
    """Ends the session and forgets its cookie (USR-005.b, UIX-027.b)."""
    from autodo.adapters.web.app import COOKIE

    instance.logout(request.cookies.get(COOKIE, ""), user)
    response = JSONResponse(Done().model_dump())
    response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")
    return response
