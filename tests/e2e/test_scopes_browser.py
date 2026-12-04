"""Creating a scope, drafting its charter in the interview and adding a fact, in a real browser.

SCP-001.a, SCP-008.a.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import BrowserContext, expect

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.web.app import create_web_app
from autodo.adapters.web.server import build_server
from autodo.instance import Instance
from tests.e2e.conftest import _free_port  # pyright: ignore[reportPrivateUsage]
from tests.fixtures.instance import PASSWORD, claim
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]

DRAFT = "Example BV is a Dutch BV with quarterly BTW. Alex Example is its director."


@pytest.fixture
def scopes_live(tmp_path: Path) -> Iterator[tuple[str, Site, FakeFactory]]:
    fakes = FakeFactory()
    claimed = claim(tmp_path / "state", llm_factory=fakes)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    site = _site(instance, claimed.clock, claimed.recovery_key)
    files = site.tls.files
    port = _free_port()
    server = build_server(
        create_web_app(site.context()),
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
        yield f"https://127.0.0.1:{port}", site, fakes
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        instance.close()


@pytest.mark.spec("SCP-001.a", "SCP-008.a")
def test_create_a_scope_draft_its_charter_and_add_a_fact(
    scopes_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, fakes = scopes_live
    fakes.model("local-a", {"charter": DRAFT, "confidence": 0.9})
    page = context.new_page()
    page.goto(f"{url}/login")
    page.get_by_label("User name").fill("alex")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    site.instance.llm.add_connection(
        "alex",
        "local-a",
        "openai_compatible",
        "http://host.containers.internal:11434/v1",
        "m",
        "local",
        "",
        "",
        "",
    )

    page.get_by_role("link", name="Areas", exact=True).click()
    page.get_by_label("Name", exact=True).fill("Example BV")
    page.get_by_role("button", name="Create area").click()
    expect(page.locator("h1")).to_have_text("Example BV")
    page.get_by_role("link", name="Answer four questions").click()
    page.get_by_label("What is its legal or household form").fill("Dutch BV, quarterly BTW")
    page.get_by_label("Who is involved").fill("Alex Example, director")
    page.get_by_role("button", name="Draft the description").click()
    charter = page.locator('[data-testid=charter] textarea[name="text"]')
    expect(charter).to_have_value(DRAFT)
    page.get_by_role("button", name="Save description").click()
    expect(page.locator("[data-testid=charter-versions] [data-version]")).to_have_count(1)

    page.get_by_role("link", name="What it knows").click()
    page.get_by_label("New fact").fill("The accountant is Example Accountants")
    page.get_by_role("button", name="Add fact").click()
    expect(page.locator("[data-kind=fact] [data-testid=item-text]")).to_contain_text(
        "The accountant is Example Accountants"
    )

    page.get_by_role("link", name="Areas", exact=True).first.click()
    expect(page.locator('li[data-scope="Example BV"]')).to_be_visible()
