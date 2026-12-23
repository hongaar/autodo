"""The receipt in a real browser over the synthetic world (ACT-013). Needs the built frontend:
`npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Browser, expect

from tests.e2e.test_app import WIDE, App, log_in, new_context
from tests.e2e.test_app import app as app


@pytest.mark.spec("ACT-013.a")
def test_put_back_from_the_receipt(app: App, browser: Browser) -> None:
    page = log_in(new_context(browser, viewport=WIDE), app.url, "/receipt")
    counts = page.locator("[data-receipt-counts]")
    expect(counts).to_contain_text("1 paper")
    papers = page.get_by_role("radio", name="Papers")
    papers.click()
    expect(papers).to_contain_text("1")
    line = page.locator("[data-line]").filter(has_text="Put De Regenboog, trip form away.")
    line.get_by_role("button", name="Put it back").click()
    expect(line).to_have_attribute("data-put-back", "true")
    expect(line.get_by_text("Put back", exact=True)).to_be_visible()
    expect(papers).to_contain_text("0")
    expect(counts).to_contain_text("0 papers")
    line.get_by_role("button", name="Undo").click()
    expect(line).not_to_have_attribute("data-put-back", "true")
    expect(papers).to_contain_text("1")
    page.get_by_role("main").get_by_role("link", name="Today").click()
    expect(page).to_have_url(re.compile(r"/?$"))
