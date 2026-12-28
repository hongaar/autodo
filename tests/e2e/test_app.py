"""The app in a real browser, served by the instance with the synthetic world (redesign-base:
UIX-022 to UIX-029). Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Browser, BrowserContext, Page, Route, expect

from autodo.adapters.web.app import HERE, create_web_app
from autodo.adapters.web.server import build_server
from tests.fixtures.instance import PASSWORD
from tests.fixtures.ports import serving
from tests.fixtures.site import make_site
from tools.world import seeded

BLOCKING = {"serious", "critical"}
PHONE = {"width": 390, "height": 844}
WIDE = {"width": 1280, "height": 800}
# Every animation that ends has ended; the waiting mark loops on purpose until its page is there.
SETTLED = (
    "() => document.getAnimations()"
    ".filter(a => a.effect?.getTiming().iterations !== Infinity)"
    ".every(a => a.playState !== 'running')"
)


@dataclasses.dataclass
class App:
    url: str
    site: object


@pytest.fixture
def app(tmp_path: Path) -> Iterator[App]:
    if not (HERE / "built" / "index.html").is_file():
        pytest.fail("the app is not built: run `npm run build` in frontend/")
    claimed = seeded(tmp_path / "state")
    site = make_site(claimed.instance, claimed.clock, built=HERE / "built")
    context = site.context()
    files = site.tls.files
    server = build_server(
        create_web_app(context), "127.0.0.1", 0, files.server_cert, files.server_key, quiet=True
    )
    try:
        with serving(server) as port:
            yield App(f"https://127.0.0.1:{port}", site)
    finally:
        claimed.instance.close()


def new_context(browser: Browser, **options: object) -> BrowserContext:
    """A browser that keeps the page still, unless a test is about how things move: while they do, a
    picture of what was there lies beside what is there now."""
    options.setdefault("reduced_motion", "reduce")
    return browser.new_context(ignore_https_errors=True, **options)  # type: ignore[arg-type]


def log_in(context: BrowserContext, url: str, at: str = "/") -> Page:
    page = context.new_page()
    page.goto(f"{url}{at}")
    page.get_by_label("Login name").fill("alex")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    page.wait_for_url(lambda found: urlparse(found).path == at)
    expect(page.get_by_role("main").first).to_be_visible()
    return page


def serious(page: Page) -> list[str]:
    violations = Axe().run(page).response["violations"]
    return [
        f"{v['id']} ({v['impact']}): {v['nodes'][0]['target']}"
        for v in violations
        if v.get("impact") in BLOCKING
    ]


@pytest.mark.spec("UIX-022.a")
def test_nothing_is_loaded_from_elsewhere(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    hosts: set[str] = set()
    context.on("request", lambda r: hosts.add(urlparse(r.url).netloc))
    page = log_in(context, app.url)
    problems: list[str] = []
    page.on(
        "console",
        lambda m: problems.append(m.text) if "Content Security Policy" in m.text else None,
    )
    for name in ("Mail", "Papers", "Money", "Today"):
        page.get_by_role("link", name=name, exact=True).click()
    page.goto(f"{app.url}/find")
    page.goto(f"{app.url}/gallery")
    expect(page.get_by_role("heading", name="The kit")).to_be_visible()
    fonts = page.evaluate(
        "async () => { await document.fonts.ready;"
        " return [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family); }"
    )
    assert any("Fraunces" in f for f in fonts), fonts
    assert any("DM Mono" in f for f in fonts), fonts
    assert hosts == {urlparse(app.url).netloc}
    assert problems == []
    context.close()


@pytest.mark.spec("UIX-023.b", "UIX-024.a")
def test_the_gallery_passes_the_accessibility_check(app: App, browser: Browser) -> None:
    problems: list[str] = []
    for scheme in ("light", "dark"):
        context = new_context(browser, viewport=WIDE, color_scheme=scheme)
        page = log_in(context, app.url, "/gallery")
        expect(page.get_by_role("heading", name="The kit")).to_be_visible()
        problems += [f"{scheme}: {p}" for p in serious(page)]
        for state in ("Hover", "Focus", "Pressed", "Large text"):
            page.get_by_role("radio", name=state, exact=True).click()
            page.mouse.move(0, 0)
            page.wait_for_function(SETTLED)
            problems += [f"{scheme}, {state}: {p}" for p in serious(page)]
        context.close()
    assert problems == []


@pytest.mark.spec("UIX-024.c")
def test_a_highlight_never_looks_like_a_button(app: App, browser: Browser) -> None:
    measure = """(stock) => {
        const root = document.documentElement;
        if (stock === 'pink') delete root.dataset.stock; else root.dataset.stock = stock;
        const colour = (value) => {
            const probe = document.createElement('i');
            probe.style.color = value;
            document.body.append(probe);
            const found = getComputedStyle(probe).color;
            probe.remove();
            return found;
        };
        const mark = document.querySelector('mark');
        const style = getComputedStyle(mark);
        const height = mark.getClientRects()[0].height;
        const size = parseFloat(style.backgroundSize.split(' ')[1]) / 100;
        const y = parseFloat(style.backgroundPositionY) / 100;
        const button = [...document.querySelectorAll('button')]
            .find((b) => b.textContent === "I've paid it");
        return {
            highlighter: colour(style.getPropertyValue('--highlighter')),
            paper: colour(getComputedStyle(root).getPropertyValue('--paper')),
            button: getComputedStyle(button).backgroundColor,
            strokeTop: (1 - size) * y * height,
            height,
        };
    }"""
    for scheme in ("light", "dark"):
        context = new_context(browser, viewport=WIDE, color_scheme=scheme)
        page = log_in(context, app.url, "/gallery")
        expect(page.get_by_role("heading", name="The kit")).to_be_visible()
        for stock in ("pink", "mint", "sky", "butter", "lilac"):
            found = page.evaluate(measure, stock)
            where = f"{scheme}, {stock}: {found}"
            assert found["highlighter"] not in (found["paper"], found["button"]), where
            assert found["strokeTop"] >= 0.2 * found["height"], where
        context.close()


def test_the_gallery_forces_a_state_without_a_pointer(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/gallery")
    pill = page.get_by_role("radio", name="For reading 4").first
    plain = pill.evaluate("e => getComputedStyle(e).backgroundColor")
    page.get_by_role("radio", name="Hover", exact=True).click()
    expect(pill).not_to_have_css("background-color", plain)
    page.get_by_role("radio", name="Large text", exact=True).click()
    expect(page.locator("html")).to_have_attribute("data-text", "large")
    page.goto(f"{app.url}/")
    expect(page.locator("html")).not_to_have_attribute("data-text", "large")
    context.close()


@pytest.mark.spec("UIX-025.a")
def test_on_a_phone(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url)
    places = page.get_by_role("navigation", name="Places")
    tabs = places.get_by_role("link")
    expect(tabs).to_have_text(["Today", "Calendar", "Mail", "Papers", "Money"])
    expect(places.get_by_role("link", name="Today")).to_have_attribute("aria-current", "page")
    for at, name in enumerate(("Today", "Calendar", "Mail", "Papers", "Money")):
        word = places.get_by_text(name, exact=True).bounding_box()
        assert word is not None
        # A place shown as its icon keeps its name for assistive technology only.
        assert (word["width"] <= 1) is (at > 1), name
        expect(tabs.nth(at).locator("svg")).to_have_count(1 if at > 1 else 0)
    box = places.bounding_box()
    assert box is not None and box["y"] > PHONE["height"] / 2
    field = page.get_by_role("searchbox", name="Find or ask").bounding_box()
    menu = page.get_by_role("button", name="Your menu").bounding_box()
    assert field and menu
    assert field["y"] < 60 and field["x"] + field["width"] <= menu["x"]
    context.close()


@pytest.mark.spec("UIX-025.e")
@pytest.mark.parametrize(("width", "size"), [(320, "normal"), (360, "large")])
def test_the_tabs_fit_a_small_phone(app: App, browser: Browser, width: int, size: str) -> None:
    context = new_context(browser, viewport={"width": width, "height": 640})
    page = log_in(context, app.url)
    page.evaluate("s => document.documentElement.setAttribute('data-text', s)", size)
    tabs = page.get_by_role("navigation", name="Places").get_by_role("link")
    expect(tabs).to_have_count(5)
    for tab in tabs.all():
        box = tab.bounding_box()
        assert box is not None
        assert box["width"] >= 44 and box["height"] >= 44, box
        assert box["x"] >= 0 and box["x"] + box["width"] <= width, box
        assert tab.evaluate("a => a.scrollWidth <= a.clientWidth"), box
    field = page.locator("[data-find-field]").bounding_box()
    menu = page.get_by_role("button", name="Your menu").bounding_box()
    assert field and menu
    assert field["x"] >= 0 and field["x"] + field["width"] <= menu["x"]
    assert menu["x"] + menu["width"] <= width
    context.close()


TOP_ROW = "() => document.querySelector('[data-phone-top]').getBoundingClientRect().bottom"


@pytest.mark.spec("UIX-038.a")
def test_the_top_row_leaves_and_comes_back(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport={"width": 390, "height": 600})
    page = log_in(context, app.url, "/mail")
    expect(page.locator("[data-mail-row]").first).to_be_visible()
    # More mail than fits, whatever the site holds.
    page.evaluate("() => { document.querySelector('[data-page]').style.minHeight = '3000px'; }")
    top = page.evaluate(TOP_ROW)
    assert top > 60
    page.evaluate("() => window.scrollTo(0, 400)")
    page.wait_for_function(f"() => ({TOP_ROW})() <= 0")
    page.evaluate("() => window.scrollBy(0, -60)")
    page.wait_for_function(f"(top) => ({TOP_ROW})() === top", arg=top)
    context.close()


@pytest.mark.spec("UIX-038.b")
def test_the_top_row_stays_while_it_is_used(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport={"width": 390, "height": 600})
    page = log_in(context, app.url, "/mail")
    expect(page.locator("[data-mail-row]").first).to_be_visible()
    page.evaluate("() => { document.querySelector('[data-page]').style.minHeight = '3000px'; }")
    page.get_by_role("button", name="Area").click()
    page.evaluate("() => window.scrollTo(0, 400)")
    expect(page.locator("[data-phone-top]")).to_have_attribute("data-away", "true")
    page.wait_for_function(SETTLED)
    assert page.evaluate(TOP_ROW) > 60
    expect(page.get_by_role("menuitemradio", name="Business")).to_be_in_viewport()
    # Closed again, the row makes room.
    page.get_by_role("heading", name="Mail", exact=True).evaluate(
        "() => document.activeElement.blur()"
    )
    page.wait_for_function(f"() => ({TOP_ROW})() <= 0")
    context.close()


@pytest.mark.spec("UIX-039.a")
def test_the_area_switch_starts_the_find_field(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url)
    switch = page.locator("[data-find-field]").get_by_role("button", name="Area")
    switch.click()
    page.get_by_role("menuitemradio", name="Household").click()
    expect(switch).to_have_accessible_name("Area: Household")
    expect(switch.locator("[data-dot]")).to_have_attribute("data-dot", "mint")
    expect(page.get_by_role("searchbox", name="Find in Household, or ask")).to_be_visible()
    expect(page.locator("[data-find-field]")).to_contain_text("Find in Household, or ask")
    page.get_by_role("link", name="Mail", exact=True).click()
    expect(page.get_by_role("searchbox", name="Find in mail, or ask")).to_be_visible()
    context.close()


@pytest.mark.spec("SRH-022.a")
@pytest.mark.parametrize("viewport", [PHONE, WIDE], ids=["phone", "wide"])
def test_the_tab_key_passes_the_find_field(
    app: App, browser: Browser, viewport: dict[str, int]
) -> None:
    context = new_context(browser, viewport=viewport)
    page = log_in(context, app.url)
    expect(page.locator("[data-screen=today]")).to_be_visible()
    field = page.locator("[data-find-field] input")
    for _ in range(20):
        page.keyboard.press("Tab")
        if field.evaluate("(it) => it === document.activeElement"):
            break
    expect(field).to_be_focused()
    page.keyboard.press("Tab")
    expect(field).not_to_be_focused()
    expect(page.locator("[data-screen=today]")).to_be_visible()
    page.keyboard.press("Shift+Tab")
    expect(field).to_be_focused()
    page.keyboard.type("e")
    page.wait_for_url("**/find?q=e")
    expect(field).to_have_value("e")
    expect(field).to_be_focused()
    context.close()


@pytest.mark.spec("UIX-025.b")
def test_on_a_wide_screen(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/mail")
    places = page.get_by_role("navigation", name="Places")
    expect(places.get_by_role("link")).to_have_text(
        ["Today", "Calendar", "Mail", "Papers", "Money"]
    )
    expect(places.get_by_role("link", name="Mail")).to_have_attribute("aria-current", "page")
    expect(page.get_by_role("link", name="autodo")).to_be_visible()
    field = page.get_by_role("searchbox", name="Find in mail, or ask")
    box, rail = field.bounding_box(), places.bounding_box()
    assert box is not None and rail is not None
    assert box["y"] < 100 and box["x"] > rail["x"] + rail["width"]
    context.close()


@pytest.mark.spec("UIX-025.c")
def test_moving_between_places_keeps_the_app(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url)
    page.evaluate("() => { window.stillHere = true; }")
    page.get_by_role("link", name="Papers").click()
    expect(page).to_have_url(f"{app.url}/papers")
    page.get_by_role("link", name="autodo").click()
    expect(page).to_have_url(re.compile(rf"{re.escape(app.url)}/?$"))
    assert page.evaluate("() => window.stillHere") is True
    context.close()


@pytest.mark.spec("UIX-027.a")
@pytest.mark.parametrize("several", [True, False], ids=["several areas", "one area"])
def test_your_menu_opens_inside_a_phone_screen(app: App, browser: Browser, several: bool) -> None:
    context = new_context(browser, viewport=PHONE)

    def one_area(route: Route) -> None:
        answer = route.fetch()
        shell = answer.json()
        if "areas" in shell:
            shell["areas"] = shell["areas"][:1]
        route.fulfill(response=answer, json=shell)

    if not several:
        context.route("**/api/shell", one_area)
    page = log_in(context, app.url)
    expect(page.get_by_role("button", name="Area")).to_have_count(1 if several else 0)
    button = page.get_by_role("button", name="Your menu")
    button.click()
    page.wait_for_function(SETTLED)
    for found in (button, page.get_by_role("menu", name="Your menu")):
        box = found.bounding_box()
        assert box is not None
        assert box["x"] >= 0 and box["x"] + box["width"] <= PHONE["width"]
        assert box["x"] + box["width"] > PHONE["width"] - 40, "your menu sits at the top right"
    context.close()


@pytest.mark.spec("UIX-027.b")
def test_log_out(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url)
    cookies = context.cookies()
    page.get_by_role("button", name="Your menu").click()
    page.get_by_role("menuitem", name="Log out").click()
    expect(page.get_by_label("Login name")).to_be_visible()
    other = new_context(browser)
    other.add_cookies(cookies)  # type: ignore[arg-type]
    answer = other.request.get(f"{app.url}/api/shell")
    assert answer.status == 401
    other.close()
    context.close()


@pytest.mark.spec("UIX-028.a", "UIX-028.b")
def test_opened_things(app: App, browser: Browser) -> None:
    for viewport, kind in ((PHONE, "full"), (WIDE, "side")):
        context = new_context(browser, viewport=viewport)
        page = log_in(context, app.url, "/gallery")
        row = page.locator("[data-row=vos]").first
        row.click()
        opened = page.locator(f"[data-opened={kind}]")
        expect(opened).to_be_visible()
        expect(opened.get_by_role("heading", name="Studio Vos")).to_be_focused()
        if kind == "full":
            expect(opened.get_by_role("button", name="Back")).to_be_visible()
            page.wait_for_function(SETTLED)
            box = opened.bounding_box()
            assert box is not None
            found = [round(box[k]) for k in ("x", "y", "width", "height")]
            assert found == [0, 0, viewport["width"], viewport["height"]]
        else:
            expect(row.locator("xpath=ancestor::article")).to_have_css(
                "border-top-color", "rgb(31, 45, 186)"
            )
        page.keyboard.press("Escape")
        expect(opened).to_have_count(0)
        expect(row).to_be_focused()
        row.click()
        expect(opened).to_be_visible()
        page.go_back()
        expect(opened).to_have_count(0)
        expect(row).to_be_focused()
        context.close()


@pytest.mark.spec("UIX-031.a")
def test_a_sheet_for_reading_grows_with_the_window(app: App, browser: Browser) -> None:
    for viewport, row, width in (
        (WIDE, "letter", 512),
        ({"width": 2400, "height": 1300}, "letter", 720),
        ({"width": 2400, "height": 1300}, "vos", 456),
    ):
        context = new_context(browser, viewport=viewport)
        page = log_in(context, app.url, f"/gallery/{row}")
        opened = page.locator("[data-opened=side]")
        expect(opened).to_be_visible()
        page.wait_for_function(SETTLED)
        box = opened.bounding_box()
        assert box is not None and round(box["width"]) == width, (row, viewport, box)
        context.close()


@pytest.mark.spec("UIX-029.a")
def test_reduced_motion(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE, reduced_motion="reduce")
    page = log_in(context, app.url, "/gallery")
    running = "() => document.getAnimations().filter(a => a.playState === 'running').length"
    page.locator("[data-row=vos]").first.click()
    assert page.evaluate(running) == 0
    page.keyboard.press("Escape")
    page.goto(f"{app.url}/")
    page.get_by_role("button", name="Area").click()
    page.get_by_role("menuitemradio", name="Business").click()
    assert page.evaluate(running) == 0
    assert page.evaluate("() => getComputedStyle(document.documentElement).transitionDuration") in (
        "0s",
        "",
    )
    for link, shown in (("Mail", "[data-mail-state]"), ("Today", "[data-screen=today]")):
        page.get_by_role("link", name=link, exact=True).click()
        assert page.evaluate(running) == 0
        assert page.locator("html").get_attribute("data-moving") is None
        expect(page.locator(shown)).to_be_visible()
    page.get_by_role("button", name="Your menu").click()
    page.get_by_role("menuitem", name="Back office").click()
    assert page.evaluate(running) == 0
    assert page.locator("html").get_attribute("data-moving") is None
    expect(page.locator("[data-office]")).to_be_visible()
    context.close()


@pytest.mark.spec("UIX-006.b")
def test_the_theme_follows_the_device(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE, color_scheme="dark")
    page = log_in(context, app.url)
    assert page.locator("html").get_attribute("data-theme") is None  # follow_device
    paint = "() => getComputedStyle(document.documentElement).getPropertyValue('--ink')"
    seen: dict[str, str] = {}
    for scheme in ("dark", "light"):
        page.emulate_media(color_scheme=scheme)  # type: ignore[arg-type]
        seen[scheme] = page.evaluate(paint)
        page.evaluate(f"() => document.documentElement.setAttribute('data-theme', '{scheme}')")
        assert page.evaluate(paint) == seen[scheme], scheme
        page.evaluate("() => document.documentElement.removeAttribute('data-theme')")
    assert seen["dark"] != seen["light"]
    context.close()


@pytest.mark.parametrize("theme", [None, "dark"])
def test_an_areas_night_edge_adds_no_scrollbar(
    app: App, browser: Browser, theme: str | None
) -> None:
    """An area's tinted top edge at night takes no room: a screen that fits does not scroll."""
    page = log_in(
        new_context(browser, viewport={"width": 1200, "height": 3000}, color_scheme="dark"), app.url
    )
    page.get_by_role("button", name="Area").click()
    page.get_by_role("menuitemradio", name="Business").click()
    expect(page.locator("html")).to_have_attribute("data-stock", "sky")
    over = "() => document.scrollingElement.scrollHeight - window.innerHeight"
    for at in ("/", "/calendar"):
        page.goto(f"{app.url}{at}")
        expect(page.locator("[data-screen]").first).to_be_visible()
        # The root's stock is set by an effect after the first render; the edge needs it.
        expect(page.locator("html")).to_have_attribute("data-stock", "sky")
        if theme:
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
        edge = page.evaluate(
            "() => { const s = getComputedStyle(document.body, '::before');"
            " return [s.height, s.backgroundColor]; }"
        )
        assert edge == ["6px", "rgb(74, 157, 255)"]
        for size in ("normal", "large"):
            page.evaluate("s => document.documentElement.setAttribute('data-text', s)", size)
            assert page.evaluate(over) <= 0, (at, size)
    page.context.close()


def test_duotone_icons_keep_their_line_clear_of_the_light_layer(app: App, browser: Browser) -> None:
    """#366: a duotone icon's line stands clear of its light layer. On a light surface the line is
    the words' colour over solid yellow; on a dark one (a solid ink button by day, the page at
    night) the line is bright yellow and the light layer is left out.
    The gallery shows the bar in both themes."""
    yellow = "rgb(255, 240, 77)"
    paint = """(button) => {
      const [tone, line] = button.querySelectorAll('svg path');
      const t = getComputedStyle(tone), l = getComputedStyle(line);
      return [l.fill === getComputedStyle(button).color ? 'words' : l.fill, t.fill, t.opacity];
    }"""
    on_light = ["words", yellow, "1"]
    on_dark = [yellow, yellow, "0"]
    for scheme, on_card in (("light", on_light), ("dark", on_dark)):
        context = new_context(browser, viewport=WIDE, color_scheme=scheme)
        page = log_in(context, app.url)
        done = page.get_by_role("button", name="I've paid it").first
        assert done.evaluate(paint) == on_card, scheme
        page.goto(f"{app.url}/gallery")
        in_bar = page.get_by_role("button", name=re.compile(r"In a bar"))
        seen = sorted(tuple(b.evaluate(paint)) for b in in_bar.all())
        assert seen == sorted([tuple(on_light), tuple(on_dark)]), scheme
        context.close()
