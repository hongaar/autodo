"""A real HTTPS instance for browser tests: fresh (unclaimed) and served by uvicorn."""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, BrowserContext

from autodo.adapters.web.app import create_web_app
from autodo.adapters.web.server import build_server
from tests.fixtures.ports import serving
from tests.fixtures.site import Site, fresh  # noqa: F401 - re-exported fixture


@dataclass
class Live:
    url: str
    site: Site
    token: str


@pytest.fixture
def live(fresh: Site, tmp_path: Path) -> Iterator[Live]:  # noqa: F811
    token = fresh.setup.issue()
    files = fresh.tls.files
    server = build_server(
        create_web_app(fresh.context()),
        "127.0.0.1",
        0,
        files.server_cert,
        files.server_key,
        quiet=True,
    )
    with serving(server) as port:
        yield Live(f"https://127.0.0.1:{port}", fresh, token)


_close = BrowserContext.close


def _close_quietly(context: BrowserContext, **options: Any) -> None:
    """Close ``context`` without the requests its routes still handle.

    Playwright raises the error of such a request in whatever runs next: another test.
    """
    context.unroute_all(behavior="ignoreErrors")
    for page in context.pages:
        page.unroute_all(behavior="ignoreErrors")
    _close(context, **options)


@pytest.fixture(autouse=True)
def _no_page_outlives_its_test(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    """A page left open goes on asking its server, also after a failed test. So close them all."""
    if "browser" not in request.fixturenames:
        yield
        return
    browser: Browser = request.getfixturevalue("browser")
    monkeypatch.setattr(BrowserContext, "close", _close_quietly)
    yield
    for context in browser.contexts:
        context.close()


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
