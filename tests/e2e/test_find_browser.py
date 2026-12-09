"""Find or ask in a real browser: the happy path from a word to a question (SRH-017.a).

The instance holds the synthetic world, one paper, and a fake model for ``chat.respond``.
Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, expect

from autodo.adapters.web.app import HERE, create_web_app
from autodo.adapters.web.server import build_server
from tests.e2e.test_next_app import PHONE, App, log_in, new_context
from tests.fixtures.llm import make_rig
from tests.fixtures.ports import serving
from tests.fixtures.search import Searching
from tests.integration.web.conftest import _site  # pyright: ignore[reportPrivateUsage]
from tools.world import fill, load


def answer(reply: str, *calls: tuple[str, dict[str, Any]], **more: Any) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": 0.9,
        **more,
    }


@pytest.fixture
def app(tmp_path: Path) -> Iterator[App]:
    if not (HERE / "next" / "index.html").is_file():
        pytest.fail("the new app is not built: run `npm run build` in frontend/")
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
    site = _site(rig.instance, rig.claimed.clock)
    context = dataclasses.replace(site.context(), next_ui=True)
    files = site.tls.files
    server = build_server(
        create_web_app(context), "127.0.0.1", 0, files.server_cert, files.server_key, quiet=True
    )
    try:
        with serving(server) as port:
            yield App(f"https://127.0.0.1:{port}", site)
    finally:
        rig.instance.close()


@pytest.mark.spec("SRH-017.a")
def test_from_a_word_to_a_question(app: App, browser: Browser) -> None:
    context = new_context(browser, viewport=PHONE)
    page = log_in(context, app.url)
    page.get_by_role("searchbox", name="Find or ask").fill("eneco")
    page.get_by_role("searchbox", name="Find or ask").press("Enter")
    page.wait_for_url("**/next/find?q=eneco")
    field = page.get_by_role("searchbox", name="Find or ask")
    expect(page.get_by_role("heading", name="People and things")).to_be_visible()
    expect(page.get_by_role("heading", name="Papers")).to_be_visible()
    expect(page.get_by_text("Ask me this as a question")).to_have_count(0)
    field.fill("energy this year")
    expect(page.get_by_text("Ask me this as a question")).to_be_visible()
    page.get_by_role("button", name="Ask", exact=True).click()
    expect(page.get_by_text("You spent € 1.612,40 on energy so far this year.")).to_be_visible()
    sources = page.locator("[data-sources]")
    expect(sources.get_by_role("link", name="Eneco, bill for November")).to_be_visible()
    context.close()
