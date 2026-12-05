"""The version in the UI and What's new after an upgrade (spec REL-001.a, REL-008)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.fixtures.html import attr, one, select, text
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import Site


@pytest.fixture
def v120(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr("autodo.__version__", "1.2.0")
    return "1.2.0"


@pytest.mark.spec("REL-001.a")
def test_the_ui_shows_the_version(site: Site, v120: str) -> None:
    client = site.logged_in()
    link = one(client.get("/").text, "[data-app-version]")
    assert text(link) == f"autodo {v120}"
    assert attr(link, "href") == "/whats-new"
    assert v120 in text(one(client.get("/health").text, "[data-health-version]"))


CHANGELOG = """\
# Changelog

Intro text.

## 1.2.0 (2027-03-01)

### New
- Synthetic entry for one point two.

## 1.1.0 (2027-02-01)

### Fixed
- Synthetic entry for one point one.

## 1.0.0 (2027-01-04)

### New
- Synthetic entry for one point oh.
"""


@pytest.fixture
def changelog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "CHANGELOG.md"
    path.write_text(CHANGELOG, encoding="utf-8")
    monkeypatch.setenv("AUTODO_CHANGELOG", str(path))
    return path


def _saw(site: Site, name: str, version: str) -> None:
    with site.instance.store.session() as session:
        session.set_last_seen_version(name, version)


def _panel_versions(page: str) -> list[str]:
    return [attr(el, "data-release") or "" for el in select(page, "#whats-new [data-release]")]


@pytest.mark.spec("REL-008.a")
def test_whats_new_shows_the_releases_since_last_seen(
    site: Site, v120: str, changelog: Path
) -> None:
    client = site.logged_in()
    _saw(site, "alex", "1.0.0")
    page = client.get("/").text
    assert _panel_versions(page) == ["1.2.0", "1.1.0"]
    assert "Synthetic entry for one point two." in page
    assert "Synthetic entry for one point oh." not in page


@pytest.mark.spec("REL-008.b")
def test_dismissed_stays_dismissed_for_that_user_only(
    site: Site, v120: str, changelog: Path
) -> None:
    alex = site.logged_in("alex")
    sam = site.logged_in("sam")
    _saw(site, "alex", "1.0.0")
    _saw(site, "sam", "1.0.0")
    response = site.post(alex, "/whats-new/dismiss")
    assert response.status_code == 303  # type: ignore[attr-defined]
    assert _panel_versions(alex.get("/").text) == []
    assert site.instance.last_seen_version("alex") == v120
    assert _panel_versions(sam.get("/").text) == ["1.2.0", "1.1.0"]


@pytest.mark.spec("REL-008.c")
def test_nothing_on_a_fresh_install(site: Site, v120: str, changelog: Path) -> None:
    site.logged_in()
    site.instance.add_user("alex", "robin", PASSWORD, PASSWORD)
    assert site.instance.last_seen_version("robin") == v120
    robin = site.logged_in("robin")
    page = robin.get("/").text
    assert _panel_versions(page) == []
    assert not select(page, "#whats-new")


@pytest.mark.spec("REL-008.d")
def test_the_full_changelog_marks_it_seen(site: Site, v120: str, changelog: Path) -> None:
    client = site.logged_in()
    _saw(site, "alex", "1.0.0")
    page = client.get("/whats-new").text
    versions = [
        attr(el, "data-release") for el in select(page, "[data-section=changelog] [data-release]")
    ]
    assert versions == ["1.2.0", "1.1.0", "1.0.0"]
    assert site.instance.last_seen_version("alex") == v120
    assert _panel_versions(client.get("/").text) == []
