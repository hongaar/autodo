"""The app's cookies, named after the port the browser used (USR-013.a).

A browser keeps one set of cookies per host name and ignores the port, so two instances on
``localhost`` would overwrite each other's session. The port in the name keeps them apart. It does
not hide one from the other: the browser still sends both to both.
"""

from __future__ import annotations

from starlette.requests import Request
from starlette.responses import Response

SESSION = "__Host-autodo_session"
SETUP = "__Host-autodo_setup"
HTTPS_PORT = "443"
"""What a browser leaves out of the address."""


def name(request: Request, cookie: str) -> str:
    port = request.headers.get("host", "").rpartition(":")[2]
    known = port.isascii() and port.isdigit()
    return f"{cookie}_{port if known else HTTPS_PORT}"


def read(request: Request, cookie: str) -> str | None:
    return request.cookies.get(name(request, cookie))


def put(request: Request, response: Response, cookie: str, value: str) -> None:
    response.set_cookie(
        name(request, cookie), value, path="/", secure=True, httponly=True, samesite="strict"
    )


def forget(request: Request, response: Response, cookie: str) -> None:
    response.delete_cookie(
        name(request, cookie), path="/", secure=True, httponly=True, samesite="strict"
    )
