"""Versions, channels and the CLI version (REL-001.b, REL-002)."""

from __future__ import annotations

from importlib.metadata import version

import pytest

from autodo import cli
from autodo.core.release import NEXT, STABLE, InvalidVersionError, Version, newer_than, sections

CHANGELOG = """# Changelog

## 1.2.0 (2027-01-10)

### New
- Two.

## 1.1.0 (2026-12-20)

### Fixed
- One.

## 1.0.0 (2026-12-10)

### New
- First.
"""


@pytest.mark.spec("REL-002.a")
def test_stable_version() -> None:
    v = Version.parse("1.2.0")
    assert v.channel == STABLE
    assert str(v) == "1.2.0"


@pytest.mark.spec("REL-002.b")
def test_release_candidate() -> None:
    rc2 = Version.parse("1.0.0-rc.2")
    assert rc2.channel == NEXT
    assert Version.parse("1.0.0-rc.1") < rc2 < Version.parse("1.0.0")
    assert rc2.base == Version.parse("1.0.0")
    assert Version.parse("0.9.9") < Version.parse("1.0.0-rc.1")
    assert str(rc2) == "1.0.0-rc.2"


@pytest.mark.spec("REL-002.c")
@pytest.mark.parametrize("text", ["1.2", "v1.2.0", "1.2.0-beta.1", "1.2.0-rc.0", "01.2.0", ""])
def test_other_versions_are_refused(text: str) -> None:
    with pytest.raises(InvalidVersionError, match=r"X\.Y\.Z \(stable\) or X\.Y\.Z-rc\.N"):
        Version.parse(text)


def test_changelog_sections() -> None:
    found = sections(CHANGELOG)
    assert [str(s.version) for s in found] == ["1.2.0", "1.1.0", "1.0.0"]
    assert found[1].body == "### Fixed\n- One."
    seen = newer_than(CHANGELOG, Version.parse("1.0.0"), Version.parse("1.2.0"))
    assert [str(s.version) for s in seen] == ["1.2.0", "1.1.0"]


@pytest.mark.spec("REL-001.b")
def test_cli_prints_the_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--version"]) == 0
    assert capsys.readouterr().out == f"autodo {version('autodo')}\n"
