"""`autodo run` and `autodo healthcheck`: the container instance (spec CTR-002 to CTR-008).

Start-up order: storage checks (CTR-003) → TLS (CTR-004) →
setup token (CTR-008) → scheduler (CTR-006) and HTTPS server in one process (CTR-002).

With ``AUTODO_DEV_RELOAD=1`` (DEV-002) the checks, TLS and the token run in the supervisor, and
uvicorn's reloading worker builds the app through :func:`dev_app`; the scheduler then lives in
the app's lifespan, so each reload gets its own.
"""

from __future__ import annotations

import http.client
import logging
import os
import ssl
import sys
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI

from autodo import running_version
from autodo.adapters import processes
from autodo.adapters.container.layout import ContainerLayout
from autodo.adapters.container.storage import StorageError, check_storage
from autodo.adapters.scheduler import Scheduler
from autodo.adapters.setup_token import SetupToken
from autodo.adapters.state import StatePaths, load_settings, save_settings
from autodo.adapters.tls import TlsFiles, TlsState, ensure_tls
from autodo.adapters.update_note import UpdateNote
from autodo.adapters.web.public_feed import PublicFeedListener
from autodo.core.clients import runtime_client_allowed
from autodo.core.release import newer_state_refusal
from autodo.core.updates import is_wanted
from autodo.instance import Clock, Instance, Options

PORT = 8443
LISTEN = "0.0.0.0"  # noqa: S104 - inside the container; the -p publish and the LAN gate decide reach
GRACEFUL_SHUTDOWN = 3
SCHEDULER_STOP = 6.0
HEALTHCHECK_TIMEOUT = 4.0
EXIT_OK, EXIT_FAILED, EXIT_STORAGE, EXIT_NEWER_STATE = 0, 1, 2, 3
RELOAD_ENV = "AUTODO_DEV_RELOAD"
"""``1`` restarts the server when its Python code changes (the dev stack sets it)."""
PACKAGE_DIR = Path(__file__).parent

log = logging.getLogger("autodo.run")


def _say(message: str) -> None:
    print(message, flush=True)


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class Assembly:
    instance: Instance
    scheduler: Scheduler
    app: FastAPI
    public_feed: PublicFeedListener


def assemble(layout: ContainerLayout, tls: TlsState, clock: Clock, port: int = PORT) -> Assembly:
    """The instance, its scheduler and the web app; nothing is started yet."""
    from autodo.adapters.web.app import RuntimeWeb, WebContext, create_web_app
    from autodo.health import HealthService

    state = layout.state
    instance = Instance(state, clock, Options(update_link=layout.update_link))
    setup = SetupToken(state, clock)

    def run_job(job: str, interrupted: Callable[[], bool]) -> object:
        return instance.run_job(job, interrupted)

    scheduler = Scheduler(
        run_job,
        instance.latest_starts,
        clock,
        terminate=processes.terminate_all,
        ready=instance.ready,
        intervals=instance.job_intervals,
        every_tick=lambda: instance.llm.end_recording(),  # its day is over (LLM-023.b)
    )
    instance.on_unlock(scheduler.wake)
    instance.on_unlock(instance.sharing.start)  # the lease loop (SHR-002, design D5)
    public_feed = PublicFeedListener(instance, app_port=port)
    instance.on_unlock(public_feed.sync)  # the feed-only listener and Tailscale (CAL-005, WEB-006)
    instance.calendar.on_public_change(public_feed.sync)
    gateway = layout.gateway()

    def client_allowed(address: str | None) -> bool:
        settings = load_settings(instance.paths) if not instance.claimed() else instance.settings
        lan = settings.lan if settings is not None else False
        return runtime_client_allowed(address, lan, gateway, layout.runtime)

    health = HealthService(instance)
    context = WebContext(
        instance,
        health=health.run,
        runtime=RuntimeWeb(
            tls=tls.files,
            fingerprint=tls.fingerprint,
            alive=scheduler.alive,
            setup=setup,
            client_allowed=client_allowed,
        ),
    )
    return Assembly(instance, scheduler, create_web_app(context), public_feed)


def _prepare(layout: ContainerLayout, port: int, clock: Clock) -> TlsState | int:
    """Version and storage checks, TLS and the setup token; an exit code when the start stops."""
    paths = StatePaths(layout.state)
    settings = load_settings(paths)
    if settings is not None and (
        refusal := newer_state_refusal(settings.written_by_version, running_version())
    ):
        print(f"autodo: error: {refusal}", file=sys.stderr, flush=True)
        return EXIT_NEWER_STATE
    try:
        check_storage(layout)
    except StorageError as exc:
        print(f"autodo: error: {exc}", file=sys.stderr, flush=True)
        return EXIT_STORAGE
    if settings is not None and settings.written_by_version != running_version():
        settings = replace(settings, written_by_version=running_version())
        save_settings(paths, settings)
    hostnames = list(settings.hostnames) if settings is not None else []
    try:
        tls = ensure_tls(paths.tls, hostnames, clock)
    except OSError as exc:
        name = exc.filename or paths.tls
        print(
            f"autodo: error: cannot set up TLS: {name}: {exc.strerror}",
            file=sys.stderr,
            flush=True,
        )
        return EXIT_FAILED
    _say(f"autodo {running_version()}: dashboard on https://localhost:{port}/")
    _say(f"instance CA fingerprint (SHA-256): {tls.fingerprint}")
    if tls.ca_replaced:
        _say(
            "made a new certificate authority, because a host name is not a local name: "
            "trust the new one on your devices again (see /tls)"
        )
    if tls.server_issued:
        _say("issued a new server certificate for: " + ", ".join(("localhost", *hostnames)))
    setup = SetupToken(layout.state, clock)
    claimed = settings is not None and Instance(layout.state, clock).claimed()
    if claimed:
        setup.clear()
    else:
        _say(f"setup token: {setup.issue()}")
        _say(f"open https://localhost:{port}/setup and enter it to set up this instance")
    lan = settings.lan if settings is not None else False
    _say("LAN access is " + ("on" if lan else "off (only this computer can connect)"))
    return tls


def _configure_logging() -> None:
    """autodo's own lines at INFO on stdout, vault material masked (VLT-004.b)."""
    logging.basicConfig(
        level=logging.INFO, stream=sys.stdout, format="%(levelname)s %(name)s: %(message)s"
    )
    from autodo.cli import install_log_masking

    install_log_masking()


def run(layout: ContainerLayout, port: int = PORT, clock: Clock = utc_now) -> int:
    """Start the instance and block until it is told to stop (CTR-002)."""
    _configure_logging()
    prepared = _prepare(layout, port, clock)
    if isinstance(prepared, int):
        return prepared
    tls = prepared
    if os.environ.get(RELOAD_ENV) == "1":
        return _run_reloading(tls.files, port)

    from autodo.adapters.web.server import build_server

    assembly = assemble(layout, tls, clock, port)
    server = build_server(
        assembly.app,
        LISTEN,
        port,
        tls.files.server_cert,
        tls.files.server_key,
        graceful_shutdown=GRACEFUL_SHUTDOWN,
        container=True,
    )
    assembly.scheduler.start()
    assembly.public_feed.reconnect()  # on the tailnet, someone away from home can unlock it
    try:
        server.run()
    finally:
        if not assembly.scheduler.stop(SCHEDULER_STOP):
            log.warning("a job was still running at shutdown")
        assembly.public_feed.stop()
        assembly.instance.sharing.stop()  # a holder publishes and releases first (SHR-003)
        assembly.instance.close()
    _say("autodo stopped")
    return EXIT_OK


def _run_reloading(files: TlsFiles, port: int) -> int:
    """Serve with uvicorn's reloader on the package source (DEV-002.a)."""
    import uvicorn

    _say("dev reload on: the server restarts when the source changes, and the vault locks again")
    uvicorn.run(
        "autodo.runtime:dev_app",
        factory=True,
        host=LISTEN,
        port=port,
        reload=True,
        reload_dirs=[str(PACKAGE_DIR)],
        ssl_certfile=str(files.server_cert),
        ssl_keyfile=str(files.server_key),
        proxy_headers=False,
        server_header=False,
        forwarded_allow_ips="",
        timeout_graceful_shutdown=GRACEFUL_SHUTDOWN,
    )
    _say("autodo stopped")
    return EXIT_OK


def dev_app() -> FastAPI:
    """The app for a reloading worker: built from the environment, scheduler in its lifespan."""
    _configure_logging()
    layout = ContainerLayout.from_env()
    tls = ensure_tls(StatePaths(layout.state).tls, _hostnames(layout.state), utc_now)
    assembly = assemble(layout, tls, utc_now)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        assembly.scheduler.start()
        try:
            yield
        finally:
            assembly.scheduler.stop(SCHEDULER_STOP)
            assembly.instance.sharing.stop()
            assembly.instance.close()

    assembly.app.router.lifespan_context = lifespan
    return assembly.app


def _hostnames(state: Path) -> list[str]:
    settings = load_settings(StatePaths(state))
    return list(settings.hostnames) if settings is not None else []


def update_wanted(layout: ContainerLayout, went_back: str | None, clock: Clock = utc_now) -> int:
    """For the host's task (CTR-011): exit 0 when an update is wanted. It works while locked, and
    says nothing about which version or how (constitution P1)."""
    note = UpdateNote(StatePaths(layout.state))
    if went_back is not None:
        note.went_back(went_back)
        print("noted")
        return EXIT_OK
    if is_wanted(note.asked(clock()), running_version()):
        print("an update is wanted")
        return EXIT_OK
    print("no update is wanted")
    return EXIT_FAILED


def healthcheck(layout: ContainerLayout, port: int = PORT) -> int:
    """Exit 0 only when ``/healthz`` answers 200 over the instance's own CA (CTR-007.c)."""
    files = TlsFiles(layout.state / "tls")
    try:
        context = ssl.create_default_context(cafile=str(files.ca_cert))
        conn = http.client.HTTPSConnection(
            "127.0.0.1", port, timeout=HEALTHCHECK_TIMEOUT, context=context
        )
        try:
            conn.request("GET", "/healthz")
            status = conn.getresponse().status
        finally:
            conn.close()
    except (OSError, ssl.SSLError, http.client.HTTPException) as exc:
        print(f"unhealthy: {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_FAILED
    if status != 200:
        print(f"unhealthy: /healthz answered {status}", file=sys.stderr)
        return EXIT_FAILED
    print("healthy")
    return EXIT_OK
