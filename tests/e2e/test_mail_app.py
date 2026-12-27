"""The Mail screen in a real browser, on the synthetic world (redesign-mail, MTR-024).

Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Browser, expect

from tests.e2e.test_app import PHONE, WIDE, App, app, log_in, new_context  # noqa: F401


@pytest.mark.spec("MTR-024.a")
@pytest.mark.parametrize("viewport", [PHONE, WIDE], ids=["phone", "wide"])
def test_reading_and_putting_away(app: App, browser: Browser, viewport: dict[str, int]) -> None:  # noqa: F811
    context = new_context(browser, viewport=viewport)
    page = log_in(context, app.url, "/mail")
    state = page.locator("[data-mail-state]")
    expect(state).to_have_text(re.compile(r"4 mails need you\. 2 are for reading"))
    expect(page.get_by_text("On Today", exact=True)).to_have_count(3)
    page.get_by_role("radio", name=re.compile("For reading")).click()
    page.get_by_text(re.compile("The museum trip is on 17 December")).click()
    opened = page.get_by_role("region", name="Weekly letter, group 5")
    expect(opened.get_by_role("link", name="Answer in your mail app")).to_have_attribute(
        "href", re.compile(r"^mailto:.*subject=Re%3A%20Weekly")
    )
    opened.get_by_role("button", name="Put it away").click()
    expect(page.get_by_role("status")).to_contain_text("De Regenboog: Weekly letter, group 5.")
    expect(page.get_by_role("button", name="Undo")).to_be_visible()
    expect(state).to_have_text(re.compile(r"1 is for reading"))
    expect(page.get_by_text(re.compile("The museum trip"))).to_have_count(0)
    page.get_by_role("radio", name=re.compile("Put away")).click()
    expect(page.get_by_text(re.compile("The museum trip"))).to_be_visible()
    context.close()


@pytest.mark.spec("MTR-048.a")
@pytest.mark.parametrize("viewport", [PHONE, WIDE], ids=["phone", "wide"])
def test_putting_away_from_the_card(app: App, browser: Browser, viewport: dict[str, int]) -> None:  # noqa: F811
    context = new_context(browser, viewport=viewport)
    page = log_in(context, app.url, "/mail")
    page.get_by_role("radio", name=re.compile("For reading")).click()
    row = page.get_by_role("listitem").filter(has_text="The museum trip is on 17 December")
    button = row.get_by_role("button", name="Put it away")
    # The words of the card and its caret keep clear of the button.
    box = button.bounding_box()
    text = row.get_by_text(re.compile("The museum trip")).bounding_box()
    assert box is not None and text is not None
    assert box["y"] >= text["y"] + text["height"]
    button.click()
    expect(page.get_by_role("status")).to_contain_text("De Regenboog: Weekly letter, group 5.")
    expect(row).to_have_count(0)
    expect(page.locator("[data-opened]")).to_have_count(0)
    expect(page.locator("[data-row-away]")).to_have_count(1)
    page.get_by_role("button", name="Undo").click()
    expect(row).to_be_visible()
    context.close()


@pytest.mark.spec("MTR-042.b")
def test_putting_all_away(app: App, browser: Browser) -> None:  # noqa: F811
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/mail")
    page.get_by_role("radio", name=re.compile("For reading")).click()
    state = page.locator("[data-mail-state]")
    expect(state).to_have_text(re.compile(r"2 are for reading"))
    page.get_by_role("button", name="Put all 2 away").click()
    expect(page.get_by_role("status")).to_contain_text("2 mails for reading put away.")
    expect(state).to_have_text(re.compile(r"Nothing is waiting to be read\."))
    expect(page.get_by_text(re.compile("The museum trip"))).to_have_count(0)
    page.get_by_role("button", name="Undo").click()
    expect(state).to_have_text(re.compile(r"2 are for reading"))
    expect(page.get_by_text(re.compile("The museum trip"))).to_be_visible()
    context.close()


@pytest.mark.spec("UIX-036.a")
def test_putting_a_mail_right_is_in_improve_this(app: App, browser: Browser) -> None:  # noqa: F811
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/mail")
    page.get_by_role("radio", name=re.compile("For reading")).click()
    page.get_by_text(re.compile("The museum trip is on 17 December")).click()
    opened = page.get_by_role("region", name="Weekly letter, group 5")
    move = opened.get_by_role("button", name="Move to another area")
    story = opened.get_by_role("region", name="What happened")
    story.get_by_role("button", name="What happened").click()
    expect(story.locator("[data-mail-where]")).to_be_visible()
    expect(move).to_have_count(0)
    improve = opened.get_by_role("region", name="Improve this")
    improve.get_by_role("button", name="Improve this").click()
    link = improve.get_by_role("button", name="Move to another area")
    expect(link).to_have_css("cursor", "pointer")
    link.hover()
    expect(link).to_have_css("opacity", "0.8")
    expect(story.get_by_role("button", name="Move to another area")).to_have_count(0)


@pytest.mark.spec("ACT-018.a")
def test_what_happened_on_a_mail(app: App, browser: Browser) -> None:  # noqa: F811
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/mail")
    page.get_by_role("radio", name=re.compile("For reading")).click()
    page.get_by_text(re.compile("The museum trip is on 17 December")).click()
    opened = page.get_by_role("region", name="Weekly letter, group 5")
    opened.get_by_role("button", name="Put it away").click()
    expect(opened).to_have_count(0)  # its sheet shows the same words as its row
    page.get_by_role("radio", name=re.compile("Put away")).click()
    page.get_by_text(re.compile("The museum trip is on 17 December")).click()
    story = opened.get_by_role("region", name="What happened")
    expect(story).to_be_visible()
    expect(story.locator("[data-step], [data-mail-where]")).to_have_count(0)
    story.get_by_role("button", name="What happened").click()
    expect(story.locator("[data-mail-where]")).to_be_visible()
    steps = story.locator("[data-step]")
    expect(steps.last).to_contain_text("took it in from your mailbox")
    expect(story.locator('[data-code="triaged"]')).to_contain_text("put it in For reading.")
    expect(steps.first).to_contain_text("You put it away.")
    context.close()
