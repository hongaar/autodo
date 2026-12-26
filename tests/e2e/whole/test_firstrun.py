"""The whole app: setup, First run and the first report, on a fresh instance."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pytest
from playwright.sync_api import Browser, BrowserContext, BrowserType, Page, expect

from autodo.adapters.web.app import HERE, create_web_app
from autodo.adapters.web.server import build_server
from tests.e2e.test_app import WIDE, new_context
from tests.fixtures.instance import PASSWORD, Clock, new_instance
from tests.fixtures.ports import serving
from tests.fixtures.site import Site, make_site


@dataclasses.dataclass
class Fresh:
    url: str
    site: Site
    browser: Browser
    contexts: list[BrowserContext]
    hosts: set[str] = dataclasses.field(default_factory=set[str])
    """Every host a browser of this test asked for something."""

    def new_page(self) -> Page:
        context = new_context(self.browser, viewport=WIDE)
        context.on("request", lambda r: self.hosts.add(urlparse(r.url).netloc))
        self.contexts.append(context)
        return context.new_page()

    def set_up(self) -> Page:
        """Set up the instance as ``alex`` and land on First run's hello."""
        page = self.new_page()
        page.goto(f"{self.url}/")
        page.wait_for_url("**/setup")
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
        page.wait_for_url("**/firstrun")
        return page

    def log_in(self, user: str = "alex") -> Page:
        """Log in as ``user`` in a new browser, and wait until the login page is gone."""
        page = self.new_page()
        page.goto(f"{self.url}/")
        page.get_by_label("Login name").fill(user)
        page.get_by_label("Password").fill(PASSWORD)
        page.get_by_role("button", name="Log in").click()
        page.wait_for_url(lambda found: "/login" not in found)
        return page


@pytest.fixture
def fresh(tmp_path: Path, browser: Browser) -> Iterator[Fresh]:
    if not (HERE / "built" / "index.html").is_file():
        pytest.fail("the app is not built: run `npm run build` in frontend/")
    clock = Clock()
    instance = new_instance(tmp_path / "state", clock)
    site = make_site(instance, clock, built=HERE / "built")
    context = site.context()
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
    page.wait_for_url("**/firstrun")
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
    expect(page.get_by_role("link", name="Open Today")).to_have_attribute("href", "/")
    page.get_by_role("button", name="Connect a mailbox first").click()
    expect(page.get_by_role("heading", name="Which mail shall I read?")).to_be_visible()

    # Done: alex and a user added later land on Today.
    instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    for user in ("alex", "sam"):
        page = fresh.log_in(user)
        page.wait_for_url("**/")
        assert page.request.get(f"{fresh.url}/api/firstrun").json()["done"]

    # The answers are the settings the rest of the app shows.
    page = fresh.log_in()
    expect(page.get_by_role("button", name="Your menu")).to_contain_text("Alex")
    page.goto(f"{fresh.url}/settings")
    trust = page.get_by_role("radiogroup", name="How much I do on my own")
    expect(trust.get_by_role("radio", name="I act when I am sure")).to_be_checked()


@pytest.mark.spec("CFG-023.a")
def test_a_name_is_needed_and_only_the_name(fresh: Fresh) -> None:
    page = fresh.set_up()
    page.get_by_role("button", name="Start").click()
    page.get_by_role("button", name="Next").click(force=True)
    expect(page.get_by_label("Your name")).to_be_visible()
    expect(page.get_by_role("radio", name="Nederlands")).to_have_count(0)
    page.get_by_label("Your name").fill("Alex")
    expect(page.locator("[data-greeting]")).to_have_text("Hello, Alex.")
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_role("heading", name="Which mail shall I read?")).to_be_visible()
    assert fresh.site.instance.setting_store.get("alex", "you.name") == "Alex"


@pytest.mark.spec("WEB-005.a", "WEB-005.b")
def test_the_browser_can_install_autodo(
    fresh: Fresh,
    browser_type: BrowserType,
    browser_type_launch_args: dict[str, Any],
    tmp_path: Path,
) -> None:
    fresh.set_up()
    # A profile on disk: Chromium never offers to install from a private window.
    context = browser_type.launch_persistent_context(
        tmp_path / "profile", ignore_https_errors=True, **browser_type_launch_args
    )
    try:
        page = context.new_page()
        page.goto(f"{fresh.url}/")
        page.wait_for_url("**/login?**")
        cdp = context.new_cdp_session(page)

        def install_errors() -> list[object]:
            page.wait_for_load_state("networkidle")
            return cdp.send("Page.getInstallabilityErrors")["installabilityErrors"]

        assert install_errors() == []
        page.get_by_label("Login name").fill("alex")
        page.get_by_label("Password").fill(PASSWORD)
        page.get_by_role("button", name="Log in").click()
        page.wait_for_url(lambda found: urlparse(found).path != "/login")
        assert install_errors() == []
        assert not cdp.send("Page.getAppManifest").get("errors")
        registered = "navigator.serviceWorker.getRegistrations().then(found => found.length)"
        assert page.evaluate(registered) == 0
    finally:
        context.close()


@pytest.mark.spec("WEB-003.b")
def test_nothing_is_loaded_from_elsewhere(fresh: Fresh) -> None:
    page = fresh.set_up()
    expect(page.get_by_role("button", name="Start")).to_be_visible()
    page = fresh.log_in()
    for at in ("/", "/mail", "/papers", "/money", "/find", "/office"):
        page.goto(f"{fresh.url}{at}")
        page.wait_for_load_state("networkidle")
    for section in ("may", "know", "connections", "privacy", "installation", "logbook"):
        page.goto(f"{fresh.url}/office/{section}")
        page.wait_for_load_state("networkidle")
    page.goto(f"{fresh.url}/profile")
    page.wait_for_load_state("networkidle")
    assert fresh.hosts == {urlparse(fresh.url).netloc}
