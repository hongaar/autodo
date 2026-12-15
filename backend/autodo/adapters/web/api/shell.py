"""The shell's endpoints (API-006): who is here, the areas and the area in view."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.shell import AreaChoice, Shell
from autodo.core.scopes.stocks import STOCKS
from autodo.instance import ActionRefused, Instance
from autodo.settings.region import TIME_FORMAT_SETTING

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


@router.get("/shell", response_model=Shell)
def shell(user: _deps.User, instance: Inst) -> Shell:
    return Shell.model_validate(
        {
            "user": user,
            "name": instance.setting_store.get(user, "you.name"),
            "picture": instance.profile.has_picture(user),
            "language": instance.language(),
            "time_format": instance.setting_store.get(user, TIME_FORMAT_SETTING),
            "theme": instance.theme(user),
            "text_size": instance.setting_store.get(user, "look.text_size"),
            "motion": instance.setting_store.get(user, "look.motion"),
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


@router.post("/shell/logout", response_model=Done)
def logout(request: Request, user: _deps.User, instance: Inst) -> Response:
    """Ends the session and forgets its cookie (USR-005.b, UIX-027.b)."""
    from autodo.adapters.web.app import COOKIE

    instance.logout(request.cookies.get(COOKIE, ""), user)
    response = JSONResponse(Done().model_dump())
    response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")
    return response


@router.get("/shell/events")
async def events(request: Request, user: _deps.User, tab: str = "") -> StreamingResponse:
    """Server-sent events ``stale`` naming the topics to fetch again, a keep-alive while nothing
    happens; it ends when the session ends (API-008)."""
    from autodo.adapters.web.app import COOKIE

    web = _deps.web(request)
    notices = web.instance.notices
    session = request.cookies.get(COOKIE, "")
    wait_s = web.context.keep_alive_s

    async def stream() -> AsyncIterator[str]:
        listener = notices.listen(tab, session)
        try:
            yield ": open\n\n"
            while True:
                topics = await listener.next(wait_s)
                if topics is not None:
                    yield f"event: stale\ndata: {json.dumps({'topics': topics})}\n\n"
                if listener.ended or web.user(request) != user:
                    return
                if topics is None:
                    yield ": keep-alive\n\n"
        finally:
            notices.leave(listener)

    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)
