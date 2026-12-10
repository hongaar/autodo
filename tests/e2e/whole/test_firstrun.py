"""The whole app: setup, First run and the first report, on a fresh instance."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, expect

from autodo.adapters.web.app import HERE, create_web_app
from autodo.adapters.web.server import build_server
from tests.e2e.test_next_app import WIDE, new_context
from tests.fixtures.instance import PASSWORD, Clock, new_instance
from tests.fixtures.ports import serving
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]


@dataclasses.dataclass
class Fresh:
    url: str
    site: Site
    browser: Browser
    contexts: list[BrowserContext]

    def new_page(self) -> Page:
        context = new_context(self.browser, viewport=WIDE)
        self.contexts.append(context)
        return context.new_page()

    def set_up(self) -> Page:
        """Set up the instance as ``alex`` and land on First run's hello."""
        page = self.new_page()
        page.goto(f"{self.url}/next/")
        page.wait_for_url("**/next/setup")
        page.get_by_label("Setup code").fill(self.site.setup.issue())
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
        return page

    def log_in(self, user: str = "alex") -> Page:
        """Log in as ``user`` in a new browser, and wait until the login page is gone."""
        page = self.new_page()
        page.goto(f"{self.url}/next/")
        page.get_by_label("Login name").fill(user)
        page.get_by_label("Password").fill(PASSWORD)
        page.get_by_role("button", name="Log in").click()
        page.wait_for_url(lambda found: "/login" not in found)
        return page


@pytest.fixture
def fresh(tmp_path: Path, browser: Browser) -> Iterator[Fresh]:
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
    contexts: list[BrowserContext] = []
    try:
        with serving(server) as port:
            yield Fresh(f"https://127.0.0.1:{port}", site, browser, contexts)
            for made in contexts:
                made.close()
    finally:
        instance.close()


def not_now(page: Page, question: str) -> None:
    expect(page.get_by_role("heading", name=question)).to_be_visible()
    page.get_by_role("button", name="Not now").click()


@pytest.mark.spec(
    "CFG-022.a", "CFG-022.b", "CFG-024.b", "CFG-027.a", "CFG-028.b", "CFG-029.b"
)  # fmt: skip
def test_first_run_from_hello_to_today(fresh: Fresh) -> None:
    instance = fresh.site.instance
    page = fresh.set_up()
    page.get_by_role("button", name="Start").click()
    page.get_by_label("Your name").fill("Alex")
    page.get_by_role("button", name="Next").click()
    not_now(page, "Which mail shall I read?")
    assert instance.mail.connections() == []
    expect(page.get_by_text("skipped")).to_be_visible()

    # Halfway: a new login opens First run at the next question, with the name kept.
    page = fresh.log_in()
    page.wait_for_url("**/next/firstrun")
    not_now(page, "Which AI shall I use?")
    assert instance.setting_store.get("alex", "you.name") == "Alex"
    not_now(page, "Where shall I keep a backup?")
    not_now(page, "Where shall I keep your papers?")

    expect(page.get_by_role("heading", name="How much shall I do on my own?")).to_be_visible()
    expect(page.get_by_role("radio", name="I act when I am sure")).to_be_checked()
    page.get_by_role("button", name="Next").click()
    assert instance.assistant.trust().value == "when_sure"
    expect(page.get_by_role("heading", name="Shall I look for new versions?")).to_be_visible()
    page.get_by_role("radio", name="Turn off").click()
    page.get_by_role("button", name="Next").click()
    assert not instance.release_check.enabled()

    expect(page.get_by_role("heading", name="Foggy, Alex.")).to_be_visible(timeout=10_000)
    page.get_by_role("button", name="Connect a mailbox first").click()
    expect(page.get_by_role("heading", name="Which mail shall I read?")).to_be_visible()

    # Done: alex and a user added later land on Today.
    instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    for user in ("alex", "sam"):
        page = fresh.log_in(user)
        page.wait_for_url("**/next/")
        assert page.request.get(f"{fresh.url}/api/firstrun").json()["done"]

    # The answers are the settings the rest of the app shows.
    page = fresh.log_in()
    expect(page.get_by_role("button", name="Your menu")).to_contain_text("Alex")
    page.goto(f"{fresh.url}/next/settings")
    trust = page.get_by_role("radiogroup", name="How much I do on my own")
    expect(trust.get_by_role("radio", name="I act when I am sure")).to_be_checked()


@pytest.mark.spec("CFG-023.a")
def test_a_name_is_needed_and_the_language_follows(fresh: Fresh) -> None:
    page = fresh.set_up()
    page.get_by_role("button", name="Start").click()
    page.get_by_role("button", name="Next").click(force=True)
    expect(page.get_by_label("Your name")).to_be_visible()
    page.get_by_label("Your name").fill("Alex")
    page.get_by_role("radio", name="Nederlands").click()
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_role("heading", name="Welke mail zal ik lezen?")).to_be_visible()
    assert fresh.site.instance.setting_store.get("alex", "you.language") == "nl"
