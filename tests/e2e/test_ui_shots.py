"""``scripts/ui shots`` against the built app with the synthetic world (platform/dev-loop DEV-005).
Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from tests.e2e.test_app import App
from tests.e2e.test_app import app as app  # the fixture, used by name
from tests.fixtures.instance import PASSWORD
from tools.ui_preview import parse_shots, take


@pytest.mark.spec("DEV-005.a")
def test_narrowed_screenshots_are_written(
    app: App, browser: Browser, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "shots"
    args = parse_shots(["today", "--dark", "--phone", "--out", str(out)])
    written = take(args.plan, args.out, app.url, "alex", PASSWORD, browser)
    assert [p.name for p in out.iterdir()] == ["today-phone-dark.png"]
    assert written == [out / "today-phone-dark.png"]
    assert capsys.readouterr().out.strip() == str(out / "today-phone-dark.png")
