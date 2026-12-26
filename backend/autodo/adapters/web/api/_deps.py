"""What every endpoint needs: the instance, the user of the session, and the area of a list."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, Query, Request

from autodo.adapters.web import cookies
from autodo.adapters.web.api._errors import ApiError

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web
    from autodo.instance import Instance


def web(request: Request) -> Web:
    return request.app.state.web


def instance(request: Request) -> Instance:
    return web(request).instance


def page(request: Request) -> tuple[str, str]:
    """The host name a page was opened at, without the port, and its origin (WebAuthn)."""
    found = request.headers.get("host", "")
    host = found[: found.find("]") + 1] if found.startswith("[") else found.split(":", 1)[0]
    return host, f"https://{found}"


def visitor(request: Request) -> str | None:
    """The name of the session's user, or ``None`` without a session."""
    token = cookies.read(request, cookies.SESSION)
    found = instance(request)
    session = found.sessions.get(token) if token and found.unlocked else None
    return None if session is None else session.user


def user(request: Request) -> str:
    """The name of the session's user; ``401 login_required`` without one (API-002.a)."""
    found = visitor(request)
    if found is None:
        raise ApiError(401, "login_required")
    return found


@dataclass(frozen=True)
class Areas:
    """The areas and, for any scope, the area it belongs to (API-005)."""

    ids: frozenset[int]
    """Every area's id."""
    chosen: int | None
    """The area of the request's ``area`` parameter, ``None`` for All areas."""

    def area_of(self, scope_id: int | None) -> int | None:
        return scope_id if scope_id in self.ids else None

    def keeps(self, scope_id: int | None) -> bool:
        """Whether an item of ``scope_id`` is in the list for the chosen area."""
        return self.chosen is None or self.area_of(scope_id) == self.chosen


def areas(request: Request, area: Annotated[int | None, Query()] = None) -> Areas:
    """The ``area`` parameter of a list, checked to be one of the areas (API-005.b)."""
    ids = frozenset(s.id for s in instance(request).scopes.scopes())
    if area is not None and area not in ids:
        raise ApiError(422, "invalid", {"area": "unknown"})
    return Areas(ids, area)


User = Annotated[str, Depends(user)]
Visitor = Annotated[str | None, Depends(visitor)]
"""For an address another site sends the browser back to, which answers without a session too."""
AreaFilter = Annotated[Areas, Depends(areas)]
