"""Login, logout and recovery (spec USR-004, USR-005, VLT-005.a/b)."""

from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response

from autodo import running_version
from autodo.adapters.web.app import COOKIE, Viewer, Web, logged_in
from autodo.adapters.web.i18n import text
from autodo.adapters.web.next_app import safe_next
from autodo.core.release import NEWER_DATABASE
from autodo.instance import ActionRefused, LoginFailed, LoginLocked
from autodo.ports.store import NewerDatabase

INVALID_LOGIN = text("login.invalid")
LOCKED_LOGIN = text("login.locked")
INVALID_RECOVERY = text("recovery.invalid")
LOCKED_RECOVERY = text("recovery.locked")
"""The refusals in English, as imported; the pages look them up per request."""


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    @app.get("/login")
    def login_form(request: Request, done: str = "", next: str = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        message = text("login.recovered") if done == "recovered" else None
        return web.render(request, "login.html", notice=message, next=safe_next(next))

    @app.post("/login")
    def login(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        username: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        next: Annotated[str, Form()] = "",
    ) -> Response:
        back = safe_next(next)
        try:
            token = instance.login(username.strip(), password)
        except LoginLocked:
            return web.render(request, "login.html", 429, message=text("login.locked"), next=back)
        except LoginFailed:
            return web.render(request, "login.html", 401, message=text("login.invalid"), next=back)
        except NewerDatabase:
            message = NEWER_DATABASE.format(running=running_version())
            return web.render(request, "login.html", 409, message=message, next=back)
        return logged_in(token, back or "/")

    @app.post("/logout")
    def logout(who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        instance.logout(who.token, who.user_name)
        response = RedirectResponse("/login", status_code=303)
        response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")
        return response

    @app.get("/recovery")
    def recovery_form(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
        return web.render(request, "recovery.html")

    @app.post("/recovery")
    def recovery(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        recovery_key: Annotated[str, Form()] = "",
        username: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        password2: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.recover(recovery_key, username.strip(), password, password2)
        except LoginLocked:
            return web.render(request, "recovery.html", 429, message=text("recovery.locked"))
        except LoginFailed:
            return web.render(request, "recovery.html", 401, message=text("recovery.invalid"))
        except ActionRefused as exc:
            return web.render(request, "recovery.html", 400, message=str(exc))
        return RedirectResponse("/login?done=recovered", status_code=303)
