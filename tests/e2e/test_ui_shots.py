"""Screenshots of the page inventory, for reviewing the design against docs/ui.md (not a check).

Skipped unless ``UI_SHOTS`` names a folder. Use ``scripts/ui shots`` (spec DEV-005)::

    scripts/ui shots                     every page, desktop and phone, light and dark
    scripts/ui shots home health --dark --phone

It writes ``<page>-<desktop|phone>-<light|dark>.png`` and prints each path, using the synthetic
data of ``tests/fixtures/ui_pages.py``.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from playwright.sync_api import Browser

from tests.e2e.test_ui_browser import log_in, new_context, ui_live  # noqa: F401
from tests.fixtures.ui_pages import Ids, inventory
from tests.integration.web.conftest import Site
from tools.ui_preview import SCHEMES, SIZES, shot_plan

TARGET = os.environ.get("UI_SHOTS", "")
VIEWPORTS = {"desktop": {"width": 1280, "height": 860}, "phone": {"width": 390, "height": 844}}


def _listed(name: str, default: tuple[str, ...]) -> list[str]:
    raw = os.environ.get(name, "")
    return [v for v in raw.split(",") if v] or list(default)


@pytest.mark.skipif(not TARGET, reason="set UI_SHOTS to a folder to take screenshots")
def test_screenshots(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:  # noqa: F811
    url, _, ids = ui_live
    out = Path(TARGET)
    out.mkdir(parents=True, exist_ok=True)
    plan = shot_plan(
        inventory(ids),
        _listed("UI_SHOTS_PAGES", ()),
        _listed("UI_SHOTS_SCHEMES", SCHEMES),
        _listed("UI_SHOTS_SIZES", SIZES),
    )
    assert plan, "no page matches; names look like home, settings, scopes-1"
    for size in dict.fromkeys(s.size for s in plan):
        for scheme in dict.fromkeys(s.scheme for s in plan if s.size == size):
            context = new_context(browser, color_scheme=scheme, viewport=VIEWPORTS[size])
            page = log_in(context, url)
            for shot in (s for s in plan if s.size == size and s.scheme == scheme):
                page.goto(url + shot.path)
                page.screenshot(path=str(out / shot.file), full_page=True)
                print(out / shot.file)
            context.close()
