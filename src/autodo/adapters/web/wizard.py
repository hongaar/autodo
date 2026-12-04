"""The setup wizard: token, choice, machine, first user, recovery sheet, or restore (design D7).

Wizard state lives in memory, keyed by a cookie that is issued once the setup token is accepted.
A post that doesn't match the current step is sent back to it and stores nothing (CFG-001.c).
Nothing is written to ``/state`` until the recovery sheet is confirmed (CFG-001.b).
"""

import secrets
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo import backups, setup
from autodo.adapters.setup_token import SetupToken, Verdict
from autodo.adapters.web.app import Web, logged_in
from autodo.core import auth, vault
from autodo.core.vault import NewVault
from autodo.instance import LoginFailed, LoginLocked

WIZARD_COOKIE = "__Host-autodo_setup"
SETUP_INVALID = "That setup token is not valid. Use the latest one in the container log."
SETUP_LOCKED = "Too many wrong setup tokens. Try again later."
WRONG_GROUP = "That is not the last group of the recovery key. Check the sheet and try again."
STEPS = ("choose", "machine", "user", "sheet", "restore")


@dataclass
class Wizard:
    step: str = "choose"
    name: str = ""
    storage: str = ""
    user: str = ""
    new: NewVault | None = None
    created: datetime | None = None


def routes(app: FastAPI, web: Web, token: SetupToken) -> None:
    instance = web.instance
    lock = threading.Lock()
    wizards: dict[str, Wizard] = {}

    def gone() -> None:
        if instance.claimed():
            raise StarletteHTTPException(404)

    def current(request: Request) -> tuple[str, Wizard] | None:
        key = request.cookies.get(WIZARD_COOKIE)
        if key is None:
            return None
        found = wizards.get(key)
        return None if found is None else (key, found)

    def back_to_start() -> Response:
        return RedirectResponse("/setup", status_code=303)

    def page(
        request: Request, wizard: Wizard, code: int = 200, message: str | None = None
    ) -> Response:
        values: dict[str, object] = {"wizard": wizard, "message": message}
        if wizard.step == "machine":
            values["default_storage"] = instance.paths.default_storage
        if wizard.step == "restore":
            values["suggested"] = instance.options.backup_mount
        if wizard.step == "sheet" and wizard.new is not None:
            values["sheet"] = sheet(wizard.new, wizard.name, wizard.created)
        return web.render(request, f"setup_{wizard.step}.html", code, **values)

    def step_of(request: Request, expected: str) -> tuple[str, Wizard] | None:
        found = current(request)
        if found is None or found[1].step != expected:
            return None
        return found

    @app.get("/setup")
    def setup_page(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        found = current(request)
        if found is None:
            return web.render(request, "setup_token.html")
        return page(request, found[1])

    @app.post("/setup")
    def setup_token(
        request: Request, token_text: Annotated[str, Form(alias="token")] = ""
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        verdict = token.verify(token_text)
        if verdict is Verdict.LOCKED:
            return web.render(request, "setup_token.html", 429, message=SETUP_LOCKED)
        if verdict is not Verdict.ACCEPTED:
            return web.render(request, "setup_token.html", 401, message=SETUP_INVALID)
        key = secrets.token_urlsafe(32)
        with lock:
            wizards.clear()  # one wizard at a time
            wizards[key] = Wizard()
        response = RedirectResponse("/setup", status_code=303)
        response.set_cookie(
            WIZARD_COOKIE, key, path="/", secure=True, httponly=True, samesite="strict"
        )
        return response

    @app.post("/setup/choose")
    def choose(request: Request, mode: Annotated[str, Form()] = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        found = step_of(request, "choose")
        if found is None or mode not in ("new", "restore"):
            return back_to_start()
        found[1].step = "machine" if mode == "new" else "restore"
        return back_to_start()

    @app.post("/setup/back")
    def back(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        found = current(request)
        if found is not None:
            wizard = found[1]
            previous = {
                "machine": "choose",
                "restore": "choose",
                "user": "machine",
                "sheet": "user",
            }
            wizard.step = previous.get(wizard.step, "choose")
            wizard.new = None  # passwords and keys are never kept when going back
        return back_to_start()

    @app.post("/setup/machine")
    def machine(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        name: Annotated[str, Form()] = "",
        storage: Annotated[str, Form()] = "",
    ) -> Response:
        gone()
        found = step_of(request, "machine")
        if found is None:
            return back_to_start()
        wizard = found[1]
        wizard.name, wizard.storage = name, storage
        try:
            wizard.name = auth.check_instance_name(name)
            setup.storage_folder(instance, storage)
        except (auth.Rejected, setup.SetupRejected) as exc:
            return page(request, wizard, 400, str(exc))
        wizard.step = "user"
        return back_to_start()

    @app.post("/setup/user")
    def user(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        username: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        password2: Annotated[str, Form()] = "",
    ) -> Response:
        gone()
        found = step_of(request, "user")
        if found is None:
            return back_to_start()
        wizard = found[1]
        wizard.user = username.strip()
        try:
            auth.check_user_name(wizard.user)
            auth.check_new_password(password, password2)
        except auth.Rejected as exc:
            return page(request, wizard, 400, str(exc))
        wizard.new = vault.build(wizard.user, password, instance.options.kdf)
        wizard.created = instance.clock()
        wizard.step = "sheet"
        return back_to_start()

    @app.post("/setup/confirm")
    def confirm(request: Request, last_group: Annotated[str, Form()] = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        found = step_of(request, "sheet")
        if found is None or found[1].new is None:
            return back_to_start()
        key, wizard = found
        new = wizard.new
        assert new is not None  # noqa: S101 - checked above
        if not vault.group_matches(new.recovery_key, last_group):
            return page(request, wizard, 400, WRONG_GROUP)
        try:
            folder = setup.storage_folder(instance, wizard.storage)
            setup.commit(instance, new, wizard.name, wizard.user, folder)
        except setup.SetupRejected as exc:
            wizard.step = "machine"
            wizard.new = None
            return page(request, wizard, 400, str(exc))
        with lock:
            wizards.pop(key, None)
        token.clear()
        session = instance.sessions.start(wizard.user)
        response = logged_in(session)
        response.delete_cookie(
            WIZARD_COOKIE, path="/", secure=True, httponly=True, samesite="strict"
        )
        return response

    @app.post("/setup/restore")
    def restore(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        folder: Annotated[str, Form()] = "",
        recovery_key: Annotated[str, Form()] = "",
    ) -> Response:
        gone()
        found = step_of(request, "restore")
        if found is None:
            return back_to_start()
        key, wizard = found
        try:
            backups.restore(instance, folder, recovery_key)
        except LoginLocked:
            return page(request, wizard, 429, "Too many wrong recovery keys. Try again later.")
        except LoginFailed:
            return page(request, wizard, 401, "That recovery key does not open this backup.")
        except backups.RestoreFailed as exc:
            return page(request, wizard, 400, str(exc))
        with lock:
            wizards.pop(key, None)
        token.clear()
        response = RedirectResponse("/login?done=restored", status_code=303)
        response.delete_cookie(
            WIZARD_COOKIE, path="/", secure=True, httponly=True, samesite="strict"
        )
        return response


@dataclass(frozen=True)
class Sheet:
    """What the recovery sheet shows (VLT-006.a). Rendered, never stored."""

    groups: tuple[str, ...]
    instance_name: str
    vault_id: str
    created: str


def sheet(new: NewVault, name: str, created: datetime | None) -> Sheet:
    return Sheet(
        tuple(new.recovery_key.split("-")),
        name,
        new.header.vault_id,
        (created or datetime.now()).strftime("%Y-%m-%d"),
    )


def sheet_for(recovery_key: str, name: str, vault_id: str, created: datetime) -> Sheet:
    return Sheet(tuple(recovery_key.split("-")), name, vault_id, created.strftime("%Y-%m-%d"))
