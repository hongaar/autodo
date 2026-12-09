"""Settings in the new app, one happy path through the three views against the real store
(settings-store, push.md: one happy-path test per screen). Synthetic world only."""

from __future__ import annotations

import re

from playwright.sync_api import Browser, expect

from tests.e2e.test_next_app import WIDE, App, app, log_in, new_context

__all__ = ["app"]


def test_the_three_views_share_one_store(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/next/settings")
    motion = page.get_by_role("radiogroup", name="Things move when they change")
    motion.get_by_role("radio", name="off").click()
    expect(motion.get_by_role("radio", name="off")).to_have_attribute("aria-checked", "true")

    page.get_by_role("radio", name="All settings").click()
    page.get_by_role("searchbox", name="Search settings").fill("minutes")
    field = page.get_by_role("textbox", name="How often I look for new mail")
    field.fill("30")
    field.press("Enter")
    expect(page.locator('[data-row="mail.check_minutes"]')).to_contain_text("Changed")

    page.get_by_role("link", name="Edit as text").click()
    text = page.get_by_role("textbox", name="Settings as text")
    expect(text).to_have_value(re.compile(r"mail\.check_minutes = 30"))
    assert "look.motion = off" in text.input_value()
    text.fill(text.input_value().replace("mail.check_minutes = 30", "mail.check_minutes = 20"))
    expect(
        page.get_by_text("One setting changes. Nothing is applied until you save.")
    ).to_be_visible()
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_text("Saved. One setting changed.")).to_be_visible()
    context.close()
