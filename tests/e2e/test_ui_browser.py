"""The web UI in a real browser: layout, keyboard, themes, dialogs, quick jump, accessibility (UIX).

Server-side behaviour of the same requirements is in ``tests/integration/web/test_ui.py``.
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Browser, BrowserContext, Page, expect

from autodo.adapters.web.app import create_web_app
from autodo.adapters.web.server import build_server
from tests.e2e.conftest import Live, _free_port  # pyright: ignore[reportPrivateUsage]
from tests.fixtures.instance import PASSWORD
from tests.fixtures.ui_pages import Ids, inventory, seeded_site
from tests.integration.web.conftest import Site  # pyright: ignore[reportPrivateUsage]

BLOCKING = {"serious", "critical"}


@pytest.fixture
def ui_live(tmp_path: Path) -> Iterator[tuple[str, Site, Ids]]:
    """A served instance with ``alex``, ``sam`` and the synthetic data of the page inventory."""
    site, ids = seeded_site(tmp_path)
    instance = site.instance
    files = site.tls.files
    port = _free_port()
    server = build_server(
        create_web_app(site.context()),
        "127.0.0.1",
        port,
        files.server_cert,
        files.server_key,
        quiet=True,
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("the dashboard did not start")
        time.sleep(0.02)
    try:
        yield f"https://127.0.0.1:{port}", site, ids
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        instance.close()


def new_context(browser: Browser, **options: object) -> BrowserContext:
    return browser.new_context(ignore_https_errors=True, **options)  # type: ignore[arg-type]


def log_in(context: BrowserContext, url: str, name: str = "alex") -> Page:
    page = context.new_page()
    page.goto(f"{url}/login")
    page.get_by_label("User name").fill(name)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_role("heading", name=f"Hello, {name}")).to_be_visible()
    # app.js is deferred: its shortcuts exist only once the page has loaded, and a slow
    # runner can show the heading before that.
    page.wait_for_load_state("load")
    return page


def background(page: Page) -> tuple[int, ...]:
    raw: str = page.evaluate("getComputedStyle(document.body).backgroundColor")
    return tuple(int(float(x)) for x in raw[raw.index("(") + 1 : raw.index(")")].split(",")[:3])


def is_dark(page: Page) -> bool:
    return sum(background(page)) < 3 * 100


def choose_theme(page: Page, label: str) -> None:
    page.locator("[data-testid=user-menu] > summary").click()
    page.locator("form[action='/account/theme']").get_by_role("button", name=label).click()


# ── UIX-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-001.b")
def test_narrow_screens(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = ui_live
    context = new_context(browser, viewport={"width": 390, "height": 844})
    page = log_in(context, url)
    sidebar = page.locator("nav[aria-label=Main]")
    expect(sidebar).not_to_be_in_viewport()
    page.get_by_label("Open the menu").click()
    for name in (
        "Home",
        "Waiting for you",
        "Mail",
        "People and things",
        "Areas",
        "Assistant",
        "Settings",
    ):
        expect(sidebar.get_by_role("link", name=name).first).to_be_in_viewport()
    for path in inventory(ids):
        page.goto(f"{url}{path}")
        wide = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert wide <= 0, f"{path} scrolls sideways by {wide}px"
    context.close()


@pytest.mark.spec("UIX-001.c")
def test_keyboard_only(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = ui_live
    context = new_context(browser)
    page = log_in(context, url)
    for path in ("/", "/settings", f"/scopes/{ids.household}"):
        page.goto(f"{url}{path}")
        page.keyboard.press("Tab")
        focused = page.evaluate("document.activeElement.className")
        assert focused == "skip-link", path
        outline = page.evaluate("getComputedStyle(document.activeElement).outlineStyle")
        assert outline not in ("", "none"), path
        expect(page.locator("a[href='#content']")).to_be_in_viewport()
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.id") == "content", path
    context.close()


# ── UIX-004 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-004.a")
def test_help_is_there_but_out_of_the_way(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, _ = ui_live
    context = new_context(browser)
    page = log_in(context, url)
    page.goto(f"{url}/settings/computer")
    field = page.locator('[data-setting="lan"]')
    expect(field.locator("[id$=-hint]")).to_be_visible()
    explain = field.locator("[data-testid=explain]")
    body = explain.locator("[data-testid=explain-body]")
    expect(body).to_be_hidden()
    summary = explain.locator("summary")
    expect(summary).to_have_accessible_name("Explain more")
    summary.focus()
    page.keyboard.press("Enter")
    expect(body).to_be_visible()
    assert explain.evaluate("d => d.open") is True  # a native disclosure reports its state
    context.close()


# ── UIX-006 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-006.a")
def test_choosing_dark(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, _ = ui_live
    first = new_context(browser, color_scheme="light")
    page = log_in(first, url)
    assert not is_dark(page)
    choose_theme(page, "Dark")
    expect(page.locator("html")).to_have_attribute("data-theme", "autodo-dark")
    second = new_context(browser, color_scheme="light", java_script_enabled=False)
    other = log_in(second, url)
    for path in ("/", "/settings", "/account"):
        other.goto(f"{url}{path}")
        assert is_dark(other), path  # applied by the server, without any script
    sam = log_in(new_context(browser, color_scheme="light"), url, "sam")
    assert not is_dark(sam)
    for ctx in (first, second, sam.context):
        ctx.close()


@pytest.mark.spec("UIX-006.b")
def test_matching_the_device(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, _ = ui_live
    context = new_context(browser, color_scheme="dark")
    page = log_in(context, url)
    expect(page.locator("html")).not_to_have_attribute("data-theme", "autodo-dark")
    assert is_dark(page)
    page.emulate_media(color_scheme="light")
    assert not is_dark(page)
    page.goto(f"{url}/login")  # before login too
    assert not is_dark(page)
    context.close()


# ── UIX-006.c, UIX-010.a ────────────────────────────────────────────────────
def serious(page: Page) -> list[str]:
    result = Axe().run(page)
    violations = result.response["violations"]
    return [
        f"{v['id']} ({v['impact']}): {v['nodes'][0]['target']}"
        for v in violations
        if v.get("impact") in BLOCKING
    ]


@pytest.mark.spec("UIX-010.a", "UIX-006.c")
def test_automated_check_on_every_page(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = ui_live
    problems: list[str] = []
    for scheme in ("light", "dark"):
        context = new_context(browser, color_scheme=scheme)
        page = context.new_page()
        for path in ("/login", "/recovery"):
            page.goto(f"{url}{path}")
            problems += [f"{scheme} {path}: {p}" for p in serious(page)]
        page = log_in(context, url)
        for path in inventory(ids):
            page.goto(f"{url}{path}")
            problems += [f"{scheme} {path}: {p}" for p in serious(page)]
        context.close()
    assert problems == []


@pytest.mark.spec("UIX-010.a", "UIX-006.c")
def test_automated_check_with_the_chat_panel_open(
    ui_live: tuple[str, Site, Ids], browser: Browser
) -> None:
    url, _, ids = ui_live
    problems: list[str] = []
    for scheme in ("light", "dark"):
        context = new_context(browser, color_scheme=scheme)
        page = log_in(context, url)
        page.goto(f"{url}/conversations")
        page.locator(f"a[data-chat-open='{ids.conversation}']").click()
        problems += [f"{scheme} conversations page: {p}" for p in serious(page)]
        page.goto(url)
        page.get_by_test_id("chat-button").click()
        panel = page.get_by_role("complementary", name="Chat")
        expect(panel.get_by_label("Message")).to_be_visible()
        problems += [f"{scheme} panel: {p}" for p in serious(page)]
        panel.get_by_role("button", name="Model: Auto").click()
        problems += [f"{scheme} model menu: {p}" for p in serious(page)]
        panel.get_by_role("button", name="Conversations: A synthetic question").click()
        expect(panel.get_by_label("Search conversations")).to_be_visible()
        problems += [f"{scheme} history: {p}" for p in serious(page)]
        context.close()
    assert problems == []


@pytest.mark.spec("UIX-010.a")
def test_automated_check_on_the_setup_pages(live: Live, browser: Browser) -> None:
    problems: list[str] = []
    for scheme in ("light", "dark"):
        context = new_context(browser, color_scheme=scheme)
        page = context.new_page()
        page.goto(f"{live.url}/setup")
        problems += [f"{scheme} token: {p}" for p in serious(page)]
        page.get_by_label("Setup token").fill(live.token)
        page.get_by_role("button", name="Continue").click()
        problems += [f"{scheme} machine: {p}" for p in serious(page)]
        page.goto(f"{live.url}/tls")
        problems += [f"{scheme} tls: {p}" for p in serious(page)]
        context.close()
    assert problems == []


# ── UIX-007 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-007.c")
def test_removing_asks_first(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, site, _ids = ui_live
    context = new_context(browser)
    page = log_in(context, url)
    page.goto(f"{url}/users")
    row = page.locator('tr[data-user="sam"]')
    row.get_by_role("button", name="Remove").click()
    dialog = page.locator("#confirm-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.locator("#confirm-title")).to_have_text("Remove sam?")
    expect(dialog.locator("#confirm-body")).to_contain_text("can no longer log in")
    expect(dialog.get_by_role("button", name="Cancel")).to_be_focused()
    dialog.get_by_role("button", name="Cancel").click()
    expect(dialog).to_be_hidden()
    assert [u.name for u in site.instance.users()] == ["alex", "sam"]
    row.get_by_role("button", name="Remove").click()
    dialog.get_by_role("button", name="Remove sam").click()
    expect(page.locator('tr[data-user="sam"]')).to_have_count(0)
    assert [u.name for u in site.instance.users()] == ["alex"]
    context.close()


# ── UIX-009 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-009.b")
def test_another_service(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, _ = ui_live
    context = new_context(browser)
    page = log_in(context, url)
    page.goto(f"{url}/connections")
    address = page.locator("#other-url")
    expect(address).to_be_hidden()
    page.get_by_label("Another compatible service").check()
    expect(address).to_be_visible()
    assert address.evaluate("e => e.required") is True
    expect(page.locator("#other-url-hint")).to_contain_text("https://llm.example.com/v1")
    page.get_by_label("Ollama on this computer").check()
    expect(address).to_be_hidden()
    assert address.evaluate("e => e.required") is False
    context.close()


# ── UIX-011 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-011.a")
def test_jumping_to_a_setting(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, _ = ui_live
    context = new_context(browser)
    page = log_in(context, url)
    page.keyboard.press("Control+k")
    box = page.locator("#jump-input")
    expect(box).to_be_focused()
    box.fill("dark")
    expect(page.locator("#jump-results [role=option]").first).to_contain_text("Settings: You")
    page.keyboard.press("Enter")
    expect(page).to_have_url(re.compile(rf"^{re.escape(url)}/account(#theme)?$"))
    expect(page.locator("#theme")).to_be_in_viewport()
    # Escape closes and gives focus back
    search = page.locator("header a[href='/jump']")
    search.focus()
    page.keyboard.press("Enter")
    expect(box).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#jump-dialog")).to_be_hidden()
    expect(search).to_be_focused()
    context.close()


@pytest.mark.spec("UIX-011.c")
def test_searching_everything_from_the_quick_jump(
    ui_live: tuple[str, Site, Ids], browser: Browser
) -> None:
    url, _, ids = ui_live
    context = new_context(browser)
    page = log_in(context, url)
    page.keyboard.press("Control+k")
    box = page.locator("#jump-input")
    box.fill("delivery")
    last = page.locator("#jump-results [role=option]").last
    expect(last).to_have_text('Search everything for "delivery"')
    count = page.locator("#jump-results [role=option]").count()
    for _ in range(count):
        page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    expect(page).to_have_url(f"{url}/search?q=delivery")
    result = page.locator(f"[data-result='{ids.document}']")
    expect(result).to_contain_text("Delivery note")
    context.close()


@pytest.mark.spec("UIX-011.b")
def test_jumping_to_a_scope(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = ui_live
    context = new_context(browser)
    page = log_in(context, url)
    page.locator("body").press("/")
    box = page.locator("#jump-input")
    expect(box).to_be_focused()
    box.fill("house")
    expect(page.locator("#jump-results [role=option]").first).to_contain_text("Household")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowUp")
    page.keyboard.press("Enter")
    expect(page).to_have_url(f"{url}/scopes/{ids.household}")
    expect(page.locator("h1")).to_have_text("Household")
    page.locator("body").press("/")
    expect(box).to_be_focused()
    box.fill("AI tasks")  # the old name of Privacy and cost still finds it
    expect(page.locator("#jump-results [role=option]").first).to_contain_text("Privacy and cost")
    page.keyboard.press("Enter")
    expect(page).to_have_url(f"{url}/workloads")
    expect(page.locator("h1")).to_have_text("Privacy and cost")
    context.close()


# ── UIX-012 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-012.a")
def test_every_asset_is_local(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:
    url, _, ids = ui_live
    origin = urlsplit(url).netloc
    requested: list[str] = []
    console: list[str] = []
    for scheme in ("light", "dark"):
        context = new_context(browser, color_scheme=scheme)
        context.on("request", lambda r: requested.append(r.url))
        page = log_in(context, url)
        page.on("console", lambda m: console.append(m.text))
        page.on("pageerror", lambda e: console.append(str(e)))
        for path in inventory(ids):
            page.goto(f"{url}{path}")
        page.keyboard.press("Control+k")
        page.locator("#jump-input").fill("ai")
        expect(page.locator("#jump-results [role=option]").first).to_be_visible()
        context.close()
    kinds = {urlsplit(u).path.rsplit(".", 1)[-1] for u in requested}
    assert {"css", "js", "svg", "woff2"} <= kinds
    assert [u for u in requested if urlsplit(u).netloc != origin] == []
    assert [m for m in console if "Content Security Policy" in m or "Refused" in m] == []
