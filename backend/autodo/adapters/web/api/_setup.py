"""Setting up this computer (CFG-020), before anyone can log in.

The steps and rules are CFG-020's and CTR-008's: the setup token first, then start fresh (name of
this computer and language, the first user, the recovery sheet) or use existing data from cloud
storage (sign in, pick the data, name this computer, unlock). Progress lives in memory, keyed by a
cookie issued once the token is accepted; nothing is written to ``/state`` before the recovery
sheet is confirmed. These are the only endpoints that answer without a session, and they answer
``404`` once the instance is claimed.
"""

from __future__ import annotations

import contextlib
import logging
import secrets
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response

from autodo import setup
from autodo.adapters.setup_token import SetupToken, Verdict
from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.firstrun import (
    DriverChoice,
    LastGroup,
    Machine,
    NewUser,
    Setup,
    Start,
    Token,
    Unlock,
    VaultChoice,
    VaultFolder,
    Where,
)
from autodo.cloud import CloudRefused
from autodo.core import auth, vault
from autodo.core.vault import NewVault
from autodo.firstrun import FirstRun
from autodo.instance import Instance
from autodo.ports.cloud import SignedIn, SignIn, SignInFailed, finds_by_path
from autodo.restore import RestoreFailed, Source

log = logging.getLogger(__name__)
router = APIRouter()
COOKIE = "__Host-autodo_next_setup"
FIRST_RUN = "/firstrun"
TODAY = "/"
BACK = {
    "machine": "start",
    "user": "machine",
    "sheet": "user",
    "cloud": "start",
    "folder": "cloud",
    "unlock": "machine",
}


@dataclass
class Progress:
    step: str = "start"
    existing: bool = False
    computer: str = ""
    language: str = "en"
    user: str = ""
    new: NewVault | None = None
    created: datetime | None = None
    driver: str = ""
    sign_in: SignIn | None = None
    signed: SignedIn | None = None
    vault_id: str = ""
    paths: dict[str, str] = field(default_factory=dict[str, str])
    """Vault folders found by a typed path, by vault id (STO-024)."""


_lock = threading.Lock()
_open: dict[str, Progress] = {}


def _token(request: Request) -> SetupToken:
    runtime = _deps.web(request).context.runtime
    if runtime is None:
        raise ApiError(404, "not_found")
    return runtime.setup


def unclaimed(request: Request) -> Instance:
    instance = _deps.instance(request)
    if instance.claimed():
        raise ApiError(404, "not_found")
    return instance


Inst = Annotated[Instance, Depends(unclaimed)]


def _current(request: Request) -> tuple[str, Progress] | None:
    key = request.cookies.get(COOKIE)
    found = _open.get(key) if key else None
    return None if key is None or found is None else (key, found)


def _at(request: Request, *steps: str) -> tuple[str, Progress]:
    found = _current(request)
    if found is None:
        raise ApiError(409, "start_again")
    if steps and found[1].step not in steps:
        raise ApiError(409, "wrong_step")
    return found


def _source(instance: Instance, progress: Progress) -> Source:
    assert progress.signed is not None  # noqa: S101 - only after the sign-in
    driver = instance.cloud.drivers[progress.driver]
    found = Source(instance, driver, progress.signed.credentials, progress.signed.account)
    found.paths.update(progress.paths)
    return found


def _poll(progress: Progress) -> None:
    if progress.sign_in is None:
        return
    try:
        signed = progress.sign_in.poll()
    except SignInFailed:
        progress.sign_in = None
        raise ApiError(422, "invalid", {"driver": "sign_in_failed"}) from None
    if signed is not None:
        progress.signed, progress.sign_in = signed, None
        progress.step = "folder"


def _logged_in(instance: Instance, key: str, user: str, to: str, token: SetupToken) -> Response:
    from autodo.adapters.web.app import COOKIE as SESSION

    with _lock:
        _open.pop(key, None)
    token.clear()
    session = instance.sessions.start(user)
    response = JSONResponse(Where(to=to).model_dump())
    response.set_cookie(SESSION, session, path="/", secure=True, httponly=True, samesite="strict")
    response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")
    return response


@router.get("/firstrun/setup", response_model=Setup)
def get(request: Request, instance: Inst) -> Setup:
    found = _current(request)
    from autodo.adapters.web.app_routes import browser_language

    language = browser_language(request.headers.get("accept-language"))
    progress = found[1] if found else Progress(step="token", language=language)
    if progress.step == "cloud":
        _poll(progress)
    vaults: list[str] = []
    if progress.step == "folder" and progress.signed is not None:
        try:
            vaults = _source(instance, progress).vaults()
        except RestoreFailed:
            vaults = []
    sheet = None
    if progress.step == "sheet" and progress.new is not None:
        sheet = {
            "groups": progress.new.recovery_key.split("-"),
            "computer": progress.computer,
            "vault_id": progress.new.header.vault_id,
            "created": (progress.created or instance.clock()).date().isoformat(),
        }
    pending = progress.sign_in.prompt if progress.sign_in is not None else None
    return Setup.model_validate(
        {
            "step": progress.step,
            "existing": progress.existing,
            "computer": progress.computer,
            "language": progress.language,
            "user": progress.user,
            "drivers": [{"id": k, "label": v} for k, v in instance.cloud.choices()],
            "pending": None if pending is None else {"url": pending.url, "code": pending.code},
            "pending_driver": progress.driver or None,
            "vaults": vaults,
            "by_path": bool(progress.driver)
            and progress.driver in instance.cloud.drivers
            and finds_by_path(instance.cloud.drivers[progress.driver]),
            "sheet": sheet,
        }
    )


@router.post("/firstrun/setup/token", response_model=Done)
def token(body: Token, request: Request, _instance: Inst) -> Response:
    verdict = _token(request).verify(body.token)
    if verdict is Verdict.LOCKED:
        raise ApiError(429, "locked")
    if verdict is not Verdict.ACCEPTED:
        raise ApiError(401, "wrong_token")
    key = secrets.token_urlsafe(32)
    from autodo.adapters.web.app_routes import browser_language

    with _lock:
        _open.clear()  # one setup at a time
        _open[key] = Progress(language=browser_language(request.headers.get("accept-language")))
    response = JSONResponse(Done().model_dump())
    response.set_cookie(COOKIE, key, path="/", secure=True, httponly=True, samesite="strict")
    return response


@router.post("/firstrun/setup/start", response_model=Done)
def start(body: Start, request: Request, _instance: Inst) -> Done:
    progress = _at(request, "start")[1]
    progress.existing = body.existing
    progress.step = ("folder" if progress.signed else "cloud") if body.existing else "machine"
    return Done()


@router.post("/firstrun/setup/back", response_model=Done)
def back(request: Request, _instance: Inst) -> Done:
    progress = _at(request)[1]
    progress.step = BACK.get(progress.step, "start")
    if progress.step in ("start", "cloud") and progress.sign_in is not None:
        progress.sign_in.cancel()
        progress.sign_in = None
    if progress.step == "cloud":
        progress.signed = None
    progress.new = None  # passwords and keys are never kept when going back
    return Done()


@router.put("/firstrun/setup/machine", response_model=Done)
def machine(body: Machine, request: Request, instance: Inst) -> Done:
    progress = _at(request, "machine")[1]
    try:
        progress.computer = auth.check_instance_name(body.computer)
    except auth.Rejected:
        raise ApiError(422, "invalid", {"computer": "invalid"}) from None
    try:
        setup.storage_folder(instance)
    except setup.SetupRejected:
        raise ApiError(409, "storage_not_empty") from None
    progress.language = body.language
    progress.step = "unlock" if progress.existing and progress.vault_id else "user"
    return Done()


@router.put("/firstrun/setup/user", response_model=Done)
def user(body: NewUser, request: Request, instance: Inst) -> Done:
    progress = _at(request, "user")[1]
    name = body.user.strip()
    try:
        auth.check_user_name(name)
    except auth.Rejected:
        raise ApiError(422, "invalid", {"user": "invalid"}) from None
    if body.password != body.password2:
        raise ApiError(422, "invalid", {"password2": "mismatch"})
    if len(body.password) < auth.MIN_PASSWORD_LENGTH:
        raise ApiError(422, "invalid", {"password": "too_short"})
    progress.user = name
    progress.new = vault.build(name, body.password, instance.options.kdf)
    progress.created = instance.clock()
    progress.step = "sheet"
    return Done()


@router.post("/firstrun/setup/confirm", response_model=Where)
def confirm(body: LastGroup, request: Request, instance: Inst) -> Response:
    """Write the instance once the last group of the sheet is typed back (CFG-020.a, .b)."""
    key, progress = _at(request, "sheet")
    new = progress.new
    if new is None:
        raise ApiError(409, "start_again")
    if not vault.group_matches(new.recovery_key, body.last_group):
        raise ApiError(422, "invalid", {"last_group": "wrong"})
    try:
        folder = setup.storage_folder(instance)
        setup.commit(instance, new, progress.computer, progress.user, folder, progress.language)
    except setup.SetupRejected:
        progress.step, progress.new = "machine", None
        raise ApiError(409, "storage_not_empty") from None
    if progress.signed is not None:
        # signed in to look for existing data and found none: keep the drive (SHR-001.e)
        with contextlib.suppress(CloudRefused):
            instance.cloud.connect_signed(progress.driver, progress.signed, progress.user)
    FirstRun(instance, _deps.web(request).context.start_job).begin(progress.user)
    return _logged_in(instance, key, progress.user, FIRST_RUN, _token(request))


@router.post("/firstrun/setup/cloud", response_model=Done)
def cloud(body: DriverChoice, request: Request, instance: Inst) -> Done:
    progress = _at(request, "cloud")[1]
    chosen = instance.cloud.drivers.get(body.driver)
    if chosen is None:
        raise ApiError(422, "invalid", {"driver": "unknown"})
    try:
        progress.sign_in = chosen.start_sign_in()
    except SignInFailed as exc:
        log.warning("%s sign-in did not start: %s", chosen.label, exc)
        raise ApiError(422, "invalid", {"driver": "sign_in_failed"}) from None
    progress.driver = body.driver
    return Done()


@router.put("/firstrun/setup/vault", response_model=Done)
def pick_vault(body: VaultChoice, request: Request, instance: Inst) -> Done:
    progress = _at(request, "folder")[1]
    try:
        vaults = _source(instance, progress).vaults()
    except RestoreFailed:
        raise ApiError(422, "invalid", {"vault": "unreadable"}) from None
    if body.vault not in vaults:
        raise ApiError(422, "invalid", {"vault": "unknown"})
    progress.vault_id = body.vault
    progress.step = "machine"
    return Done()


@router.put("/firstrun/setup/vault_folder", response_model=Done)
def vault_folder(body: VaultFolder, request: Request, instance: Inst) -> Done:
    """Find existing data by its folder's path, when it is not in ``autodo/`` (STO-024)."""
    progress = _at(request, "folder")[1]
    source = _source(instance, progress)
    try:
        found = source.look(body.folder)
    except RestoreFailed:
        raise ApiError(422, "invalid", {"folder": "not_found"}) from None
    progress.paths[found] = source.paths[found]
    progress.vault_id = found
    progress.step = "machine"
    return Done()


@router.post("/firstrun/setup/unlock", response_model=Where)
def unlock(body: Unlock, request: Request, instance: Inst) -> Response:
    """Unlock, download, check and keep the existing data (SHR-001); no First run after it."""
    key, progress = _at(request, "unlock")
    if progress.signed is None:
        raise ApiError(409, "start_again")
    progress.user = body.user.strip()
    source = _source(instance, progress)
    try:
        unlocked = source.unlock(
            progress.vault_id,
            progress.user,
            password=body.password,
            recovery_key=body.recovery_key,
            new_password=body.new_password,
            new_password2=body.new_password2,
        )
        if unlocked.recovery and unlocked.holder is not None and not body.take_over:
            raise ApiError(409, "take_over")
        staging = source.stage(unlocked, body.new_password)
        source.commit_fresh(unlocked, staging, progress.computer, progress.language)
    except (RestoreFailed, CloudRefused):
        raise ApiError(401, "wrong_login") from None
    return _logged_in(instance, key, progress.user, TODAY, _token(request))
