"""A Dutch instance in a real browser: Dutch everywhere, no English left, quick jump in both
languages, and the accessibility check and design rules in Dutch (LNG-001.b, LNG-002.b, LNG-005.a,
LNG-006)."""

from __future__ import annotations

import re
from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, expect

from autodo.adapters.web.texts import TEXTS
from tests.e2e.test_design_rules import AUDIT
from tests.e2e.test_ui_browser import new_context, serious, ui_live  # noqa: F401
from tests.fixtures.instance import PASSWORD
from tests.fixtures.ui_pages import Ids, inventory
from tests.integration.web.conftest import Site


@pytest.fixture
def dutch_live(ui_live: tuple[str, Site, Ids]) -> Iterator[tuple[str, Site, Ids]]:  # noqa: F811
    url, site, ids = ui_live
    site.instance.set_language("alex", "nl")
    yield url, site, ids


def log_in_nl(context: BrowserContext, url: str, name: str = "alex") -> Page:
    page = context.new_page()
    page.goto(f"{url}/login")
    page.locator("input[name=username]").fill(name)
    page.locator("input[name=password]").fill(PASSWORD)
    page.get_by_role("button", name="Inloggen").click()
    expect(page.locator("html")).to_have_attribute("lang", "nl")
    expect(page.locator("main h1, main h2").first).to_be_visible()
    page.wait_for_load_state("load")
    return page


@pytest.mark.spec("LNG-001.b")
def test_a_dutch_instance_is_dutch_everywhere(
    dutch_live: tuple[str, Site, Ids], browser: Browser
) -> None:
    url, _, _ = dutch_live
    context = new_context(browser)
    login = context.new_page()
    login.goto(f"{url}/login")
    expect(login.locator("html")).to_have_attribute("lang", "nl")
    expect(login.get_by_role("button", name="Inloggen")).to_be_visible()
    page = log_in_nl(context, url)
    for path in ("/", "/todos", "/settings"):
        page.goto(url + path)
        expect(page.locator("html")).to_have_attribute("lang", "nl")
    sidebar = page.locator("nav, aside").filter(has_text="Instellingen").first
    for word in ("Overzicht", "Taken", "Instellingen"):
        expect(sidebar.get_by_role("link", name=word, exact=True).first).to_be_attached()
    context.close()


# Collects the visible text nodes outside Technical details, with every other disclosure open.
VISIBLE_TEXT = r"""
() => {
  document.querySelectorAll("details:not(.tech)").forEach((d) => { d.open = true; });
  const out = [];
  const main = document.body;
  const walk = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const el = walk.currentNode.parentElement;
    if (!el || el.closest("details.tech, .tech-body, code, pre, script, style, [data-user-text]"))
      continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    const t = walk.currentNode.textContent.replace(/\s+/g, " ").trim();
    if (t) out.push(t);
  }
  ["title", "aria-label", "placeholder"].forEach((a) =>
    document.querySelectorAll("[" + a + "]").forEach((el) => {
      if (!el.closest("details.tech")) out.push(el.getAttribute(a).trim());
    }));
  return out;
}
"""

FIELD = re.compile(r"\{\w*\}")


def _english_only() -> set[str]:
    """English texts of keys whose Dutch differs, without fields: these must not show on a Dutch
    page."""
    found: set[str] = set()
    for english, dutch in TEXTS.values():
        if english == dutch or FIELD.search(english) or len(english) < 3:
            continue
        found.add(english.strip())
    # A word that is the same as some Dutch text (e.g. "Mail") is not English-only.
    return found - {dutch.strip() for _, dutch in TEXTS.values()}


@pytest.mark.spec("LNG-002.b")
def test_no_english_on_a_dutch_page(dutch_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = dutch_live
    english = _english_only()
    context = new_context(browser)
    page = log_in_nl(context, url)
    leftovers: list[str] = []
    for path in inventory(ids):
        page.goto(url + path)
        for shown in page.evaluate(VISIBLE_TEXT):
            if shown in english:
                leftovers.append(f"{path}: {shown!r}")
    context.close()
    assert not leftovers, "\n".join(sorted(set(leftovers)))


@pytest.mark.spec("LNG-005.a")
def test_jumping_in_dutch(dutch_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, _ = dutch_live
    context = new_context(browser)
    page = log_in_nl(context, url)
    for word in ("donker", "dark"):
        page.goto(url + "/")
        page.wait_for_load_state("load")
        page.keyboard.press("Control+k")
        box = page.locator("#jump-input")
        expect(box).to_be_focused()
        box.fill(word)
        expect(page.locator("#jump-results [role=option]").first).to_be_visible()
        page.keyboard.press("Enter")
        expect(page).to_have_url(re.compile(rf"^{re.escape(url)}/account(#theme)?$"))
        expect(page.locator("#theme")).to_be_in_viewport()
        expect(page.locator("h1").first).to_contain_text("Je account")
    context.close()


@pytest.mark.spec("LNG-006.a")
def test_accessibility_in_dutch(dutch_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = dutch_live
    problems: list[str] = []
    for scheme in ("light", "dark"):
        context = new_context(browser, color_scheme=scheme)
        page = context.new_page()
        for path in ("/login", "/recovery"):
            page.goto(f"{url}{path}")
            problems += [f"{scheme} {path}: {p}" for p in serious(page)]
        page = log_in_nl(context, url)
        for path in inventory(ids):
            page.goto(f"{url}{path}")
            problems += [f"{scheme} {path}: {p}" for p in serious(page)]
        context.close()
    assert problems == []


# Controls whose text does not fit, and a page wider than the window.
OVERFLOW = r"""
() => {
  const broken = [];
  const root = document.scrollingElement || document.documentElement;
  if (root.scrollWidth > window.innerWidth + 1)
    broken.push("page scrolls sideways: " + root.scrollWidth + "px > " + window.innerWidth + "px");
  document.querySelectorAll(".btn, .tab, .badge, .chip").forEach((el) => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0 || el.closest("details:not([open]), dialog:not([open])"))
      return;
    if (el.scrollWidth > el.clientWidth + 1)
      broken.push("text overflows: " + el.tagName.toLowerCase() + " \"" +
        el.textContent.trim().slice(0, 40) + "\"");
  });
  return broken;
}
"""


@pytest.mark.spec("LNG-006.b")
def test_design_rules_in_dutch(dutch_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = dutch_live
    broken: list[str] = []
    for width in (1280, 390):
        for scheme in ("light", "dark"):
            context = new_context(
                browser, color_scheme=scheme, viewport={"width": width, "height": 860}
            )
            page = log_in_nl(context, url)
            for path in inventory(ids):
                page.goto(url + path)
                found = page.evaluate(OVERFLOW)
                if width == 1280:
                    found += page.evaluate(AUDIT)
                broken += [f"{width} {scheme} {path}: {b}" for b in found]
            context.close()
    assert not broken, "\n".join(sorted(set(broken)))
