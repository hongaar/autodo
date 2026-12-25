"""How the page moves between screens (UIX-033, UIX-034): sheets on a pile, ink, the back of the
page, and rows that become their sheet. Needs the built frontend: `npm run build` in frontend/ (the
gate builds it)."""

from __future__ import annotations

from typing import Any

import pytest
from playwright.sync_api import Browser, FloatRect, Page, expect

from tests.e2e.test_app import PHONE, SETTLED, WIDE, App, app, log_in, new_context

__all__ = ["app"]

# Notes every move of the whole page with what it animates, and every sheet that grows or shrinks
# with the box it starts from. `slow` stretches the page's moves, so a test can act during one.
WATCH = """(slow) => {
window.moves = [];
window.grown = [];
const start = document.startViewTransition.bind(document);
document.startViewTransition = (update) => {
  const move = start(update);
  move.ready.then(() => requestAnimationFrame(() => {
    const running = document.getAnimations().filter(a => a.effect?.pseudoElement);
    if (slow > 1) running.forEach(a => a.updatePlaybackRate(1 / slow));
    const { move: kind, dir } = document.documentElement.dataset;
    window.moves.push({ kind, dir, parts: running.map(a => a.effect.pseudoElement).sort() });
  })).catch(() => {});
  return move;
};
new MutationObserver((changes) => {
  for (const change of changes) for (const node of change.addedNodes)
    if (node.dataset?.grow) {
      const [from, to] = node.getAnimations()[0].effect.getKeyframes();
      const box = (f) => ['left', 'top', 'width', 'height'].map(k => Math.round(parseFloat(f[k])));
      window.grown.push({ way: node.dataset.grow, from: box(from), to: box(to) });
    }
}).observe(document.documentElement, { childList: true });
}"""

NEW, OLD = "::view-transition-new", "::view-transition-old"


def watched(page: Page, slow: int = 1) -> None:
    page.wait_for_function(SETTLED)
    page.evaluate(WATCH, slow)


def moves(page: Page, count: int) -> list[dict[str, Any]]:
    page.wait_for_function("(n) => window.moves.length >= n", arg=count)
    page.wait_for_function("() => document.documentElement.dataset.move === undefined")
    found: list[dict[str, Any]] = page.evaluate("() => window.moves")
    return found


def box_of(found: FloatRect | None) -> list[int]:
    assert found is not None
    return [round(found[k]) for k in ("x", "y", "width", "height")]


@pytest.mark.spec("UIX-033.a")
@pytest.mark.parametrize("viewport", [WIDE, PHONE], ids=["wide", "phone"])
def test_another_place_is_a_sheet_on_the_pile(
    app: App, browser: Browser, viewport: dict[str, int]
) -> None:
    context = new_context(browser, viewport=viewport)
    page = log_in(context, app.url)
    watched(page)
    field = box_of(page.locator("[data-find-field]").bounding_box())
    page.get_by_role("link", name="Mail", exact=True).click()
    expect(page.get_by_role("heading", name="Mail", exact=True)).to_be_visible()
    [on] = moves(page, 1)
    assert (on["kind"], on["dir"]) == ("place", "on")
    # Both pages move; the menu and the find field have no animation at all.
    assert on["parts"] == [f"{NEW}(page)", f"{OLD}(page)"]
    assert box_of(page.locator("[data-find-field]").bounding_box()) == field
    page.go_back()
    expect(page.locator("[data-screen=today]")).to_be_visible()
    [_, off] = moves(page, 2)
    assert (off["kind"], off["dir"]) == ("place", "off")
    assert off["parts"] == on["parts"]
    context.close()


@pytest.mark.spec("UIX-033.b")
def test_another_area_spreads_like_ink(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url)
    watched(page)
    page.get_by_role("button", name="Area").click()
    page.get_by_role("menuitemradio", name="Business").click()
    [found] = moves(page, 1)
    assert found["kind"] == "area"
    assert found["parts"] == [f"{NEW}(root)"]
    expect(page.locator("html")).to_have_attribute("data-stock", "sky")
    context.close()


@pytest.mark.spec("UIX-033.c")
def test_the_back_office_is_the_back_of_the_page(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url)
    watched(page)
    page.get_by_role("button", name="Your menu").click()
    page.get_by_role("menuitem", name="Back office").click()
    expect(page.locator("[data-office]")).to_be_visible()
    moves(page, 1)
    page.get_by_role("link", name="Back to Today").click()
    expect(page.locator("[data-screen=today]")).to_be_visible()
    found = moves(page, 2)
    assert [(m["kind"], m["dir"]) for m in found] == [("office", "on"), ("office", "off")]
    assert all(m["parts"] == [f"{NEW}(root)", f"{OLD}(root)"] for m in found)
    context.close()


@pytest.mark.spec("UIX-034.a")
@pytest.mark.parametrize("viewport", [WIDE, PHONE], ids=["wide", "phone"])
@pytest.mark.parametrize("large", [False, True], ids=["normal", "large-text"])
def test_a_row_becomes_its_sheet(
    app: App, browser: Browser, viewport: dict[str, int], large: bool
) -> None:
    context = new_context(browser, viewport=viewport)
    page = log_in(context, app.url, "/mail")
    if large:
        page.evaluate("() => { document.documentElement.dataset.text = 'large'; }")
    link = page.locator("[data-mail-row]").nth(1)
    expect(link).to_be_visible()
    watched(page)
    link.scroll_into_view_if_needed()
    row = link.locator("xpath=ancestor::article")
    start = box_of(row.bounding_box())
    link.click()
    opened = page.locator("[data-opened]")
    expect(opened).to_be_visible()
    page.wait_for_function(SETTLED)
    expect(page.locator("[data-grow]")).to_have_count(0)
    end = box_of(opened.bounding_box())
    page.keyboard.press("Escape")
    expect(opened).to_have_count(0)
    expect(page.locator("[data-grow]")).to_have_count(0)
    expect(link).to_be_focused()
    out, back = page.evaluate("() => window.grown")
    assert (out["way"], back["way"]) == ("out", "back")
    assert out["from"] == start
    assert out["to"] == end
    # Going back runs the same way in reverse: it ends where the row is.
    assert back["from"] == start
    context.close()


@pytest.mark.spec("UIX-033.d")
def test_a_press_during_a_move_counts(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url)
    watched(page, slow=20)
    papers = page.get_by_role("link", name="Papers", exact=True).bounding_box()
    assert papers is not None
    page.get_by_role("link", name="Mail", exact=True).click()
    page.wait_for_function("() => window.moves.length === 1")
    assert page.locator("html").get_attribute("data-move") == "place"
    page.mouse.click(papers["x"] + 20, papers["y"] + 20)
    page.wait_for_url("**/papers")
    expect(page.get_by_role("heading", name="Papers", exact=True)).to_be_visible()
    context.close()
