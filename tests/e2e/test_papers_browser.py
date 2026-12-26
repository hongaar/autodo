"""Papers in a real browser with the synthetic world (ARC-022, change redesign-papers). Needs the
built frontend: `npm run build` in frontend/."""

from __future__ import annotations

import pytest
from playwright.sync_api import Browser, expect

from tests.e2e.test_app import WIDE, App, app, log_in, new_context

__all__ = ["app"]


@pytest.mark.slow
@pytest.mark.spec("ARC-022.a")
def test_into_a_folder_and_back(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/papers")
    expect(page.get_by_role("heading", name="Papers", level=1)).to_be_visible()
    page.locator('[data-folder="bills"]').click()
    page.locator('[data-folder="bills/energy"]').click()
    expect(page.get_by_role("heading", name="Energy", level=1)).to_be_visible()
    back = page.locator("[data-back]")
    expect(back).to_contain_text("Bills")
    page.get_by_role("button", name="Eneco, bill for November").click()
    opened = page.get_by_role("region", name="Eneco, bill for November")
    expect(opened.get_by_role("group", name="The paper, in short")).to_be_visible()
    expect(opened.locator("[data-where]")).to_have_count(0)
    opened.get_by_role("button", name="What happened").click()
    expect(opened.locator("[data-where]")).to_contain_text("Household, Bills, Energy")
    opened.get_by_role("button", name="Close").click()
    expect(opened).to_have_count(0)
    back.click()
    expect(page.get_by_role("heading", name="Bills", level=1)).to_be_visible()
    expect(page.locator('[data-folder="bills/health"]')).to_be_visible()
    context.close()
