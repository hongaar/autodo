"""Find or ask in a real browser: from a word to a question (SRH-017.a), the field opening Find on
focus (SRH-017.b), and the answer as a chat: live steps, Stop, asking on, and a source opened beside
it (CHT-022.c, CHT-024.c, CHT-025.b, CHT-018.b).

The instance holds the synthetic world, one paper, and a fake model for ``chat.respond``.
Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, expect

from autodo.adapters.web.app import HERE, create_web_app
from autodo.adapters.web.server import build_server
from tests.e2e.test_app import PHONE, WIDE, App, log_in, new_context
from tests.fixtures.llm import Rig, make_rig
from tests.fixtures.ports import serving
from tests.fixtures.search import Searching
from tests.fixtures.site import make_site
from tools.world import fill, load


def answer(reply: str, *calls: tuple[str, dict[str, Any]], **more: Any) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": 0.9,
        **more,
    }


@pytest.fixture
def served(tmp_path: Path) -> Iterator[tuple[App, Rig]]:
    if not (HERE / "built" / "index.html").is_file():
        pytest.fail("the app is not built: run `npm run build` in frontend/")
    rig = make_rig(tmp_path / "state")
    fill(rig.instance, load())
    household = min(a.id for a in rig.instance.scopes.areas())
    paper = Searching(rig).document(
        household, "Eneco, bill for November", on="2026-12-01", amount_minor=14210, currency="EUR"
    )
    rig.model(
        "local-a",
        answer("", ("search.find", {"text": "eneco"})),
        answer("You spent € 1.612,40 on energy so far this year.", sources=[paper]),
    )
    rig.add("local-a", "local")
    site = make_site(rig.instance, rig.claimed.clock, built=HERE / "built")
    context = site.context()
    files = site.tls.files
    server = build_server(
        create_web_app(context), "127.0.0.1", 0, files.server_cert, files.server_key, quiet=True
    )
    try:
        with serving(server) as port:
            yield App(f"https://127.0.0.1:{port}", site), rig
    finally:
        rig.instance.close()


@pytest.mark.spec("SRH-017.a")
def test_from_a_word_to_a_question(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url)
    page.get_by_role("searchbox", name="Find or ask").click()
    page.wait_for_url("**/find")
    field = page.get_by_role("searchbox", name="Find or ask")
    expect(field).to_be_focused()
    field.press_sequentially("eneco")
    expect(page.get_by_role("heading", name="People and things")).to_be_visible()
    expect(page.get_by_role("heading", name="Papers")).to_be_visible()
    expect(page.get_by_text("Ask me this as a question")).to_have_count(0)
    field.fill("energy this year")
    expect(page.get_by_text("Ask me this as a question")).to_be_visible()
    page.get_by_role("button", name="Ask", exact=True).click()
    expect(page.get_by_text("You spent € 1.612,40 on energy so far this year.")).to_be_visible()
    sources = page.locator("[data-related]")
    expect(sources.get_by_role("button", name="Eneco, bill for November")).to_be_visible()
    context.close()


# Holds the page move that opens Find: the browser's picture is taken, but the page changes only
# when the test calls `openFind()`. A slow computer does this by itself.
HOLD_THE_MOVE = """() => {
const start = document.startViewTransition.bind(document);
const held = new Promise((open) => { window.openFind = open; });
document.startViewTransition = (options) => {
  const update = typeof options === "function" ? options : options.update;
  const slow = async () => {
    document.documentElement.dataset.moving = "";
    await held;
    return update();
  };
  return start(typeof options === "function" ? slow : { ...options, update: slow });
};
}"""


@pytest.mark.spec("SRH-017.a")
@pytest.mark.parametrize("before", ["", "en"], ids=["all", "the-rest"])
def test_words_typed_while_find_opens_are_searched(app: App, browser: Browser, before: str) -> None:
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url)
    page.evaluate(HOLD_THE_MOVE)
    page.evaluate(
        """(before) => {
            const field = document.querySelector("[data-find-field] input");
            field.focus();
            if (before) document.execCommand("insertText", false, before);
        }""",
        before,
    )
    page.locator("html[data-moving]").wait_for(state="attached")
    page.keyboard.type("eneco".removeprefix(before))
    page.evaluate("window.openFind()")
    expect(page.get_by_role("heading", name="People and things")).to_be_visible()
    page.wait_for_url("**/find?q=eneco")
    expect(page.get_by_role("searchbox", name="Find or ask")).to_have_value("eneco")
    context.close()


@pytest.mark.spec("CHT-018.b")
def test_a_source_opens_beside_the_chat(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=WIDE)
    page = log_in(context, app.url, "/find")
    page.get_by_role("searchbox", name="Find or ask").fill("energy this year")
    page.get_by_role("button", name="Ask", exact=True).click()
    reply = page.get_by_text("You spent € 1.612,40 on energy so far this year.")
    expect(reply).to_be_visible()
    page.locator("[data-related]").get_by_role("button", name="Eneco, bill for November").click()
    opened = page.locator("[data-opened]")
    expect(opened.get_by_role("heading", name="Eneco, bill for November")).to_be_visible()
    expect(opened.get_by_role("link", name="Open in Papers")).to_be_visible()
    assert "/find?" in page.url
    expect(reply).to_be_visible()
    context.close()


@pytest.mark.spec("SRH-017.b")
def test_focus_opens_find_and_close_goes_back(app: App, rig: Rig, browser: Browser) -> None:
    page = asked(app, browser, "How much did I spend on energy this year?")
    expect(page.get_by_text("You spent € 1.612,40 on energy so far this year.")).to_be_visible()
    page.goto(f"{app.url}/mail")
    page.get_by_role("searchbox", name="Find in mail, or ask").click()
    page.wait_for_url("**/find?in=mail")
    recent = page.locator("[data-recent-chats]")
    expect(
        recent.get_by_role("button", name="How much did I spend on energy this year?")
    ).to_be_visible()
    page.get_by_role("link", name="Close").click()
    page.wait_for_url("**/mail")
    page.context.close()


@pytest.fixture
def app(served: tuple[App, Rig]) -> App:
    return served[0]


@pytest.fixture
def rig(served: tuple[App, Rig]) -> Rig:
    """The fake model the served app answers with: a test may give it other answers."""
    return served[1]


def gated(reply: dict[str, Any], gate: threading.Event) -> Callable[[Any], dict[str, Any]]:
    """An answer the fake model gives only once ``gate`` is set."""

    def wait(_request: Any) -> dict[str, Any]:
        gate.wait(20)
        return reply

    return wait


def asked(app: App, browser: Browser, question: str) -> Any:
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url)
    page.goto(f"{app.url}/find")
    page.get_by_role("searchbox", name="Find or ask").fill(question)
    page.get_by_role("button", name="Ask", exact=True).click()
    return page


@pytest.mark.spec("CHT-022.c")
def test_the_steps_show_live(app: App, rig: Rig, browser: Browser) -> None:
    gate = threading.Event()
    rig.model(
        "local-a",
        answer("", ("search.find", {"text": "eneco"})),
        gated(answer("Found 2 items"), gate),
    )
    page = asked(app, browser, "What do I have from Eneco?")
    steps = page.locator("[data-steps]")
    expect(steps.get_by_text("Searched for “eneco”")).to_be_visible()
    expect(page.get_by_role("button", name="Stop")).to_be_visible()
    gate.set()
    expect(page.get_by_text("Found 2 items")).to_be_visible()
    expect(page.locator("[data-steps]")).to_have_count(0)
    page.get_by_role("button", name="How I found this (1 step)").click()
    expect(page.locator("[data-steps]").get_by_text("Searched for “eneco”")).to_be_visible()
    page.context.close()


@pytest.mark.spec("CHT-024.c")
def test_stop_in_find(app: App, rig: Rig, browser: Browser) -> None:
    gate = threading.Event()
    rig.model(
        "local-a",
        gated(answer("", ("search.find", {"text": "eneco"})), gate),
        answer("Found 2 items"),
    )
    page = asked(app, browser, "What do I have from Eneco?")
    page.get_by_role("button", name="Stop").click()
    gate.set()
    stopped = page.locator("[data-stopped]")
    expect(stopped.get_by_text("Stopped.")).to_be_visible()
    expect(stopped.get_by_role("button", name="Ask again")).to_be_visible()
    expect(page.get_by_text("Found 2 items")).to_have_count(0)
    page.context.close()


@pytest.mark.spec("CHT-025.b")
def test_asking_on_in_find(app: App, rig: Rig, browser: Browser) -> None:
    rig.model(
        "local-a",
        answer("You spent € 1.612,40 so far this year."),
        answer("In 2025 you spent € 1.648,90."),
    )
    page = asked(app, browser, "How much did I spend on energy this year?")
    expect(page.get_by_text("You spent € 1.612,40 so far this year.")).to_be_visible()
    page.get_by_role("textbox", name="Ask on about this").fill("And last year?")
    page.get_by_role("button", name="Ask", exact=True).click()
    expect(page.get_by_text("In 2025 you spent € 1.648,90.")).to_be_visible()
    turns = page.locator("[data-turn]")
    expect(turns).to_have_count(2)
    expect(turns.nth(0)).to_contain_text("You spent € 1.612,40 so far this year.")
    expect(turns.nth(1)).to_contain_text("And last year?")
    page.context.close()
