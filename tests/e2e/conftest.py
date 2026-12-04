"""A real HTTPS instance for browser tests: fresh (unclaimed) and served by uvicorn."""

from __future__ import annotations

import os
import socket
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from playwright.sync_api import Browser, BrowserContext

from autodo.adapters.web.app import create_web_app
from autodo.adapters.web.server import build_server
from tests.integration.web.conftest import Site, fresh  # noqa: F401 - re-exported fixture


@dataclass
class Live:
    url: str
    site: Site
    token: str


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def live(fresh: Site, tmp_path: Path) -> Iterator[Live]:  # noqa: F811
    token = fresh.setup.issue()
    files = fresh.tls.files
    port = _free_port()
    server = build_server(
        create_web_app(fresh.context()),
        "127.0.0.1",
        port,
        files.server_cert,
        files.server_key,
        quiet=True,
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("the dashboard did not start")
        time.sleep(0.02)
    try:
        yield Live(f"https://127.0.0.1:{port}", fresh, token)
    finally:
        server.should_exit = True
        thread.join(timeout=10)


CHROMIUM_ENV = "AUTODO_PLAYWRIGHT_CHROMIUM"


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict[str, object]) -> dict[str, object]:
    """Use another Chromium build when the pinned one isn't installed (design D11 risks).

    Set ``AUTODO_PLAYWRIGHT_CHROMIUM`` to its executable; the dev container doesn't need it.
    """
    executable = os.environ.get(CHROMIUM_ENV)
    if executable:
        return {**browser_type_launch_args, "executable_path": executable}
    return browser_type_launch_args


@pytest.fixture
def context(browser: Browser) -> Iterator[BrowserContext]:
    ctx = browser.new_context(ignore_https_errors=True)
    yield ctx
    ctx.close()
