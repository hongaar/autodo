"""Setting up a fresh instance in a real browser, and what pages load (CFG-001.a, WEB-003.b)."""

from __future__ import annotations

from urllib.parse import urlsplit

import pytest
from playwright.sync_api import BrowserContext, Page, expect

from tests.e2e.conftest import Live
from tests.fixtures.instance import PASSWORD


def _wizard(live: Live, page: Page) -> None:
    page.goto(f"{live.url}/")
    expect(page).to_have_url(f"{live.url}/setup")
    page.get_by_label("Setup token").fill(live.token)
    page.get_by_role("button", name="Continue").click()
    page.get_by_label("Name of this instance").fill("alex-laptop")
    expect(page.get_by_role("button", name="Use existing data from cloud storage")).to_be_visible()
    page.get_by_role("button", name="Start fresh").click()
    page.get_by_label("User name").fill("alex")
    page.get_by_label("Password (at least 12 characters)").fill(PASSWORD)
    page.get_by_label("Password again").fill(PASSWORD)
    page.get_by_role("button", name="Continue").click()
    last = page.locator("[data-testid=key-group]").last.inner_text()
    page.get_by_label("Last group of the recovery key").fill(last)
    page.get_by_role("button", name="I have saved the recovery sheet").click()
    expect(page).to_have_url(f"{live.url}/welcome/cloud")


def _skip_cloud(page: Page) -> None:
    page.get_by_label("I understand that without cloud storage").check()
    page.get_by_role("button", name="Skip for now").click()


@pytest.mark.spec("CFG-001.a", "CTR-008.c")
def test_a_fresh_instance_is_set_up_in_the_browser(live: Live, context: BrowserContext) -> None:
    page = context.new_page()
    _wizard(live, page)
    page.get_by_role("button", name="Connect Google Drive").click()
    expect(page.locator("[data-testid=signin-code]")).to_have_text("ABCD-EFGH")
    # the page checks again, then the updates step, with Keep on preselected
    expect(page).to_have_url(f"{live.url}/welcome/updates", timeout=15000)
    assert live.site.instance.cloud.connected()
    expect(page.get_by_label("Keep on")).to_be_checked()
    page.get_by_role("button", name="Continue").click()
    expect(page).to_have_url(f"{live.url}/")
    assert live.site.instance.release_check.enabled()
    expect(page.locator("[data-testid=user-name]")).to_have_text("alex")
    expect(page.locator("h1")).to_have_text("Hello, alex")
    instance = live.site.instance
    assert instance.claimed() and [u.name for u in instance.users()] == ["alex"]
    response = page.goto(f"{live.url}/setup")
    assert response is not None and response.status == 404


@pytest.mark.spec("WEB-003.b")
def test_nothing_is_loaded_from_elsewhere(live: Live, context: BrowserContext) -> None:
    origin = urlsplit(live.url).netloc
    requested: list[str] = []
    page = context.new_page()
    page.on("request", lambda request: requested.append(request.url))
    _wizard(live, page)
    _skip_cloud(page)
    for path in ("/", "/settings", "/users", "/audit", "/health"):
        page.goto(f"{live.url}{path}")
        expect(page.locator("[data-testid=user-name]")).to_have_text("alex")
    assert requested
    foreign = [u for u in requested if urlsplit(u).netloc != origin]
    assert foreign == []


@pytest.mark.spec("CTR-004.c")
def test_trust_page_in_the_browser(live: Live, context: BrowserContext) -> None:
    page = context.new_page()
    page.goto(f"{live.url}/setup")
    page.get_by_role("link", name="Trust this instance").click()
    expect(page).to_have_url(f"{live.url}/tls")
    expect(page.locator("[data-testid=fingerprint]")).to_contain_text("SHA-256")
    with page.expect_download() as download:
        page.get_by_role("link", name="autodo-ca.pem").click()
    assert download.value.suggested_filename == "autodo-ca.pem"
