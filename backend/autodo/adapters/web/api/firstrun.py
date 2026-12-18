"""First run's endpoints (CFG-021 to CFG-030): logging in, the questions, the first report.

Each answer is passed to the service that owns it; this module holds no rules of its own (P6).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response

from autodo.adapters.web.api import _deps, _setup
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.firstrun import (
    Backup,
    BackupChoice,
    Driver,
    Login,
    LoginOptions,
    Mailbox,
    MailCertificate,
    MailChoice,
    MailPresets,
    ModelAnswer,
    ModelChoice,
    PapersChoice,
    PasskeyLogin,
    PasskeyPossible,
    Recovery,
    Report,
    Runtime,
    SignInPrompt,
    State,
    TrustChoice,
    UpdatesChoice,
    Where,
    You,
)
from autodo.adapters.web.api.office import CERTIFICATE_STATES, certificate_of, service_of
from autodo.adapters.web.presets import BY_KEY, MAIL_PRESET, MAIL_PRESETS
from autodo.cloud import CloudRefused
from autodo.core.hostservices import find_host
from autodo.firstrun import FirstRun, FirstRunRefused, papers_folder
from autodo.instance import ActionRefused, Instance, LoginFailed, LoginLocked
from autodo.llm import ActionRefused as ModelRefused
from autodo.mail import ActionRefused as MailRefused
from autodo.passkeys import PasskeyRefused
from autodo.ports.mail import MailConnectionRecord
from autodo.ports.store import NewerDatabase

router = APIRouter()
router.include_router(_setup.router)
Inst = Annotated[Instance, Depends(_deps.instance)]
HOME = "/"
FIRST_RUN = "/firstrun"
RUNTIMES = ("ollama", "lm_studio")


def first_run(request: Request) -> FirstRun:
    return FirstRun(_deps.instance(request), _deps.web(request).context.start_job)


Run = Annotated[FirstRun, Depends(first_run)]


def refused(exc: FirstRunRefused) -> ApiError:
    code = str(exc)
    if code == "not_for_you":
        return ApiError(409, "conflict")
    return ApiError(422, "invalid", {"answer": code})


# ── logging in (CFG-021) ─────────────────────────────────────────────────────
def safe_next(target: str) -> str | None:
    from autodo.adapters.web.app_routes import safe_next as check

    return check(target)


@router.post("/firstrun/login", response_model=Where)
def login(body: Login, request: Request, instance: Inst) -> Response:
    """The login of USR-004 and USR-005: a session cookie, then back where the user was."""
    from autodo.adapters.web.app import COOKIE

    try:
        token = instance.login(body.user.strip(), body.password)
    except LoginLocked:
        raise ApiError(429, "locked") from None
    except LoginFailed:
        raise ApiError(401, "wrong_login") from None
    except NewerDatabase:
        raise ApiError(409, "newer_database") from None
    run = first_run(request)
    to = FIRST_RUN if run.for_user(body.user.strip()) else safe_next(body.next) or HOME
    response = JSONResponse(Where(to=to).model_dump())
    response.set_cookie(COOKIE, token, path="/", secure=True, httponly=True, samesite="strict")
    return response


@router.get("/firstrun/passkey/possible", response_model=PasskeyPossible)
def passkey_possible(request: Request, instance: Inst) -> PasskeyPossible:
    """Whether the login screen opens on a passkey (CFG-021.b to .d)."""
    passkeys = instance.passkeys
    rp_id = passkeys.rp_id(_deps.page(request)[0])
    here = rp_id is not None and passkeys.any_for(rp_id)
    elsewhere = not here and passkeys.any_elsewhere(rp_id)
    return PasskeyPossible(possible=rp_id is not None, any=here, elsewhere=elsewhere)


@router.post("/firstrun/passkey/options", response_model=LoginOptions)
def passkey_options(request: Request, instance: Inst) -> LoginOptions:
    try:
        return LoginOptions(options=instance.passkeys.request_options(_deps.page(request)[0]))
    except PasskeyRefused as exc:
        raise ApiError(422, str(exc)) from None


@router.post("/firstrun/passkey", response_model=Where)
def passkey_login(body: PasskeyLogin, request: Request, instance: Inst) -> Response:
    """A login with a passkey (USR-004.d): every failure gets the answer of a wrong password."""
    from autodo.adapters.web.app import COOKIE

    try:
        user, token, note_use = instance.login_passkey(
            _deps.page(request)[1], body.credential, body.prf
        )
    except LoginLocked:
        raise ApiError(429, "locked") from None
    except LoginFailed:
        raise ApiError(401, "wrong_login") from None
    except NewerDatabase:
        raise ApiError(409, "newer_database") from None
    _deps.web(request).context.start_job(note_use)
    run = first_run(request)
    to = FIRST_RUN if run.for_user(user) else safe_next(body.next) or HOME
    response = JSONResponse(Where(to=to).model_dump())
    response.set_cookie(COOKIE, token, path="/", secure=True, httponly=True, samesite="strict")
    return response


@router.post("/firstrun/recovery", response_model=Done)
def recover(body: Recovery, instance: Inst) -> Done:
    """A new password with the recovery key (VLT-005)."""
    try:
        instance.recover(body.recovery_key, body.user.strip(), body.password, body.password2)
    except LoginLocked:
        raise ApiError(429, "locked") from None
    except LoginFailed:
        raise ApiError(401, "wrong_key") from None
    except ActionRefused:
        raise ApiError(422, "invalid", {"password": "invalid"}) from None
    return Done()


# ── where First run stands (CFG-022) ─────────────────────────────────────────
@router.get("/firstrun", response_model=State)
def state(user: _deps.User, run: Run, instance: Inst) -> State:
    mail = instance.mail
    boxes = [c for c in mail.connections() if mail.here(c)]
    llm = instance.llm
    chosen = llm.chosen()
    cloud = instance.cloud
    pending = cloud.pending()
    if pending is not None and pending.by == user:
        try:
            if cloud.poll():
                run.start_job(lambda: instance.run_job("sync", started_by=f"user:{user}"))
                if run.for_user(user):
                    run.backup_connected(user)
        except CloudRefused:
            cloud.cancel()
    settings = cloud.settings()
    pending = cloud.pending()
    prompt = pending.sign_in.prompt if pending is not None and pending.by == user else None
    check = instance.release_check
    return State(
        for_you=run.for_user(user),
        done=run.done(),
        questions=run.questions(),  # type: ignore[arg-type]
        answered=run.answered(),  # type: ignore[arg-type]
        skipped=run.skipped(),  # type: ignore[arg-type]
        next=run.next(),  # type: ignore[arg-type]
        name=run.name(user),
        language=instance.language(),  # type: ignore[arg-type]
        mailbox=mailbox_of(boxes[0]) if boxes else None,
        model=ModelAnswer(
            name=chosen.model.name, connected=chosen.service.last_test_ok is not False
        )
        if chosen is not None
        else None,
        model_reachable=run.model_reachable(),
        backup=Backup(
            driver=settings.driver,
            label=cloud.label() or settings.driver,
            account=settings.account,
        )
        if settings is not None
        else None,
        backup_pending=None if prompt is None else SignInPrompt(url=prompt.url, code=prompt.code),
        drivers=[Driver(id=key, label=label) for key, label in cloud.choices()],
        papers=run.copy_to(),  # type: ignore[arg-type]
        papers_folder=papers_folder(),
        trust=run.trust(),  # type: ignore[arg-type]
        updates=check.enabled() if check.answered() else None,
        updates_host=check.host,
    )


def mailbox_of(box: MailConnectionRecord) -> Mailbox:
    """The mailbox of the mail question, with the certificate it waits on (CON-009)."""
    found = certificate_of(box)
    waiting = found is not None and found.state != "trusted"
    return Mailbox(
        address=box.user,
        connected=box.last_test_ok is not False and not waiting,
        certificate=found.fingerprint if found is not None and waiting else None,
    )


# ── the questions ────────────────────────────────────────────────────────────
@router.put("/firstrun/you", response_model=Done)
def you(body: You, user: _deps.User, run: Run) -> Done:
    try:
        run.answer_you(user, body.name)
    except FirstRunRefused as exc:
        if str(exc) == "missing":
            raise ApiError(422, "invalid", {"name": "missing"}) from None
        raise refused(exc) from None
    return Done()


@router.get("/firstrun/mail", response_model=MailPresets)
def presets(_user: _deps.User) -> MailPresets:
    return MailPresets.model_validate(
        {"presets": [{"key": p.key, "host": p.host, "port": p.port} for p in MAIL_PRESETS]}
    )


@router.post("/firstrun/mail", response_model=Done)
def connect_mail(body: MailChoice, request: Request, user: _deps.User, run: Run) -> Done:
    """Save a mailbox with a preset, then test it before it counts as connected (CFG-024)."""
    instance = run.instance
    mail = instance.mail
    if run.has_mailbox():
        raise ApiError(409, "conflict")
    preset = MAIL_PRESET[body.preset]
    host = body.host.strip()
    port = body.port or preset.port
    if not host and preset.service is not None:
        address = request.client.host if request.client else None
        found = find_host(preset.service, address, _deps.web(request).context.host_probe)
        if found is None:
            raise ApiError(422, "invalid", {"host": "not_found"})
        host, port = found.host, found.port
    host = host or preset.host
    if not host:
        raise ApiError(422, "invalid", {"host": "missing"})
    areas = instance.scopes.areas()
    try:
        added = mail.add_connection(
            user,
            body.address.strip(),
            host,
            str(port),
            preset.security,
            body.address.strip(),
            body.password,
            str(areas[0].id) if areas else "",
            False,
            preset.tidy(),
            preset.webmail,
        )
    except ActionRefused:
        raise ApiError(422, "invalid", {"address": "invalid"}) from None
    result = mail.test_connection(user, added.id)
    if not result.ok and result.state in CERTIFICATE_STATES:
        # Kept, so the question can show the certificate to trust (CON-009, CFG-024.c).
        raise ApiError(422, "invalid", {"password": "certificate_not_trusted"})
    if not result.ok:
        mail.remove_connection(user, added.id)
        raise ApiError(422, "invalid", {"password": result.state.replace(" ", "_")})
    try:
        run.mail_connected(user)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


@router.post("/firstrun/mail/certificate", response_model=Done)
def trust_mail_certificate(body: MailCertificate, user: _deps.User, run: Run) -> Done:
    """Trust the certificate the mail question showed, then test the mailbox again (CON-009,
    CFG-024.c)."""
    mail = run.instance.mail
    waiting = [c for c in mail.connections() if mail.here(c) and c.pending_cert is not None]
    if not waiting:
        raise ApiError(409, "conflict")
    try:
        mail.trust_certificate(user, waiting[0].id, body.fingerprint)
    except MailRefused:
        raise ApiError(409, "conflict") from None
    result = mail.test_connection(user, waiting[0].id)
    if not result.ok:
        raise ApiError(422, "invalid", {"password": result.state.replace(" ", "_")})
    try:
        run.mail_connected(user)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


def _runtime(request: Request) -> tuple[str, str, str] | None:
    """The first runtime that answers on this computer: (preset, label, base URL)."""
    address = request.client.host if request.client else None
    probe = _deps.web(request).context.host_probe
    for key in RUNTIMES:
        preset = BY_KEY[key]
        assert preset.service is not None  # noqa: S101 - runtimes run on this computer
        found = find_host(preset.service, address, probe)
        if found:
            return key, preset.title, preset.url_for(found)
    return None


@router.get("/firstrun/model", response_model=Runtime)
def runtime(request: Request, _user: _deps.User) -> Runtime:
    found = _runtime(request)
    if found is None:
        return Runtime(url=None, label=None)
    key, label, url = found
    return Runtime(url=url, label=label, service="lm_studio" if key == "lm_studio" else "ollama")


@router.post("/firstrun/model", response_model=Done)
def connect_model(body: ModelChoice, user: _deps.User, run: Run) -> Done:
    """A model of a service connected the way Connections does it (CON-013, CON-017, CON-018),
    chosen and tested."""
    llm = run.instance.llm
    if not body.model.strip():
        raise ApiError(422, "invalid", {"model": "missing"})
    found = service_of(run.instance, body.service)
    try:
        llm.choose_model(user, found.id, body.model)
    except ModelRefused:
        raise ApiError(422, "invalid", {"model": "invalid"}) from None
    llm.check_service(user, found.id)
    try:
        run.model_connected(user)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


@router.post("/firstrun/backup", response_model=Done)
def connect_backup(body: BackupChoice, user: _deps.User, run: Run) -> Done:
    """Start the provider's sign-in (STO-006); ``GET /firstrun`` follows it."""
    cloud = run.instance.cloud
    if cloud.connected():
        raise ApiError(409, "conflict")
    pending = cloud.pending()
    if pending is not None:
        cloud.cancel()
    try:
        cloud.start(body.driver, user)
    except CloudRefused:
        raise ApiError(422, "invalid", {"driver": "unknown"}) from None
    return Done()


@router.put("/firstrun/papers", response_model=Done)
def papers(body: PapersChoice, user: _deps.User, run: Run) -> Done:
    try:
        run.answer_papers(user, body.copy_to, body.confirm)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


@router.put("/firstrun/trust", response_model=Done)
def trust(body: TrustChoice, user: _deps.User, run: Run) -> Done:
    try:
        run.answer_trust(user, body.trust)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


@router.put("/firstrun/updates", response_model=Done)
def updates(body: UpdatesChoice, user: _deps.User, run: Run) -> Done:
    try:
        run.answer_updates(user, body.check)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


@router.post("/firstrun/{question}/skip", response_model=Done)
def skip(question: str, user: _deps.User, run: Run) -> Done:
    try:
        run.skip(user, question)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


# ── the first report (CFG-029) ───────────────────────────────────────────────
@router.post("/firstrun/report", response_model=Done)
def start_report(user: _deps.User, run: Run) -> Done:
    try:
        run.start_report(user)
    except FirstRunRefused as exc:
        raise refused(exc) from None
    return Done()


@router.get("/firstrun/report", response_model=Report)
def report(_user: _deps.User, run: Run, request: Request) -> Report:
    """The counts of the first mail check, and the weather word Today gives (CFG-029)."""
    counts = run.counts()
    mailbox = run.has_mailbox()
    web = _deps.web(request)
    weather = run.instance.today.report(None, web.health_report).weather if mailbox else "fog"
    return Report(
        started=counts.started,
        finished=counts.finished,
        mailbox=mailbox,
        read=counts.read,
        filed=counts.filed,
        put_away=counts.put_away,
        need_you=counts.need_you,
        weather=weather,
    )
