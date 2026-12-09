"""What every endpoint needs: the instance, the user of the session, and the area of a list."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, Query, Request

from autodo.adapters.web.api._errors import ApiError
from autodo.core.scopes import tree

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web
    from autodo.instance import Instance


def web(request: Request) -> Web:
    return request.app.state.web


def instance(request: Request) -> Instance:
    return web(request).instance


def user(request: Request) -> str:
    """The name of the session's user; ``401 login_required`` without one (API-002.a)."""
    from autodo.adapters.web.app import COOKIE

    token = request.cookies.get(COOKIE)
    found = instance(request)
    session = found.sessions.get(token) if token and found.unlocked else None
    if session is None:
        raise ApiError(401, "login_required")
    return session.user


@dataclass(frozen=True)
class Areas:
    """The areas and, for any scope, the area it belongs to (API-005)."""

    top: dict[int, int]
    """Every scope id mapped to the id of the top-level scope above it (or itself)."""
    chosen: int | None
    """The area of the request's ``area`` parameter, ``None`` for All areas."""

    def area_of(self, scope_id: int | None) -> int | None:
        return None if scope_id is None else self.top.get(scope_id)

    def keeps(self, scope_id: int | None) -> bool:
        """Whether an item of ``scope_id`` is in the list for the chosen area."""
        return self.chosen is None or self.area_of(scope_id) == self.chosen


def areas(request: Request, area: Annotated[int | None, Query()] = None) -> Areas:
    """The ``area`` parameter of a list, checked to be a top-level scope (API-005.b)."""
    found = instance(request).scopes.scopes()
    parents = tree.parents(found)
    top = {s.id: tree.path(s.id, parents)[0] for s in found}
    if area is not None and parents.get(area, -1) is not None:
        raise ApiError(422, "invalid", {"area": "unknown"})
    return Areas(top, area)


User = Annotated[str, Depends(user)]
AreaFilter = Annotated[Areas, Depends(areas)]
