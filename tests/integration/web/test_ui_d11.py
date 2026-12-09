"""The owner's D11 decisions: areas under /areas, never "scope", Review from Home, and
Conversations on the Assistant page (change ui-d11-decisions)."""

from __future__ import annotations

import re

import pytest
from bs4 import BeautifulSoup

from autodo.adapters.web.texts import TEXTS
from tests.fixtures.html import attr, one, select, text
from tests.fixtures.ui_pages import Ids, inventory
from tests.integration.web.conftest import Site
from tests.integration.web.test_ui import visible
from tests.integration.web.test_ui_rehaul import ids, site  # noqa: F401  # pyright: ignore[reportUnusedImport]

SCOPE_WORD = re.compile(r"\b(scope|scopes)\b", re.IGNORECASE)
NEVER_SHOWN = {"nav.areas_keywords"}  # search keywords: matched, not displayed


# ── UIX-019 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-019.a")
def test_areas_live_under_areas(site: Site, ids: Ids) -> None:  # noqa: F811
    client = site.logged_in()
    home = client.get("/").text
    nav = one(home, "nav[aria-label=Main]")
    household = one(nav, "[data-scope=Household]")
    assert attr(household, "href") == f"/areas/{ids.household}"
    area = client.get(attr(household, "href")).text
    tabs = [attr(a, "href") for a in select(area, "a") if text(a) == "Settings"]
    assert f"/areas/{ids.household}/settings" in tabs
    assert client.get(f"/areas/{ids.household}/settings").status_code == 200
    for path in inventory(ids):
        page = client.get(path).text
        hrefs = [attr(a, "href") for a in select(page, "a[href]")]
        actions = [attr(f, "action") for f in select(page, "form[action]")]
        assert not [h for h in hrefs + actions if h.startswith("/scopes")], path
    for gone in ("/scopes", f"/scopes/{ids.household}", f"/scopes/{ids.household}/settings"):
        assert client.get(gone, follow_redirects=False).status_code == 404, gone


# ── UIX-020 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-020.a")
def test_no_text_says_scope(site: Site, ids: Ids) -> None:  # noqa: F811
    said = [
        (key, value)
        for key, pair in TEXTS.items()
        if key not in NEVER_SHOWN
        for value in pair
        if SCOPE_WORD.search(re.sub(r"\{\w+\}", "", value))
    ]
    assert not said
    client = site.logged_in()
    for path in inventory(ids):
        page = BeautifulSoup(client.get(path).text, "html.parser")
        for verbatim in page.select("[data-testid=effective-context]"):
            verbatim.decompose()  # exactly what the assistant is told, not UI text
        shown = visible(str(page))
        found = SCOPE_WORD.search(shown)
        assert not found, (
            path,
            shown[max(0, found.start() - 80) : found.end() + 40] if found else "",
        )


# ── UIX-021 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-021.a")
def test_irreversible_proposals_are_reviewed_from_home(site: Site, ids: Ids) -> None:  # noqa: F811
    done = site.instance.assistant.request(
        "example.send", ids.household, {"to": "someone"}, "A synthetic reason."
    )
    assert done.action_id is not None
    client = site.logged_in()
    home = client.get("/").text
    send = one(home, f"[data-action='{done.action_id}']")
    assert "Can't be undone" in text(send)
    assert not select(send, "form[action$='/approve']")
    assert not select(send, "form[action$='/reject']")
    review = one(send, "[data-testid=review]")
    assert text(review) == "Review"
    assert attr(review, "href") == f"/actions/{done.action_id}"
    own = client.get(attr(review, "href")).text
    assert select(own, f"form[action='/actions/{done.action_id}/approve']")
    tag = one(home, f"[data-action='{ids.action}']")
    assert select(tag, "form[action$='/approve']") and select(tag, "form[action$='/reject']")
    assert not select(tag, "[data-testid=review]")


# ── UIX-015 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-015.b")
def test_conversations_from_the_assistant_page(site: Site, ids: Ids) -> None:  # noqa: F811
    client = site.logged_in()
    page = client.get("/assistant").text
    sections = select(page, "[data-assistant-section]")
    last = sections[-1]
    assert attr(last, "data-assistant-section") == "talk"
    assert text(one(last, "h2")) == "Conversations"
    assert "1 conversation" in text(last)
    assert [attr(a, "href") for a in select(last, "a")] == ["/conversations"]
    nav = one(page, "nav[aria-label=Main]")
    assert "Conversations" not in text(nav)
