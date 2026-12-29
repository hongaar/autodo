"""Today in a real browser against the synthetic world (redesign-today): the one happy
path. Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Browser, expect

from tests.e2e.test_app import WIDE, App, log_in, new_context
from tests.e2e.test_app import app as app  # the fixture, used by name


@pytest.mark.spec("BRF-006.a")
def test_today_is_where_the_app_opens(app: App, browser: Browser) -> None:
    page = log_in(new_context(browser, viewport=WIDE), app.url)
    today = page.locator("[data-screen=today]")
    expect(today.get_by_role("heading", level=1)).to_have_text(re.compile(r"\.$"))
    expect(today.get_by_text("The outlook")).to_be_visible()
    expect(today.get_by_role("heading", name="Put away")).to_be_visible()
    page.get_by_role("button", name=re.compile(r"^and \d+ more$")).click()
    page.get_by_role("button", name="Business", exact=True).click()
    expect(page.get_by_role("status").filter(has_text="Business.")).to_be_visible()
    page.get_by_role("button", name="The dentist bill is due today", exact=True).click()
    opened = page.get_by_role("region", name="The dentist bill is due today")
    expect(opened.get_by_role("button", name="Copy: Account")).to_be_visible()
    opened.get_by_role("button", name="I've paid it").click()
    paid = page.get_by_role("status").filter(has_text="Paid")
    expect(paid).to_be_visible()
    expect(page.get_by_role("heading", name="The dentist bill is due today")).to_have_count(0)
    paid.get_by_role("button", name="Undo").click()
    expect(page.get_by_role("heading", name="The dentist bill is due today")).to_be_visible()
