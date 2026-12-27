"""How the page moves between screens (UIX-033, UIX-034) and how soon a screen is there (UIX-035).
Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import base64
import re
from typing import Any

import pytest
from playwright.sync_api import Browser, FloatRect, Page, expect

from tests.e2e.test_app import PHONE, SETTLED, WIDE, App, app, log_in, new_context

__all__ = ["app"]

# One black pixel.
PICTURE = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNgAAAAAgABSK+kcQAAAABJRU5ErkJggg=="
)

# Notes every move of the page with the parts it animates, and every sheet that grows or shrinks
# with its place at the start and at the end. `slow` stretches the page's moves, so a test can act
# during one.
WATCH = """(slow) => {
window.moves = [];
window.grown = [];
const root = document.documentElement;
const name = (el) => ['page', 'app', 'picture', 'ink'].filter(n => el.hasAttribute(`data-${n}`))[0]
  ?? (el.hasAttribute('data-sheet-edge') ? 'edge' : el.outerHTML.slice(0, 80));
new MutationObserver(() => {
  const { moving, dir } = root.dataset;
  if (!moving) return;
  const running = document.getAnimations()
    .filter(a => (a.animationName ?? a.id).startsWith('move-'));
  if (slow > 1) running.forEach(a => a.updatePlaybackRate(1 / slow));
  const parts = running.map(a => (a.effect.target.closest('[data-picture]') ? 'old ' : 'new ')
    + name(a.effect.target));
  window.moves.push({ kind: moving, dir, parts: [...new Set(parts)].sort() });
}).observe(root, { attributeFilter: ['data-moving'] });
const box = (el) => {
  const r = el.getBoundingClientRect();
  return [r.x, r.y, r.width, r.height].map(Math.round);
};
new MutationObserver((changes) => {
  for (const { target } of changes) {
    if (!target.dataset.growing) continue;
    const [frame] = target.getAnimations();
    const from = box(target);
    frame.currentTime = frame.effect.getTiming().duration - 0.01;
    const to = box(target);
    frame.currentTime = 0;
    window.grown.push({ way: target.dataset.growing, from, to });
  }
}).observe(document.body, { subtree: true, attributeFilter: ['data-growing'] });
}"""


def moving(app: App, browser: Browser, viewport: dict[str, int], at: str = "/") -> Page:
    context = new_context(browser, viewport=viewport, reduced_motion="no-preference")
    page = log_in(context, app.url, at)
    # The first answer about the user brings the area switch and puts the stored text size back.
    expect(page.locator("[data-area-switch] button").first).to_be_visible()
    return page


def watched(page: Page, slow: int = 1) -> None:
    page.wait_for_function(SETTLED)
    page.evaluate(WATCH, slow)


def moves(page: Page, count: int) -> list[dict[str, Any]]:
    """The moves so far, once there are ``count`` and the page is still: nothing is left of them."""
    page.wait_for_function("(n) => window.moves.length >= n", arg=count)
    page.wait_for_function("() => document.documentElement.dataset.moving === undefined")
    expect(page.locator("[data-picture], [data-ink]")).to_have_count(0)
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
    page = moving(app, browser, viewport)
    watched(page)
    field = box_of(page.locator("[data-find-field]").bounding_box())
    page.get_by_role("link", name="Mail", exact=True).click()
    [on] = moves(page, 1)
    expect(page.get_by_role("heading", name="Mail", exact=True)).to_be_visible()
    assert (on["kind"], on["dir"]) == ("place", "on")
    # Only the two pages and the new one's edge move: the menu and the find field do not.
    assert on["parts"] == ["new edge", "new page", "old page"]
    assert box_of(page.locator("[data-find-field]").bounding_box()) == field
    page.go_back()
    expect(page.locator("[data-screen=today]")).to_be_visible()
    [_, off] = moves(page, 2)
    assert (off["kind"], off["dir"]) == ("place", "off")
    assert off["parts"] == ["new page", "old page"]
    page.context.close()


@pytest.mark.spec("UIX-033.b")
def test_another_area_spreads_like_ink(app: App, browser: Browser) -> None:
    page = moving(app, browser, WIDE)
    watched(page)
    page.locator("[data-area-switch] button").click()
    page.get_by_role("menuitemradio", name="Business").click()
    [found] = moves(page, 1)
    assert found["kind"] == "area"
    # The old page and the ink give way from the area switch; the new page simply lies under them.
    assert found["parts"] == ["new ink", "old picture"]
    expect(page.locator("html")).to_have_attribute("data-stock", "sky")
    page.context.close()


@pytest.mark.spec("UIX-033.c")
def test_the_back_office_is_the_back_of_the_page(app: App, browser: Browser) -> None:
    page = moving(app, browser, WIDE)
    watched(page)
    page.get_by_role("button", name="Your menu").click()
    page.get_by_role("menuitem", name="Back office").click()
    expect(page.locator("[data-office]")).to_be_visible()
    moves(page, 1)
    page.get_by_role("link", name="Back to Today").click()
    expect(page.locator("[data-screen=today]")).to_be_visible()
    found = moves(page, 2)
    assert [(m["kind"], m["dir"]) for m in found] == [("office", "on"), ("office", "off")]
    assert all(m["parts"] == ["new app", "old picture"] for m in found)
    page.context.close()


@pytest.mark.spec("UIX-033.d")
def test_a_press_during_a_move_counts(app: App, browser: Browser) -> None:
    page = moving(app, browser, WIDE)
    watched(page, slow=20)
    page.get_by_role("link", name="Mail", exact=True).click()
    page.wait_for_function("() => window.moves.length === 1")
    assert page.locator("html").get_attribute("data-moving") == "place"
    page.get_by_role("link", name="Papers", exact=True).click()
    page.wait_for_url("**/papers")
    # The move that was running has ended: there is one picture, of the page it was on its way to.
    page.wait_for_function("() => window.moves.length === 2")
    expect(page.locator("[data-picture] h1")).to_have_text("Mail")
    expect(page.get_by_role("heading", name="Papers", exact=True)).to_be_visible()
    page.context.close()


@pytest.mark.spec("UIX-034.a", "UIX-034.b")
@pytest.mark.parametrize("viewport", [WIDE, PHONE], ids=["wide", "phone"])
@pytest.mark.parametrize("large", [False, True], ids=["normal", "large-text"])
@pytest.mark.parametrize("closed_by", ["key", "back"])
def test_a_row_becomes_its_sheet(
    app: App, browser: Browser, viewport: dict[str, int], large: bool, closed_by: str
) -> None:
    page = moving(app, browser, viewport, "/mail")
    if large:
        page.evaluate("() => { document.documentElement.dataset.text = 'large'; }")
    link = page.locator("[data-mail-row]").nth(1)
    expect(link).to_be_visible()
    watched(page)
    link.scroll_into_view_if_needed()
    start = box_of(link.locator("xpath=ancestor::article").bounding_box())
    link.click()
    opened = page.locator("section[aria-labelledby=opened-title]:not([inert] *)")
    expect(opened).to_be_visible()
    page.wait_for_function(SETTLED)
    expect(page.locator("[data-growing]")).to_have_count(0)
    end = box_of(opened.bounding_box())
    if closed_by == "key":
        page.keyboard.press("Escape")
    else:
        page.go_back()
    expect(opened).to_have_count(0)
    expect(page.locator("[data-growing], [data-picture]")).to_have_count(0)
    expect(link).to_be_focused()
    out, back = page.evaluate("() => window.grown")
    near = pytest.approx
    assert (out["way"], back["way"]) == ("out", "back")
    assert (out["from"], out["to"]) == (near(start, abs=1), near(end, abs=1))
    # It goes back the same way: from its own place to the row.
    assert (back["from"], back["to"]) == (near(end, abs=1), near(start, abs=1))
    page.context.close()


@pytest.mark.spec("UIX-034.a")
@pytest.mark.parametrize("closed_by", ["use", "key"])
def test_a_sheet_with_a_chosen_file_goes_back(app: App, browser: Browser, closed_by: str) -> None:
    page = moving(app, browser, WIDE)
    broken: list[str] = []
    page.on("pageerror", lambda error: broken.append(str(error)))
    page.get_by_role("button", name="Your menu").click()
    page.get_by_role("menuitem", name="Your profile").click()
    page.get_by_role("button", name=re.compile("(Add a|Change the) picture")).click()
    sheet = page.locator("[data-profile-sheet=picture]:not([inert] *)")
    sheet.locator("input[type=file]").set_input_files(
        {"name": "me.png", "mimeType": "image/png", "buffer": PICTURE}
    )
    page.wait_for_function(SETTLED)
    # The still copy of the sheet has the chosen file too, so its name stays while the sheet closes.
    page.evaluate("""() => {
      window.copied = [];
      new MutationObserver(() => {
        for (const field of document.querySelectorAll('[data-picture] input[type=file]'))
          window.copied.push(field.files[0]?.name);
      }).observe(document.body, { childList: true, subtree: true });
    }""")
    if closed_by == "use":
        with page.expect_response(re.compile("/api/office/profile/picture")) as answer:
            sheet.get_by_role("button", name="Use this picture").click()
        assert answer.value.ok
    else:
        page.keyboard.press("Escape")
    expect(sheet).to_have_count(0)
    expect(page.locator("[data-growing], [data-picture]")).to_have_count(0)
    expect(page.locator("[data-profile]")).to_be_visible()
    assert broken == []
    assert set(page.evaluate("() => window.copied")) == {"me.png"}
    page.context.close()


@pytest.mark.spec("UIX-035.a")
def test_a_page_you_come_back_to_is_there_at_once(app: App, browser: Browser) -> None:
    page = log_in(new_context(browser, viewport=WIDE), app.url, "/mail")
    rows = page.locator("[data-mail-row]")
    expect(rows.first).to_be_visible()
    shown = rows.count()
    page.get_by_role("link", name="Today", exact=True).click()
    expect(page.locator("[data-screen=today]")).to_be_visible()
    # From here on the instance does not answer.
    page.route(re.compile("/api/mail"), lambda _route: None)
    with page.expect_request(re.compile("/api/mail")):
        page.get_by_role("link", name="Mail", exact=True).click()
    expect(rows).to_have_count(shown)
    page.context.close()


@pytest.mark.spec("UIX-035.b")
def test_an_old_answer_is_not_shown_after_a_change(app: App, browser: Browser) -> None:
    page = log_in(new_context(browser, viewport=WIDE), app.url, "/mail")
    rows = page.locator("[data-mail-row]")
    expect(rows.first).to_be_visible()
    page.get_by_role("link", name="Today", exact=True).click()
    expect(page.locator("[data-screen=today]")).to_be_visible()
    for area in ("Business", "All areas"):
        page.locator("[data-area-switch] button").first.click()
        with page.expect_response(re.compile("/api/shell/area")):
            page.get_by_role("menuitemradio", name=area).click()
    page.route(re.compile("/api/mail"), lambda _route: None)
    with page.expect_request(re.compile("/api/mail")):
        page.get_by_role("link", name="Mail", exact=True).click()
    expect(page.get_by_role("heading", name="Mail", exact=True)).to_be_visible()
    expect(rows).to_have_count(0)
    page.context.close()
