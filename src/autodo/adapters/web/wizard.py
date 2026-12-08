"""The setup wizard: token, machine, user, recovery sheet, cloud storage, updates (CFG-001).

The machine step also offers to use existing data from cloud storage instead (SHR-001): sign in
to a driver, pick the vault folder, name the machine, unlock. The sign-in lives in memory only.

Wizard state lives in memory, keyed by a cookie that is issued once the setup token is accepted.
A post that doesn't match the current step is sent back to it and stores nothing (CFG-001.c).
Nothing is written to ``/state`` until the recovery sheet is confirmed (CFG-001.b). The fifth
step, cloud storage, runs logged in at ``/welcome/cloud`` (cloud_pages), since connecting needs
the vault; the updates step follows at ``/welcome/updates`` (update_pages, REL-017).
"""

import contextlib
import secrets
import threading
from dataclasses import dataclass
from datetime import date, datetime
from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo import setup
from autodo.adapters.setup_token import SetupToken, Verdict
from autodo.adapters.web import i18n
from autodo.adapters.web.app import LANGUAGE_COOKIE, Web, logged_in, sentence
from autodo.cloud import CloudRefused
from autodo.core import auth, vault
from autodo.core.vault import NewVault
from autodo.ports.cloud import SignedIn, SignIn, SignInFailed
from autodo.restore import RestoreFailed, Source

WIZARD_COOKIE = "__Host-autodo_setup"
SETUP_INVALID = i18n.text("setup_token.invalid")
SETUP_LOCKED = i18n.text("setup_token.locked")
WRONG_GROUP = i18n.text("sheet.wrong_group")
"""The refusals in English, as imported; the pages look them up per request."""
STEPS = ("machine", "user", "sheet")


@dataclass
class Wizard:
    step: str = "machine"
    name: str = ""
    storage: str = ""
    user: str = ""
    language: str = ""
    """The language chosen on the first step; empty until then (CFG-001.d)."""
    new: NewVault | None = None
    created: datetime | None = None
    existing: bool = False
    """Using existing data from cloud storage (SHR-001) instead of starting fresh."""
    driver: str = ""
    sign_in: SignIn | None = None
    signed: SignedIn | None = None
    vault_id: str = ""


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
        values: dict[str, object] = {
            "wizard": wizard,
            "message": message,
            "language": wizard.language or web.language(request),
        }
        if wizard.step == "sheet" and wizard.new is not None:
            values["sheet"] = sheet(wizard.new, wizard.name, wizard.created)
        if wizard.step == "cloud":
            values["choices"] = instance.cloud.choices()
            if wizard.sign_in is not None:
                values["pending"] = wizard.sign_in.prompt
                values["pending_label"] = instance.cloud.drivers[wizard.driver].label
        if wizard.step == "folder" and wizard.signed is not None:
            try:
                values["vaults"] = source(wizard).vaults()
            except RestoreFailed as exc:
                values["vaults"] = []
                values["message"] = sentence(str(exc))
                code = 400
        return web.render(request, f"setup_{wizard.step}.html", code, **values)

    def source(wizard: Wizard) -> Source:
        assert wizard.signed is not None  # noqa: S101 - only after the sign-in
        driver = instance.cloud.drivers[wizard.driver]
        return Source(instance, driver, wizard.signed.credentials, wizard.signed.account)

    def poll(wizard: Wizard) -> str | None:
        """Ask the driver whether the user signed in; an error message when it failed."""
        if wizard.sign_in is None:
            return None
        try:
            signed = wizard.sign_in.poll()
        except SignInFailed as exc:
            wizard.sign_in = None
            return sentence(str(exc))
        if signed is not None:
            wizard.signed, wizard.sign_in = signed, None
            wizard.step = "folder"
        return None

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
        wizard = found[1]
        if wizard.step == "cloud":
            failed = poll(wizard)
            if failed is not None:
                return page(request, wizard, 400, failed)
        return page(request, wizard)

    @app.post("/setup")
    def setup_token(
        request: Request, token_text: Annotated[str, Form(alias="token")] = ""
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        verdict = token.verify(token_text)
        if verdict is Verdict.LOCKED:
            return web.render(
                request, "setup_token.html", 429, message=i18n.text("setup_token.locked")
            )
        if verdict is not Verdict.ACCEPTED:
            return web.render(
                request, "setup_token.html", 401, message=i18n.text("setup_token.invalid")
            )
        key = secrets.token_urlsafe(32)
        with lock:
            wizards.clear()  # one wizard at a time
            wizards[key] = Wizard()
        response = RedirectResponse("/setup", status_code=303)
        response.set_cookie(
            WIZARD_COOKIE, key, path="/", secure=True, httponly=True, samesite="strict"
        )
        return response

    @app.post("/setup/back")
    def back(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        found = current(request)
        if found is not None:
            wizard = found[1]
            previous = {
                "user": "machine",
                "sheet": "user",
                "cloud": "machine",
                "folder": "cloud",
                "unlock": "machine",
            }
            if wizard.existing and wizard.step == "machine":
                previous["machine"] = "folder"
            wizard.step = previous.get(wizard.step, "machine")
            if wizard.step in ("cloud", "machine") and wizard.sign_in is not None:
                wizard.sign_in.cancel()
                wizard.sign_in = None
            if wizard.step == "cloud":
                wizard.signed = None
            if wizard.step == "machine" and not wizard.vault_id:
                wizard.existing = False
            wizard.new = None  # passwords and keys are never kept when going back
        return back_to_start()

    @app.post("/setup/existing")
    def existing(request: Request, choice: Annotated[str, Form()] = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        """Choose between starting fresh and using existing data (CFG-001, SHR-001)."""
        gone()
        found = step_of(request, "machine") or step_of(request, "folder")
        if found is None:
            return back_to_start()
        wizard = found[1]
        wizard.existing = choice != "fresh"
        if wizard.existing:
            wizard.step = "folder" if wizard.signed is not None else "cloud"
        else:
            wizard.step = "machine"  # a sign-in made to look is kept (SHR-001.e)
            wizard.vault_id = ""
        return back_to_start()

    @app.post("/setup/cloud")
    def cloud_sign_in(request: Request, driver: Annotated[str, Form()] = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        found = step_of(request, "cloud")
        if found is None:
            return back_to_start()
        wizard = found[1]
        chosen = instance.cloud.drivers.get(driver)
        if chosen is None:
            return page(request, wizard, 400, i18n.text("existing.choose_driver"))
        try:
            wizard.sign_in = chosen.start_sign_in()
        except SignInFailed as exc:
            return page(request, wizard, 400, sentence(str(exc)))
        wizard.driver = driver
        return back_to_start()

    @app.post("/setup/folder")
    def folder(request: Request, vault_id: Annotated[str, Form(alias="vault")] = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        gone()
        found = step_of(request, "folder")
        if found is None or found[1].signed is None:
            return back_to_start()
        wizard = found[1]
        try:
            vaults = source(wizard).vaults()
        except RestoreFailed as exc:
            return page(request, wizard, 400, sentence(str(exc)))
        if vault_id not in vaults:
            return page(request, wizard, 400, i18n.text("existing.pick_data"))
        wizard.vault_id = vault_id
        wizard.step = "machine"
        return back_to_start()

    @app.post("/setup/unlock")
    def unlock(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        username: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        recovery_key: Annotated[str, Form()] = "",
        new_password: Annotated[str, Form()] = "",
        new_password2: Annotated[str, Form()] = "",
        takeover: Annotated[str, Form()] = "",
    ) -> Response:
        """Unlock, download, verify and keep the existing data (SHR-001)."""
        gone()
        found = step_of(request, "unlock")
        if found is None or found[1].signed is None:
            return back_to_start()
        key, wizard = found
        wizard.user = username.strip()
        found_source = source(wizard)
        try:
            unlocked = found_source.unlock(
                wizard.vault_id,
                wizard.user,
                password=password,
                recovery_key=recovery_key,
                new_password=new_password,
                new_password2=new_password2,
            )
            if unlocked.recovery and unlocked.holder is not None and takeover != "on":
                raise RestoreFailed(
                    i18n.text("existing.take_over_box", machine=unlocked.holder.machine)
                )
            staging = found_source.stage(unlocked, new_password)
            found_source.commit_fresh(unlocked, staging, wizard.name, wizard.language or "en")
        except RestoreFailed as exc:
            return page(request, wizard, 400, sentence(str(exc)))
        except CloudRefused as exc:  # pragma: no cover - the driver refused a later call
            return page(request, wizard, 400, sentence(str(exc)))
        with lock:
            wizards.pop(key, None)
        token.clear()
        session = instance.sessions.start(wizard.user)
        response = logged_in(session, "/")
        response.delete_cookie(
            WIZARD_COOKIE, path="/", secure=True, httponly=True, samesite="strict"
        )
        return response

    @app.post("/setup/machine")
    def machine(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        name: Annotated[str, Form()] = "",
        storage: Annotated[str, Form()] = "",
        language: Annotated[str, Form()] = "",
    ) -> Response:
        gone()
        found = step_of(request, "machine")
        if found is None:
            return back_to_start()
        wizard = found[1]
        wizard.name, wizard.storage = name, storage
        wizard.language = language if language in i18n.LANGUAGES else web.language(request)
        try:
            wizard.name = auth.check_instance_name(name)
            setup.storage_folder(instance, storage)
        except (auth.Rejected, setup.SetupRejected) as exc:
            return page(request, wizard, 400, str(exc))
        wizard.step = "unlock" if wizard.existing and wizard.vault_id else "user"
        response = back_to_start()
        response.set_cookie(
            LANGUAGE_COOKIE,
            wizard.language,
            path="/",
            secure=True,
            httponly=True,
            samesite="strict",
        )
        return response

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
            return page(request, wizard, 400, i18n.text("sheet.wrong_group"))
        try:
            folder = setup.storage_folder(instance, wizard.storage)
            setup.commit(instance, new, wizard.name, wizard.user, folder, wizard.language or "en")
        except setup.SetupRejected as exc:
            wizard.step = "machine"
            wizard.new = None
            return page(request, wizard, 400, str(exc))
        if wizard.signed is not None:
            # signed in to look for existing data, and found none: keep it (SHR-001.e)
            with contextlib.suppress(CloudRefused):
                instance.cloud.connect_signed(wizard.driver, wizard.signed, wizard.user)
        with lock:
            wizards.pop(key, None)
        token.clear()
        session = instance.sessions.start(wizard.user)
        response = logged_in(session, "/welcome/cloud")
        for cookie in (WIZARD_COOKIE, LANGUAGE_COOKIE):
            response.delete_cookie(cookie, path="/", secure=True, httponly=True, samesite="strict")
        return response


@dataclass(frozen=True)
class Sheet:
    """What the recovery sheet shows (VLT-006.a). Rendered, never stored."""

    groups: tuple[str, ...]
    instance_name: str
    vault_id: str
    created: date


def sheet(new: NewVault, name: str, created: datetime | None) -> Sheet:
    return Sheet(
        tuple(new.recovery_key.split("-")),
        name,
        new.header.vault_id,
        (created or datetime.now()).date(),
    )


def sheet_for(recovery_key: str, name: str, vault_id: str, created: datetime) -> Sheet:
    return Sheet(tuple(recovery_key.split("-")), name, vault_id, created.date())
