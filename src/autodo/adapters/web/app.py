"""FastAPI app factory: security middleware, shared helpers and the routers (design D10).

Routers: ``auth`` (login, logout, recovery), ``wizard`` (setup and restore), ``admin`` (home,
settings, users, audit log, health and jobs) and ``runtime`` (``/healthz``, ``/tls``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo import running_version
from autodo.adapters.net.hostprobe import SocketHostProbe
from autodo.adapters.setup_token import SetupToken
from autodo.adapters.tls import TlsFiles
from autodo.adapters.web import core_texts, formats, i18n, ui
from autodo.adapters.web.api import _errors as api_errors
from autodo.adapters.web.security import CallNext, forbidden, security_middleware
from autodo.core.generations import SYNC_MAX_AGE
from autodo.core.generations import Warning as StatusWarning
from autodo.core.generations import warnings as status_warnings
from autodo.core.health import HealthReport
from autodo.instance import Instance, Locked
from autodo.ports.hostservices import HostProbe
from autodo.ports.scopes import Scope

HERE = Path(__file__).parent
HEALTH_MAX_AGE = timedelta(minutes=5)
COOKIE = "__Host-autodo_session"
UNCLAIMED_PATHS = (
    "/setup",
    "/healthz",
    "/tls",
    "/next/setup",
    "/next/assets",
    "/api/firstrun/setup",
)
"""Paths an unclaimed instance serves instead of redirecting to ``/setup`` (CTR-008.b)."""
LANGUAGE_COOKIE = "__Host-autodo_language"
"""The wizard's language choice until the instance is set up (CFG-001, LNG-001.c)."""
PUBLIC_PATHS = ("/login", "/recovery", *UNCLAIMED_PATHS)
"""Paths that need no session (USR-005)."""
READER_PATHS = (
    "/login",
    "/logout",
    "/setup",
    "/settings/cloud/lease",
    "/settings/cloud/fork",
    "/settings/cloud/replace",
    "/settings/cloud/connect",
    "/settings/cloud/cancel",
    "/settings/cloud/disconnect",
    "/settings/cloud/run/sync",
)
"""What a computer without the write lease may still post: logging in and out, the lease and
fork actions, and its own cloud sign-in (SHR-004, design D6 and D9)."""


@dataclass(frozen=True)
class RuntimeWeb:
    """What the container instance adds to the dashboard (CTR-004, -005, -007, -008)."""

    tls: TlsFiles
    fingerprint: str
    alive: Callable[[], bool]
    setup: SetupToken
    client_allowed: Callable[[str | None], bool]


def _run_in_thread(target: Callable[[], object]) -> None:
    import threading

    threading.Thread(target=target, name="autodo-manual-job", daemon=True).start()


@dataclass(frozen=True)
class WebContext:
    instance: Instance
    health: Callable[[], HealthReport] | None = None
    """Runs the health checks (HLT-007); ``None`` shows no health information."""
    runtime: RuntimeWeb | None = None
    start_job: Callable[[Callable[[], object]], None] = _run_in_thread
    """Runs a job started from the health page (JOB-005); tests run it inline."""
    host_probe: HostProbe = field(default_factory=SocketHostProbe)
    """Finds services on this computer for the presets (CON-013); tests use a fake."""
    next_ui: bool = False
    """Serve the new app at ``/next/`` and its API at ``/api/`` (API-001; ``AUTODO_NEXT_UI=1``)."""
    next_dir: Path = HERE / "next"
    """Where ``npm run build`` writes the new app (design D2); tests point it at a fake build."""

    @property
    def clock(self) -> Callable[[], datetime]:
        return self.instance.clock


@dataclass(frozen=True)
class ChatPanel:
    scope_id: int | None
    scopes: list[tuple[int, str]]


@dataclass(frozen=True)
class Viewer:
    """The logged-in user for this request."""

    user_name: str
    token: str
    instance_name: str
    warnings: tuple[StatusWarning, ...] = ()
    health: HealthReport | None = None
    theme: str | None = None
    """``light``, ``dark`` or ``None`` to match the device (UIX-006)."""
    waiting: int = 0
    """Proposals waiting for a decision, shown next to `Waiting for you` (UIX-002)."""
    top_scopes: tuple[tuple[int, str], ...] = ()
    """The top-level scopes listed under Scopes in the sidebar (UIX-002.c)."""
    banner: str | None = None
    """The read-only banner of a computer without the write lease (SHR-004)."""
    handover: str | None = None
    """Who asks the holder for the write lease, shown on every page (SHR-005)."""


def sentence(text: str) -> str:
    """A refusal as a sentence for people: capitalised and ending in a full stop (UIX-007)."""
    text = text.strip()
    if not text:
        return text
    text = text[:1].upper() + text[1:]
    return text if text.endswith((".", "!", "?")) else text + "."


class LoginRequired(Exception):
    pass


def _path_in(path: str, prefixes: tuple[str, ...]) -> bool:
    return path.startswith("/static/") or any(
        path == p or path.startswith(p + "/") for p in prefixes
    )


@dataclass
class Web:
    """Shared by the routers: the context, templates and the session dependency."""

    context: WebContext
    templates: Jinja2Templates
    latest_health: list[HealthReport] = field(default_factory=list[HealthReport])

    @property
    def instance(self) -> Instance:
        return self.context.instance

    def language(self, request: Request) -> str:
        """The language of this request: the instance's, or before setup the wizard's choice,
        else the browser's (LNG-001)."""
        if self.instance.claimed():
            return self.instance.language()
        chosen = request.cookies.get(LANGUAGE_COOKIE)
        if chosen in i18n.LANGUAGES:
            return chosen
        return i18n.from_accept_language(request.headers.get("accept-language"))

    def render(self, request: Request, name: str, code: int = 200, **values: Any) -> HTMLResponse:
        i18n.use(self.language(request))
        values["lang"] = i18n.current()
        for slot in ("message", "notice"):
            if isinstance(values.get(slot), str) and not hasattr(values[slot], "__html__"):
                values[slot] = i18n.message(values[slot])
        if isinstance(values.get("errors"), dict):
            values["errors"] = {
                k: i18n.message(v) if isinstance(v, str) and not hasattr(v, "__html__") else v
                for k, v in values["errors"].items()
            }
        values.setdefault("viewer", None)
        values.setdefault("message", None)
        values.setdefault("errors", {})
        values.setdefault("crumbs", ())
        values["place"] = ui.place(request.url.path)
        if values["viewer"] is not None and "panel" not in values:
            values["panel"] = self.panel(values["viewer"], values.get("scope"))
        return self.templates.TemplateResponse(request, name, values, status_code=code)

    def confirm(
        self,
        request: Request,
        viewer: Viewer,
        title: str,
        body: str,
        ok: str,
        cancel: str,
        hidden: dict[str, str] | None = None,
    ) -> HTMLResponse:
        """Ask before removing something when the page's dialog could not (UIX-007.c, no "
        "scripts)."""
        return self.render(
            request,
            "confirm.html",
            viewer=viewer,
            title=title,
            body=body,
            ok=ok,
            action=request.url.path,
            cancel=cancel,
            hidden=hidden or {},
        )

    def panel(self, viewer: Viewer, scope: object) -> ChatPanel:
        """The chat panel: the page's scope, else the one chosen last, else a choice (CHT-001)."""
        instance = self.instance
        chosen = (
            scope.id if isinstance(scope, Scope) else instance.chat.last_scope(viewer.user_name)
        )
        return ChatPanel(chosen, [(s.id, s.name) for s in instance.scopes.scopes()])

    def health_report(self, fresh: bool) -> HealthReport | None:
        """The cached report while it is under 5 minutes old, else a new one (HLT-007.c)."""
        if self.context.health is None:
            return None
        cached = self.latest_health[0] if self.latest_health else None
        if fresh or cached is None or self.context.clock() - cached.ran_at >= HEALTH_MAX_AGE:
            cached = self.context.health()
            self.latest_health[:] = [cached]
        return cached

    def maybe_viewer(self, request: Request) -> Viewer | None:
        """The session's user on a public page, or ``None`` when nobody is logged in."""
        try:
            return self.viewer(request)
        except LoginRequired:
            return None

    def viewer(self, request: Request) -> Viewer:
        """The session's user, or :class:`LoginRequired` (USR-005)."""
        token = request.cookies.get(COOKIE)
        instance = self.instance
        if not token or not instance.unlocked:
            raise LoginRequired
        session = instance.sessions.get(token)
        if session is None:
            raise LoginRequired
        try:
            alerts = tuple(
                status_warnings(
                    instance.histories(), self.context.clock(), instance.cloud.connected()
                )
            )
            name = instance.instance_name()
            banner, handover, alerts = self._lease(alerts)
        except Locked:
            raise LoginRequired from None
        fresh = request.url.path == "/health"
        top = tuple((s.id, s.name) for s, depth in instance.scopes.tree() if depth == 0)
        return Viewer(
            session.user,
            token,
            name,
            alerts,
            self.health_report(fresh),
            instance.theme(session.user),
            instance.assistant.waiting_count(),
            top,
            banner,
            handover,
        )

    def _lease(
        self, alerts: tuple[StatusWarning, ...]
    ) -> tuple[str | None, str | None, tuple[StatusWarning, ...]]:
        """The read-only banner, a handover request, and on a reader the sync warning about the
        holder's newest data instead of this computer's own runs (SHR-004, SHR-005, STO-012.c)."""
        instance = self.instance
        if not instance.cloud.connected():
            return None, None, alerts
        sharing = instance.sharing
        if instance.holds_lease():
            request = sharing.handover_request()
            asks = None
            if request is not None:
                who = request.handover_by or request.user or i18n.text("lease.someone")
                asks = i18n.text("lease.asks", who=who, machine=request.machine)
            return None, asks, alerts
        alerts = tuple(a for a in alerts if a.kind != "sync")
        newest = sharing.newest()
        now = self.context.clock()
        if newest is not None and now - newest[0] > SYNC_MAX_AGE:
            at, machine = newest
            alerts = (
                StatusWarning(
                    "sync",
                    i18n.text("lease.newest_old", machine=machine, at=formats.when(at)),
                ),
                *alerts,
            )
        banner = sharing.banner()
        return None if banner is None else i18n.message(banner), None, alerts


def logged_in(token: str, to: str = "/") -> Response:
    response = RedirectResponse(to, status_code=303)
    response.set_cookie(COOKIE, token, path="/", secure=True, httponly=True, samesite="strict")
    return response


def create_web_app(context: WebContext) -> FastAPI:
    from autodo.adapters.web import (
        admin,
        api,
        assistant_pages,
        auth,
        cloud_pages,
        followup_pages,
        fx_pages,
        inbox_pages,
        ledger_pages,
        llm_pages,
        mail_pages,
        net_worth_pages,
        next_app,
        runtime_routes,
        scope_pages,
        search_pages,
        tuning_pages,
        update_pages,
        vat_pages,
        wizard,
    )

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    templates = Jinja2Templates(directory=HERE / "templates")
    web = Web(context, templates)
    instance = context.instance
    runtime = context.runtime

    # Starlette runs the last-added middleware first: LAN gate, then WEB-002/WEB-004, then setup.
    @app.middleware("http")
    async def setup_redirect(request: Request, call_next: CallNext) -> Response:  # pyright: ignore[reportUnusedFunction]
        path = request.url.path
        if not instance.claimed() and not _path_in(path, UNCLAIMED_PATHS):
            new_look = context.next_ui and (path == "/next" or path.startswith("/next/"))
            return RedirectResponse("/next/setup" if new_look else "/setup", status_code=303)
        return await call_next(request)

    app.middleware("http")(security_middleware)

    @app.middleware("http")
    async def language(request: Request, call_next: CallNext) -> Response:  # pyright: ignore[reportUnusedFunction]
        i18n.use(web.language(request))
        return await call_next(request)

    if runtime is not None:

        @app.middleware("http")
        async def lan_gate(request: Request, call_next: CallNext) -> Response:  # pyright: ignore[reportUnusedFunction]
            client = request.client.host if request.client else None
            if not runtime.client_allowed(client):
                return forbidden(request)
            return await call_next(request)

    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates.env.globals["host_encryption_advice"] = i18n.L("app.host_encryption_advice")  # pyright: ignore[reportUnknownMemberType]
    templates.env.globals["app_version"] = running_version()  # pyright: ignore[reportUnknownMemberType]
    ui.install(templates.env)
    formats.install(templates.env)
    core_texts.install(templates.env)
    templates.env.globals.update(  # pyright: ignore[reportUnknownMemberType]
        t=i18n.t, tn=i18n.tn, js_texts=i18n.js_texts, LANGUAGE_NAMES=i18n.LANGUAGE_NAMES
    )

    @app.middleware("http")
    async def read_only(request: Request, call_next: CallNext) -> Response:  # pyright: ignore[reportUnusedFunction]
        """A computer without the write lease changes no shared data (SHR-004.b, design D6)."""
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and not _path_in(request.url.path, READER_PATHS)
            and instance.claimed()
            and instance.unlocked
            and instance.cloud.connected()
            and not instance.holds_lease()
        ):
            if request.url.path.startswith("/api/"):
                return api_errors.answer(423, "read_only")
            return web.render(
                request,
                "read_only.html",
                423,
                viewer=web.maybe_viewer(request),
                message=sentence(instance.sharing.refusal()),
            )
        return await call_next(request)

    @app.exception_handler(LoginRequired)
    async def _login_required(_request: Request, _exc: LoginRequired) -> Response:  # pyright: ignore[reportUnusedFunction]
        response = RedirectResponse("/login", status_code=303)
        response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")
        return response

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> Response:  # pyright: ignore[reportUnusedFunction]
        return web.render(request, "error.html", exc.status_code, status=exc.status_code)

    if context.next_ui:
        app.mount("/api", api.build(web))
        next_app.routes(app, web, context.next_dir)
    auth.routes(app, web)
    admin.routes(app, web)
    cloud_pages.routes(app, web)
    llm_pages.routes(app, web)
    mail_pages.routes(app, web)
    followup_pages.routes(app, web)
    ledger_pages.routes(app, web)
    inbox_pages.routes(app, web)
    net_worth_pages.routes(app, web)
    fx_pages.routes(app, web)
    update_pages.routes(app, web)
    vat_pages.routes(app, web)
    scope_pages.routes(app, web)
    tuning_pages.routes(app, web)
    search_pages.routes(app, web)
    assistant_pages.routes(app, web)
    if runtime is not None:
        wizard.routes(app, web, runtime.setup)
        runtime_routes.routes(app, web, runtime)
    return app
