"""The autodo.now docs in a real browser (capability site/website, WWW)."""

from __future__ import annotations

import functools
import http.server
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import BrowserContext, Page, expect

from tools.site import Inputs, build

ROOT = Path(__file__).resolve().parents[2]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def site(tmp_path: Path) -> Iterator[str]:
    out = tmp_path / "site"
    build(out, Inputs(sources=ROOT / "site", changelog=None, launcher=tmp_path / "none"))
    handler = functools.partial(_Quiet, directory=str(out))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{server.server_port}"
        server.shutdown()


def _project(page: Page) -> tuple[set[str], set[str]]:
    """The services and volumes of the project file, as someone who copies it gets them."""
    shown = page.locator("pre", has_text="services:").inner_text()
    project = yaml.safe_load(shown)
    used = {v.split(":")[0] for s in project["services"].values() for v in s["volumes"]}
    assert used == set(project["volumes"])
    return set(project["services"]), used


@pytest.mark.spec("WWW-014.a")
def test_the_nas_guide_shows_only_what_you_ticked(site: str, context: BrowserContext) -> None:
    page = context.new_page()
    page.goto(f"{site}/docs/nas/")
    ollama = page.get_by_role("checkbox", name="Ollama")
    bridge = page.get_by_role("checkbox", name="Proton Bridge")
    aside = page.locator("[data-docs-nav]")
    search = page.get_by_role("heading", name="Search by meaning")
    mail = page.get_by_role("heading", name="Connect Proton Mail")

    expect(ollama).to_be_checked()
    expect(bridge).not_to_be_checked()
    expect(search).to_be_visible()
    expect(mail).to_be_hidden()
    expect(aside.locator("a[href='#mail']")).to_be_hidden()
    assert _project(page) == ({"autodo", "ollama"}, {"state", "ollama"})

    bridge.check()
    expect(mail).to_be_visible()
    expect(aside.locator("a[href='#mail']")).to_be_visible()
    assert _project(page) == ({"autodo", "ollama", "bridge"}, {"state", "ollama", "protonmail"})

    bridge.uncheck()
    ollama.uncheck()
    expect(search).to_be_hidden()
    expect(mail).to_be_hidden()
    expect(aside.locator("a[href='#search']")).to_be_hidden()
    assert _project(page) == ({"autodo"}, {"state"})


@pytest.mark.spec("WWW-016.b")
def test_the_nightly_script_opens_and_is_selected_whole(site: str, context: BrowserContext) -> None:
    page = context.new_page()
    page.goto(f"{site}/docs/nas/")
    script = page.locator("details pre")
    expect(script).to_be_hidden()
    page.get_by_text("Show script", exact=True).last.click()
    expect(script).to_be_visible()
    script.click(position={"x": 40, "y": 30})
    selected = page.evaluate("getSelection().toString()")
    assert selected.strip() == (script.text_content() or "").strip()
    assert selected.startswith("#!/bin/sh")
