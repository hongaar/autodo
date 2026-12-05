"""Login, logout and recovery (spec USR-004, USR-005, VLT-005.a/b)."""

from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response

from autodo import running_version
from autodo.adapters.web.app import COOKIE, Viewer, Web, logged_in
from autodo.core.release import NEWER_DATABASE
from autodo.instance import ActionRefused, LoginFailed, LoginLocked
from autodo.ports.store import NewerDatabase

INVALID_LOGIN = "Invalid user name or password"
LOCKED_LOGIN = "Too many failed logins for this user name. Try again later."
INVALID_RECOVERY = "That recovery key is not right. Check your recovery sheet."
LOCKED_RECOVERY = "Too many wrong recovery keys. Try again later."
RECOVERED = "The new password is set. Log in with it."


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    @app.get("/login")
    def login_form(request: Request, done: str = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        message = RECOVERED if done == "recovered" else None
        if done == "restored":
            message = "The backup is restored. Log in with a password from the time of the backup."
        return web.render(request, "login.html", notice=message)

    @app.post("/login")
    def login(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        username: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            token = instance.login(username.strip(), password)
        except LoginLocked:
            return web.render(request, "login.html", 429, message=LOCKED_LOGIN)
        except LoginFailed:
            return web.render(request, "login.html", 401, message=INVALID_LOGIN)
        except NewerDatabase:
            message = NEWER_DATABASE.format(running=running_version())
            return web.render(request, "login.html", 409, message=message)
        return logged_in(token)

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
            return web.render(request, "recovery.html", 429, message=LOCKED_RECOVERY)
        except LoginFailed:
            return web.render(request, "recovery.html", 401, message=INVALID_RECOVERY)
        except ActionRefused as exc:
            return web.render(request, "recovery.html", 400, message=str(exc))
        return RedirectResponse("/login?done=recovered", status_code=303)
