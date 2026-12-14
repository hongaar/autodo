"""The web adapter: the app at the root, its API under ``/api/`` (API-007, ADR 0018).

The server keeps only a few addresses of its own: ``/api/``, ``/healthz``, ``/tls`` with its CA
downloads, and the calendar feed. Every other ``GET`` is the app's entry page (app_routes).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, Response

from autodo.adapters.net.hostprobe import SocketHostProbe
from autodo.adapters.setup_token import SetupToken
from autodo.adapters.tls import TlsFiles
from autodo.adapters.web.api import _errors as api_errors
from autodo.adapters.web.security import CallNext, forbidden, security_middleware
from autodo.core.health import HealthReport
from autodo.instance import Instance, Locked
from autodo.ports.hostservices import HostProbe

HERE = Path(__file__).parent
HEALTH_MAX_AGE = timedelta(minutes=5)
COOKIE = "__Host-autodo_session"
UNCLAIMED_PATHS = (
    "/setup",
    "/healthz",
    "/tls",
    "/assets",
    "/manifest.webmanifest",
    "/icon.svg",
    "/icon-192.png",
    "/icon-512.png",
    "/api/firstrun/setup",
    "/api/tls",
)
"""Paths an unclaimed instance serves instead of redirecting to ``/setup`` (CTR-008.b), and the app
manifest with its icons (WEB-005.b)."""
READER_PATHS = (
    "/api/firstrun/login",
    "/api/firstrun/passkey",
    "/api/shell/logout",
    "/api/office/sharing",
)
"""What a computer without the write lease may still post: logging in and out, and the sharing
actions (SHR-004, SHR-012 to SHR-014)."""


@dataclass(frozen=True)
class RuntimeWeb:
    """What the container instance adds (CTR-004, -005, -007, -008)."""

    tls: TlsFiles
    fingerprint: str
    alive: Callable[[], bool]
    setup: SetupToken
    client_allowed: Callable[[str | None], bool]


def _run_in_thread(target: Callable[[], object]) -> None:
    threading.Thread(target=target, name="autodo-manual-job", daemon=True).start()


@dataclass(frozen=True)
class WebContext:
    instance: Instance
    health: Callable[[], HealthReport] | None = None
    """Runs the health checks (HLT-012); ``None`` shows no health information."""
    runtime: RuntimeWeb | None = None
    start_job: Callable[[Callable[[], object]], None] = _run_in_thread
    """Runs a job started from This installation, or a refresh of the health checks; tests run it
    inline."""
    host_probe: HostProbe = field(default_factory=SocketHostProbe)
    """Finds services on this computer for the presets (CON-013); tests use a fake."""
    built: Path = HERE / "built"
    """Where ``npm run build`` writes the app; tests point it at a fake build."""

    @property
    def clock(self) -> Callable[[], datetime]:
        return self.instance.clock


def _path_in(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path == p or path.startswith(p + "/") for p in prefixes)


@dataclass
class Web:
    """Shared by the routers: the context, the latest health report and the session's user."""

    context: WebContext
    latest_health: list[HealthReport] = field(default_factory=list[HealthReport])
    _checking: threading.Lock = field(default_factory=threading.Lock)
    """Held while the checks run in the background, so only one such run goes at a time."""

    @property
    def instance(self) -> Instance:
        return self.context.instance

    def health_report(self, fresh: bool) -> HealthReport | None:
        """With ``fresh``, or before the first report, the checks run now. Otherwise the latest
        report answers at once; when it is 5 minutes old or more, the checks run again in the
        background for the next ask."""
        context = self.context
        health = context.health
        if health is None:
            return None
        cached = self.latest_health[0] if self.latest_health else None
        if fresh or cached is None:
            return self._check(health)
        if context.clock() - cached.ran_at >= HEALTH_MAX_AGE and self._checking.acquire(False):
            context.start_job(lambda: self._check_in_background(health))
        return cached

    def _check(self, health: Callable[[], HealthReport]) -> HealthReport:
        report = health()
        self.latest_health[:] = [report]
        return report

    def _check_in_background(self, health: Callable[[], HealthReport]) -> None:
        try:
            self._check(health)
        finally:
            self._checking.release()

    def user(self, request: Request) -> str | None:
        """The session's user, or ``None`` when nobody is logged in (USR-005)."""
        token = request.cookies.get(COOKIE)
        instance = self.instance
        if not token or not instance.unlocked:
            return None
        try:
            session = instance.sessions.get(token)
        except Locked:
            return None
        return None if session is None else session.user


def create_web_app(context: WebContext) -> FastAPI:
    from autodo.adapters.web import api, app_routes, calendar_feed, runtime_routes

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    web = Web(context)
    instance = context.instance
    runtime = context.runtime

    # Starlette runs the last-added middleware first: LAN gate, then WEB-002/WEB-004, then setup.
    @app.middleware("http")
    async def setup_redirect(request: Request, call_next: CallNext) -> Response:  # pyright: ignore[reportUnusedFunction]
        path = request.url.path
        if not instance.claimed() and not _path_in(path, UNCLAIMED_PATHS):
            if path.startswith("/api/"):
                return api_errors.answer(409, "not_set_up")
            return RedirectResponse("/setup", status_code=303)
        return await call_next(request)

    app.middleware("http")(security_middleware)

    if runtime is not None:

        @app.middleware("http")
        async def lan_gate(request: Request, call_next: CallNext) -> Response:  # pyright: ignore[reportUnusedFunction]
            client = request.client.host if request.client else None
            if not runtime.client_allowed(client):
                return forbidden(request)
            return await call_next(request)

    @app.middleware("http")
    async def read_only(request: Request, call_next: CallNext) -> Response:  # pyright: ignore[reportUnusedFunction]
        """A computer without the write lease changes no shared data (SHR-004.b)."""
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and not _path_in(request.url.path, READER_PATHS)
            and instance.claimed()
            and instance.unlocked
            and instance.cloud.connected()
            and not instance.holds_lease()
        ):
            return api_errors.answer(423, "read_only")
        return await call_next(request)

    app.mount("/api", api.build(web))
    if runtime is not None:
        runtime_routes.routes(app, runtime)
    calendar_feed.routes(app, web)
    app_routes.routes(app, web, context.built)
    return app
