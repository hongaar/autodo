"""The Back office in a real browser, on the synthetic world: one happy path (redesign push,
platform/settings-ui CFG-007 to CFG-013). Needs the built frontend."""

from __future__ import annotations

from playwright.sync_api import Browser, expect

from tests.e2e.test_next_app import PHONE, App, app, log_in, new_context  # noqa: F401 - fixture

SECTIONS = [
    "What I did",
    "What I may do",
    "What I know",
    "Connections",
    "Privacy",
    "This computer",
    "Settings",
]


def test_through_the_back_office(app: App, browser: Browser) -> None:  # noqa: F811
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url, "/next/office")
    menu = page.get_by_role("navigation", name="Sections")
    for name in SECTIONS:
        expect(menu.get_by_role("link", name=name)).to_be_visible()
    expect(page.get_by_role("navigation", name="Places")).to_have_count(0)

    menu.get_by_role("link", name="What I know").click()
    page.get_by_label("What should I remember?").fill("The bins go out on Tuesday")
    page.keyboard.press("Enter")
    page.get_by_role("radiogroup", name="Which area is it for?").get_by_role(
        "radio", name="Household"
    ).click()
    row = page.locator("[data-row]").filter(has_text="The bins go out on Tuesday")
    expect(row.get_by_text("Remembered")).to_be_visible()
    row.get_by_role("button", name="Forget this").click()
    expect(row.get_by_text("Forgotten")).to_be_visible()

    page.get_by_role("link", name="Back office").click()
    page.get_by_role("navigation", name="Sections").get_by_role(
        "link", name="This computer"
    ).click()
    expect(page.get_by_role("heading", name="How I am doing")).to_be_visible()

    page.get_by_role("link", name="Back office").click()
    page.get_by_role("navigation", name="Sections").get_by_role("link", name="Connections").click()
    page.get_by_role("button", name="Add a mailbox").click()
    expect(page.get_by_role("radio", name="Gmail")).to_be_visible()
    context.close()
