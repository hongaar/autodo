"""First run in a real browser: from the setup code to the first report (first-run, happy path).
Needs the built frontend: `npm run build` in frontend/ (the gate builds it). Synthetic only."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, ViewportSize, expect

from autodo.adapters.web.app import HERE, create_web_app
from autodo.adapters.web.server import build_server
from tests.fixtures.instance import PASSWORD, Clock, new_instance
from tests.fixtures.ports import serving
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]

WIDE: ViewportSize = {"width": 1280, "height": 800}


@pytest.fixture
def fresh(tmp_path: Path) -> Iterator[tuple[str, Site]]:
    if not (HERE / "next" / "index.html").is_file():
        pytest.fail("the new app is not built: run `npm run build` in frontend/")
    clock = Clock()
    instance = new_instance(tmp_path / "state", clock)
    site = _site(instance, clock)
    context = dataclasses.replace(site.context(), next_ui=True)
    files = site.tls.files
    server = build_server(
        create_web_app(context), "127.0.0.1", 0, files.server_cert, files.server_key, quiet=True
    )
    try:
        with serving(server) as port:
            yield f"https://127.0.0.1:{port}", site
    finally:
        instance.close()


@pytest.mark.slow
@pytest.mark.spec("CFG-020.a", "CFG-029.b")
def test_from_the_setup_code_to_the_first_report(
    fresh: tuple[str, Site], browser: Browser, tmp_path: Path
) -> None:
    url, site = fresh
    context = browser.new_context(ignore_https_errors=True, viewport=WIDE)
    page = context.new_page()
    page.goto(f"{url}/next/")
    page.wait_for_url("**/next/setup")
    page.get_by_label("Setup code").fill(site.setup.issue())
    page.get_by_role("button", name="Go on").click()
    page.get_by_role("radio", name="Start fresh").click()
    page.get_by_label("Name of this computer").fill("alex-laptop")
    page.get_by_role("button", name="Go on").click()
    page.get_by_label("Login name").fill("alex")
    page.get_by_label("Password", exact=True).fill(PASSWORD)
    page.get_by_label("The password again").fill(PASSWORD)
    page.get_by_role("button", name="Go on").click()
    last = page.locator("[data-group]").last.get_attribute("data-group")
    assert last
    page.get_by_label("Type the last group").fill(last)
    page.get_by_role("button", name="I have it").click()
    page.wait_for_url("**/next/firstrun")
    expect(page.get_by_role("heading", name="Hello. I am autodo.")).to_be_visible()
    page.get_by_role("button", name="Start").click()
    page.get_by_label("Your name").fill("Alex")
    page.get_by_role("button", name="Next").click()
    for question in (
        "Which mail shall I read?",
        "Which AI shall I use?",
        "Where shall I keep a backup?",
        "Where shall I keep your papers?",
    ):
        expect(page.get_by_role("heading", name=question)).to_be_visible()
        page.get_by_role("button", name="Not now").click()
    expect(page.get_by_role("heading", name="How much shall I do on my own?")).to_be_visible()
    page.get_by_role("button", name="Next").click()
    page.get_by_role("radio", name="Turn off").click()
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_role("heading", name="Foggy, Alex.")).to_be_visible(timeout=10_000)
    page.screenshot(path=str(tmp_path / "firstrun-report-wide.png"))
    assert [a.name for a in site.instance.scopes.areas()] == ["Household"]
    assert not site.instance.release_check.enabled()
    context.close()
