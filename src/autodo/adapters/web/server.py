"""Run the dashboard over HTTPS with Uvicorn (spec WEB-001, design decision 7)."""

from __future__ import annotations

import contextlib
import signal
import ssl
import threading
from collections.abc import Generator
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any

import uvicorn
from uvicorn.config import LOGGING_CONFIG


class ContainerServer(uvicorn.Server):
    """Stops on ``SIGTERM``/``SIGINT`` like uvicorn, but doesn't re-raise the signal afterwards.

    `autodo run` is PID 1's only child under tini, and must exit 0 after a clean stop
    (CTR-002.b) so its own shutdown work runs.
    """

    def capture_signals(self) -> AbstractContextManager[None]:  # pyright: ignore[reportIncompatibleMethodOverride]
        return _quiet_signals(self)


@contextlib.contextmanager
def _quiet_signals(server: uvicorn.Server) -> Generator[None]:
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    handled = (signal.SIGINT, signal.SIGTERM)
    original = {sig: signal.signal(sig, server.handle_exit) for sig in handled}
    try:
        yield
    finally:
        for sig, handler in original.items():
            signal.signal(sig, handler)


class MissingCertificateError(Exception):
    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(f"cannot serve without TLS: {path} is missing or unreadable (WEB-001.a)")


def build_server(
    app: Any,
    host: str,
    port: int,
    cert: Path,
    key: Path,
    *,
    quiet: bool = False,
    graceful_shutdown: int | None = None,
    container: bool = False,
) -> uvicorn.Server:
    for path in (cert, key):
        if not path.is_file():
            raise MissingCertificateError(path)
    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        ssl_certfile=str(cert),
        ssl_keyfile=str(key),
        proxy_headers=False,
        server_header=False,
        forwarded_allow_ips="",
        log_level="warning" if quiet else "info",
        access_log=not quiet,
        log_config=None if quiet else LOGGING_CONFIG,
        timeout_graceful_shutdown=graceful_shutdown,
    )
    config.load()
    if isinstance(config.ssl, ssl.SSLContext):
        config.ssl.minimum_version = ssl.TLSVersion.TLSv1_2
    return ContainerServer(config) if container else uvicorn.Server(config)
