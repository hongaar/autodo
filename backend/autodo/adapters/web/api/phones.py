"""A phone's question for news (USR-014): its own key instead of a session."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, Depends, Header

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts.phones import News
from autodo.instance import Locked
from autodo.phones import UnknownPhone

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web

router = APIRouter()
WebApp = Annotated["Web", Depends(_deps.web)]
LOCKED = News(locked=True, waiting=0, marks=[])


@router.get("/phones/news", response_model=News)
def news(web: WebApp, authorization: Annotated[str, Header()] = "") -> News:
    """While autodo is locked no key can be checked, so everyone hears only that (USR-014.e)."""
    if not web.instance.unlocked:
        return LOCKED
    scheme, _, key = authorization.partition(" ")
    if scheme.lower() != "bearer" or not key:
        raise ApiError(401, "unknown_phone")
    try:
        marks = web.instance.phones.news(key, web.health_report)
    except Locked:
        return LOCKED
    except UnknownPhone:
        raise ApiError(401, "unknown_phone") from None
    return News(locked=False, waiting=len(marks), marks=marks)
