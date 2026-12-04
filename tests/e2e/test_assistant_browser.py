"""The chat panel, and approving and undoing from the briefing, in a real browser.

CHT-004.c, CHT-008.a/b/c, CHT-009.a/c, CHT-011.c, CHT-013.a, CHT-014.a/d, and assistant-core
task 8.6 (BRF-002.a, ACT-003.a, ACT-005.a).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import BrowserContext, Locator, Page, expect

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.web.app import create_web_app
from autodo.adapters.web.server import build_server
from autodo.instance import Instance
from tests.e2e.conftest import _free_port  # pyright: ignore[reportPrivateUsage]
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.synthetic.assistant import EXAMPLE
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]

REASON = "The letter asks for a reply this week."


@pytest.fixture
def assistant_live(tmp_path: Path) -> Iterator[tuple[str, Site, FakeFactory]]:
    fakes = FakeFactory()
    claimed = claim(tmp_path / "state", llm_factory=fakes, modules=(EXAMPLE,))
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    site = _site(instance, claimed.clock, claimed.recovery_key)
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
        yield f"https://127.0.0.1:{port}", site, fakes
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        instance.close()


def log_in(context: BrowserContext, url: str) -> Page:
    page = context.new_page()
    page.goto(f"{url}/login")
    page.get_by_label("User name").fill("alex")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_role("heading", name="Hello, alex")).to_be_visible()
    return page


def answer(reply: str, *calls: tuple[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": 0.9,
    }


LOCAL = "http://host.containers.internal:11434/v1"


def connect(site: Site, name: str = "local-a", model_class: str = "local") -> None:
    site.instance.llm.add_connection(
        "alex", name, "openai_compatible", LOCAL, "m", model_class, "", "", ""
    )


def open_panel(page: Page) -> Locator:
    page.get_by_test_id("chat-button").click()
    panel = page.get_by_role("complementary", name="Chat")
    expect(panel).to_be_visible()
    return panel


@pytest.mark.spec("CHT-004.c", "CHT-011.c")
def test_the_panel_in_a_browser(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, fakes = assistant_live
    page = log_in(context, url)
    household = site.instance.scopes.add_scope("alex", "Household", None)
    letter = site.instance.scopes.add_item(
        "user:alex", household.id, "document", "A letter", "user"
    )
    site.instance.assistant.set_level("alex", household.id, "example.tag", "suggest")
    fakes.model(
        "local-a",
        answer(
            "",
            ("example.search", {"text": "invoice"}),
            ("example.tag", {"item_id": letter, "tag": "urgent"}),
        ),
        answer("Found 2 items"),
    )
    connect(site)
    page.goto(f"{url}/scopes/{household.id}")
    loaded = page.evaluate("performance.timeOrigin")
    panel = open_panel(page)
    expect(panel.get_by_role("button", name="Area: Household")).to_be_visible()
    panel.get_by_label("Message").fill("Any invoices?")
    panel.get_by_role("button", name="Send").click()
    reply = panel.locator("[data-chat-reply]")
    expect(reply).to_have_text("Found 2 items")
    steps = panel.locator("[data-chat-steps]")
    expect(steps.locator("summary")).to_have_text("Used 2 tools")
    expect(steps.locator("[data-chat-step]").first).to_be_hidden()
    steps.locator("summary").click()
    expect(steps.locator("[data-chat-step]")).to_have_count(2)
    expect(steps.locator("[data-chat-step='example.tag']")).to_contain_text("waiting for you")
    expect(panel.locator("[data-chat-model-line]")).to_contain_text("local-a")
    assert page.evaluate("performance.timeOrigin") == loaded


@pytest.mark.spec("CHT-008.a", "CHT-009.a")
def test_the_panel_stays_open_across_pages(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, _fakes = assistant_live
    page = log_in(context, url)
    household = site.instance.scopes.add_scope("alex", "Household", None)
    chat = site.instance.chat
    conversation = chat.start("alex", household.id, "Insurance renewal")
    with site.instance.store.session() as session:
        at = site.instance.attribution("user:alex")
        session.add_message(conversation, "user", "When does it renew?", "done", at)
        session.add_message(conversation, "assistant", "On 1 March.", "done", at)
    page.goto(f"{url}/conversations")
    loaded = page.evaluate("performance.timeOrigin")
    page.get_by_role("link", name="Insurance renewal").click()
    main = page.locator("[data-chat-main]")
    expect(main.locator("[data-chat-messages] [data-message]")).to_have_count(2)
    assert page.evaluate("performance.timeOrigin") == loaded
    expect(page).to_have_url(f"{url}/conversations/{conversation}")
    assert page.get_by_role("complementary", name="Chat").count() == 0
    page.get_by_role("navigation", name="Main").get_by_role("link", name="Areas").click()
    expect(page).to_have_url(f"{url}/scopes")
    page.get_by_test_id("chat-button").click()
    panel = page.get_by_role("complementary", name="Chat")
    expect(panel.locator("[data-chat-messages] [data-message]")).to_have_count(2)
    page.get_by_role("navigation", name="Main").get_by_role("link", name="Home").click()
    panel = page.get_by_role("complementary", name="Chat")
    expect(panel).to_be_visible()
    expect(panel.locator("[data-chat-messages] [data-message]")).to_have_count(2)
    expect(panel.locator("[data-chat-reply]")).to_have_text("On 1 March.")


@pytest.mark.spec("CHT-008.b")
def test_the_panel_by_keyboard(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, _fakes = assistant_live
    page = log_in(context, url)
    site.instance.scopes.add_scope("alex", "Household", None)
    page.reload()
    page.keyboard.press("Control+.")
    panel = page.get_by_role("complementary", name="Chat")
    expect(panel).to_be_visible()
    expect(panel.get_by_label("Message")).to_be_focused()
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    expect(page.get_by_test_id("chat-button")).to_be_focused()


@pytest.mark.spec("CHT-008.c")
def test_wide_and_narrow_screens(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, _fakes = assistant_live
    page = log_in(context, url)
    site.instance.scopes.add_scope("alex", "Household", None)
    page.set_viewport_size({"width": 1440, "height": 900})
    page.reload()
    panel = open_panel(page)
    box = panel.bounding_box()
    content = page.locator("#content").bounding_box()
    assert box is not None and content is not None
    assert content["x"] + content["width"] <= box["x"] + 1
    page.set_viewport_size({"width": 800, "height": 900})
    box = panel.bounding_box()
    content = page.locator("#content").bounding_box()
    assert box is not None and content is not None
    assert box["x"] < content["x"] + content["width"]


@pytest.mark.spec("CHT-009.c", "CHT-013.a")
def test_new_chat_and_its_scope(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, fakes = assistant_live
    page = log_in(context, url)
    household = site.instance.scopes.add_scope("alex", "Household", None)
    bv = site.instance.scopes.add_scope("alex", "Example BV", None)
    fakes.model("local-a", answer("Hi"))
    connect(site)
    chat = site.instance.chat
    first = chat.start("alex", household.id, "An earlier chat")
    page.goto(f"{url}/conversations")
    page.get_by_role("link", name="An earlier chat").click()
    page.goto(url)
    page.get_by_test_id("chat-button").click()
    panel = page.get_by_role("complementary", name="Chat")
    panel.get_by_role("button", name="New chat", exact=True).click()
    panel.get_by_role("button", name="Area: Household").click()
    panel.get_by_role("button", name="Example BV").click()
    expect(panel.get_by_role("button", name="Area: Example BV")).to_be_visible()
    panel.get_by_label("Message").fill("Hello")
    panel.get_by_role("button", name="Send").click()
    expect(panel.locator("[data-chat-reply]")).to_have_text("Hi")
    views = chat.conversations("alex")
    newest = max(views, key=lambda v: v.conversation.item_id)
    assert newest.conversation.scope_id == bv.id
    assert next(m.text for m in newest.messages) == "Hello"
    assert chat.view(first).messages == []


@pytest.mark.spec("CHT-014.a")
def test_enter_and_shift_enter(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, fakes = assistant_live
    page = log_in(context, url)
    household = site.instance.scopes.add_scope("alex", "Household", None)
    fakes.model("local-a", answer("Noted"))
    connect(site)
    page.goto(f"{url}/scopes/{household.id}")
    panel = open_panel(page)
    box = panel.get_by_label("Message")
    box.press_sequentially("line one")
    box.press("Shift+Enter")
    box.press_sequentially("line two")
    box.press("Enter")
    expect(panel.locator("[data-chat-reply]")).to_have_text("Noted")
    expect(panel.get_by_label("Message")).to_be_focused()  # still there for the next message
    [view] = site.instance.chat.conversations("alex")
    assert view.messages[0].text == "line one\nline two"


@pytest.mark.spec("CHT-014.d")
def test_send_again_in_the_panel(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, fakes = assistant_live
    page = log_in(context, url)
    household = site.instance.scopes.add_scope("alex", "Household", None)
    page.goto(f"{url}/scopes/{household.id}")
    panel = open_panel(page)
    panel.get_by_label("Message").fill("Hello?")
    panel.get_by_role("button", name="Send").click()
    expect(panel.locator("[data-chat-waiting]")).to_be_visible()
    loaded = page.evaluate("performance.timeOrigin")
    fakes.model("local-a", answer("Hello!"))
    connect(site)
    panel.get_by_role("button", name="Send again").click()
    expect(panel.locator("[data-chat-reply]")).to_have_text("Hello!")
    assert page.evaluate("performance.timeOrigin") == loaded


def test_approve_and_undo_from_the_briefing(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    """Task 8.6: a proposal approved and an ``act_with_undo`` action undone from the briefing."""
    url, site, _fakes = assistant_live
    page = log_in(context, url)
    instance = site.instance
    household = instance.scopes.add_scope("alex", "Household", None).id
    first = instance.scopes.add_item("user:alex", household, "document", "Letter one", "user")
    second = instance.scopes.add_item("user:alex", household, "document", "Letter two", "user")
    assistant = instance.assistant
    assistant.set_level("alex", household, "example.tag", "suggest")
    proposal = assistant.request(
        "example.tag", household, {"item_id": first, "tag": "urgent"}, REASON
    ).action_id
    assistant.set_level("alex", household, "example.tag", "act_with_undo")
    site.clock.advance(minutes=1)
    applied = assistant.request(
        "example.tag", household, {"item_id": second, "tag": "later"}, REASON
    ).action_id
    site.clock.advance(minutes=1)

    page.goto(f"{url}/")
    since = page.locator(f'.since-action[data-action="{applied}"]')
    expect(page.locator('[data-testid=scope-group][data-scope="Household"]')).to_be_visible()
    since.get_by_role("button", name="Undo").click()
    expect(page.locator(f'.since-action[data-action="{applied}"]')).to_have_count(0)

    page.locator(f'[data-section=waiting] [data-action="{proposal}"]').get_by_role(
        "button", name="Approve"
    ).click()
    expect(page.get_by_role("status")).to_contain_text("Approved:")
    expect(page.get_by_text("Nothing is waiting for you")).to_be_visible()

    with instance.store.session() as session:
        assert session.get_setting(f"example.tag:{first}") == "urgent"
        assert session.get_setting(f"example.tag:{second}") == ""
    assert assistant.action(applied or 0).state.value == "undone"
    assert assistant.action(proposal or 0).state.value == "applied"


@pytest.mark.spec("CHT-013.b")
def test_a_started_conversation_keeps_its_scope(
    assistant_live: tuple[str, Site, FakeFactory], context: BrowserContext
) -> None:
    url, site, fakes = assistant_live
    page = log_in(context, url)
    household = site.instance.scopes.add_scope("alex", "Household", None)
    bv = site.instance.scopes.add_scope("alex", "Example BV", None)
    fakes.model("local-a", answer("Hi"))
    connect(site)
    chat = site.instance.chat
    first = chat.start("alex", household.id, "Bin day")
    with site.instance.store.session() as session:
        session.add_message(first, "user", "When?", "done", site.instance.attribution("user:alex"))
    page.goto(f"{url}/conversations")
    page.get_by_role("link", name="Bin day").click()
    page.goto(url)
    page.get_by_test_id("chat-button").click()
    panel = page.get_by_role("complementary", name="Chat")
    expect(panel.locator("[data-chat-messages] [data-message]")).to_have_count(1)
    panel.get_by_role("button", name="Area: Household").click()
    panel.get_by_role("group", name="New chat in").get_by_role("button", name="Example BV").click()
    expect(panel.get_by_role("button", name="Area: Example BV")).to_be_visible()
    panel.get_by_label("Message").fill("Hello")
    panel.get_by_role("button", name="Send").click()
    expect(panel.locator("[data-chat-reply]")).to_have_text("Hi")
    newest = max(chat.conversations("alex"), key=lambda v: v.conversation.item_id)
    assert newest.conversation.scope_id == bv.id
    assert [m.text for m in chat.view(first).messages] == ["When?"]
