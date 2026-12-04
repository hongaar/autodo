"""A model, the defaults and a task's own mode in a browser (CON-001.a, LLM-002.b, LLM-007.c)."""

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
from autodo.core.llm.router import Answered
from autodo.instance import Instance
from tests.e2e.conftest import _free_port  # pyright: ignore[reportPrivateUsage]
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.llm import SUMMARY, summary
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]


@pytest.fixture
def llm_live(tmp_path: Path) -> Iterator[tuple[str, Site, FakeFactory]]:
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


@pytest.mark.spec("CON-001.a", "LLM-002.b", "LLM-007.c")
def test_add_a_model_and_change_a_policy(
    llm_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, fakes = llm_live
    fakes.model("cloud-large", summary("from the large model"))
    page = context.new_page()
    page.goto(f"{url}/login")
    page.get_by_label("User name").fill("alex")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    site.instance.llm.registry.register(SUMMARY)

    page.get_by_role("link", name="Settings").click()
    page.get_by_role("link", name="AI models").click()
    form = page.locator("form[action='/connections']")
    form.get_by_label("Another compatible service").check()
    form.get_by_role("textbox", name="Address of the service", exact=True).fill(
        "https://llm.example.com/v1"
    )
    form.get_by_label("Name", exact=True).fill("cloud-large")
    form.get_by_label("Model", exact=True).fill("large-1")
    form.get_by_label("Speed and cost").select_option("cloud_large")
    form.get_by_label("Key", exact=True).fill("sk-test-browser-0000")
    form.locator("[data-testid=advanced] > summary").click()
    form.get_by_label("Price per million tokens sent (USD)").fill("3")
    form.get_by_label("Price per million tokens received (USD)").fill("15")
    form.get_by_role("button", name="Add AI model").click()
    row = page.locator('li[data-connection="cloud-large"]')
    expect(row).to_contain_text("llm.example.com")
    expect(row).to_contain_text("portable")
    expect(page.locator("body")).not_to_contain_text("sk-test-browser-0000")

    page.get_by_role("link", name="Assistant", exact=True).click()
    page.get_by_role("link", name="Privacy and cost").first.click()
    defaults = page.get_by_test_id("defaults-form")
    if_not_hidden = defaults.locator("[data-show-if=profile]")
    expect(if_not_hidden).to_be_visible()
    defaults.get_by_role("radio", name="Don't hide names").check()
    expect(if_not_hidden).to_be_hidden()
    defaults.locator("[data-testid=advanced] > summary").first.click()
    defaults.get_by_label("Which cloud AI to start with").select_option("cloud_large")
    defaults.get_by_role("button", name="Save defaults").click()
    expect(page.locator("body")).to_contain_text("Saved the defaults.")
    expect(page.get_by_test_id("defaults-form").locator("[data-show-if=profile]")).to_be_hidden()

    page.get_by_test_id("advanced").filter(has_text="All AI tasks").locator("> summary").click()
    page.locator('section[data-workload="test.summary"] details.task > summary').click()
    form = page.locator('section[data-workload="test.summary"] form.policy-form')
    own = form.locator("[data-own]")
    expect(own).to_be_hidden()
    form.get_by_label("Use defaults").uncheck()
    expect(own).to_be_visible()
    form.get_by_role("radio", name="Cloud AI Best answers").check()
    form.get_by_role("button", name="Save").click()
    expect(page.locator('section[data-workload="test.summary"] .policy')).to_contain_text(
        "Cloud AI"
    )
    outcome = site.instance.llm.gateway.call(
        "test.summary", {"subject": "s", "body": "b"}, "user:alex"
    )
    assert isinstance(outcome, Answered)
    assert outcome.connection == "cloud-large"
    page.get_by_role("link", name="Sent to AI services", exact=True).click()
    expect(page.locator('tr[data-connection="cloud-large"]')).to_contain_text("test.summary")
