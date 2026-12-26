"""axe on every screen of the app, both themes, phone and wide (redesign-base: UIX-023.c).
Needs the built frontend: `npm run build` in frontend/ (the gate builds it). Synthetic only."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from playwright.sync_api import Browser, Page, ViewportSize, expect

from tests.e2e.test_app import PHONE, WIDE, App, app, log_in, new_context, serious  # noqa: F401
from tests.e2e.test_firstrun_browser import fresh  # noqa: F401 - fixture
from tests.fixtures.site import Site

VIEWS: dict[str, ViewportSize] = {"phone": PHONE, "wide": WIDE}  # type: ignore[dict-item]


def first(selector: str) -> Callable[[Page], None]:
    return lambda page: page.locator(selector).first.click()


def card(page: Page) -> None:
    found = page.locator("[data-card]").first.get_attribute("data-card")
    page.goto(page.url.rstrip("/") + f"/card/{found}")
    expect(page.locator("[data-opened]")).to_be_visible()


def menu(page: Page) -> None:
    page.get_by_role("button", name="Your menu").click()
    expect(page.get_by_role("menu")).to_be_visible()


# Every screen, and the opened state of each list: (address, what to do there first).
SCREENS: list[tuple[str, Callable[[Page], None] | None]] = [
    ("/", None),
    ("/", card),
    ("/", menu),
    ("/mail", None),
    ("/mail", first("[data-mail-row]")),
    ("/papers", None),
    ("/papers", first("[data-paper]")),
    ("/money", None),
    ("/money", first("[data-payment]")),
    ("/find", None),
    ("/receipt", None),
    ("/office", None),
    *[
        (f"/office/{s}", None)
        for s in (
            "may",
            "know",
            "connections",
            "areas",
            "region",
            "privacy",
            "installation",
            "logbook",
        )
    ],
    ("/profile", None),
    ("/settings", None),
    ("/settings/text", None),
]


def settled(page: Page) -> None:
    """Wait until no animation runs: a sheet or menu still fading in has no colours for axe yet.

    The waiting mark loops on purpose until its page is there, so it does not count.
    """
    page.wait_for_function(
        "() => document.getAnimations()"
        ".filter(a => a.effect?.getTiming().iterations !== Infinity)"
        ".every(a => a.playState !== 'running')"
    )


def scan(page: Page, url: str) -> list[str]:
    problems: list[str] = []
    for at, then in SCREENS:
        page.goto(f"{url}{at}")
        page.wait_for_load_state("networkidle")
        if then is not None:
            then(page)
            page.wait_for_load_state("networkidle")
        settled(page)
        name = at + (f" ({getattr(then, '__name__', 'opened')})" if then else "")
        problems += [f"{name}: {p}" for p in serious(page)]
    return problems


@pytest.mark.spec("UIX-023.c", "UIX-006.c")
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("view", ["phone", "wide"])
def test_every_screen_passes_the_accessibility_check(
    app: App,  # noqa: F811
    browser: Browser,
    scheme: str,
    view: str,
) -> None:
    context = new_context(browser, viewport=VIEWS[view], color_scheme=scheme)
    page = context.new_page()
    page.goto(f"{app.url}/")
    expect(page.get_by_label("Login name")).to_be_visible()
    problems = [f"login: {p}" for p in serious(page)]
    page.close()
    page = log_in(context, app.url)
    problems += scan(page, app.url)
    context.close()
    assert problems == []


@pytest.mark.spec("UIX-023.c")
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_setting_up_passes_the_accessibility_check(
    fresh: tuple[str, Site],  # noqa: F811
    browser: Browser,
    scheme: str,
) -> None:
    url, _make_site = fresh
    problems: list[str] = []
    for viewport in VIEWS.values():
        context = new_context(browser, viewport=viewport, color_scheme=scheme)
        page = context.new_page()
        page.goto(f"{url}/")
        page.wait_for_url("**/setup")
        expect(page.get_by_label("Setup code")).to_be_visible()
        problems += serious(page)
        context.close()
    assert problems == []
