"""Screens update in place while they are open (UIX-032), the whole app in a browser."""

from __future__ import annotations

import re
import time

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.whole.conftest import World


def streaming(world: World) -> None:
    """Wait until the page's event stream is open."""
    deadline = time.monotonic() + 10
    while world.instance.notices.listening() == 0:
        assert time.monotonic() < deadline, "the app opened no event stream"
        time.sleep(0.05)


def show_all(page: Page) -> None:
    page.get_by_role("button", name=re.compile(r"^and \d+ more$")).click()


@pytest.mark.spec("UIX-032.a")
def test_a_new_todo_appears_on_today(world: World) -> None:
    page = world.open()
    show_all(page)
    streaming(world)
    page.evaluate(
        "() => new MutationObserver(() => { if (document.querySelector('[data-waiting]'))"
        " window.__waited = true; }).observe(document.body, {subtree: true, childList: true})"
    )
    world.instance.todos.add("alex", world.area("Household"), "Water the synthetic plants")
    world.instance.run_job("deadlines")
    expect(page.get_by_role("heading", name="Water the synthetic plants")).to_be_visible()
    assert page.evaluate("() => window.__waited === true") is False


@pytest.mark.spec("UIX-032.b")
def test_an_open_sheet_stays(world: World) -> None:
    page = world.open()
    streaming(world)
    title = "Sign the daycare renewal"
    page.locator("[data-screen=today] [data-card]").filter(
        has=page.get_by_role("heading", name=title, exact=True)
    ).get_by_role("button", name="How to sign").click()
    opened = page.get_by_role("region", name=title)
    opened.get_by_role("button", name="Change how this works").click()
    field = opened.get_by_role("textbox")
    field.fill("Only for the synthetic school")
    with page.expect_request(
        lambda r: r.method == "GET" and re.search(r"/api/today(\?|$)", r.url) is not None
    ):
        world.instance.todos.add("alex", world.area("Household"), "Feed the synthetic cat")
        world.instance.notices.announce(["today"])
    page.wait_for_load_state("networkidle")
    expect(opened).to_be_visible()
    expect(field).to_have_value("Only for the synthetic school")


@pytest.mark.spec("UIX-032.c")
def test_mail_is_fetched_again_after_a_break(world: World) -> None:
    page = world.open("/mail")
    page.wait_for_load_state("networkidle")
    streaming(world)
    with page.expect_request(
        lambda r: r.method == "GET" and re.search(r"/api/mail\b", r.url) is not None, timeout=15000
    ):
        world.instance.notices.end_all()  # the stream breaks; the browser opens it again
