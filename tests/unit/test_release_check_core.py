"""Which listed release is newer than the running one (REL-019.a, REL-019.b, REL-021.a)."""

from __future__ import annotations

import pytest

from autodo.core.release import InvalidVersionError, Version, newer_release


@pytest.mark.spec("REL-019.a")
def test_a_newer_stable_release_is_found() -> None:
    assert newer_release(Version.parse("1.1.0"), "1.2.0", "stable") == Version.parse("1.2.0")


@pytest.mark.spec("REL-019.b")
@pytest.mark.parametrize("listed", ["1.2.0", "1.1.0"])
def test_up_to_date(listed: str) -> None:
    assert newer_release(Version.parse("1.2.0"), listed, "stable") is None


@pytest.mark.spec("REL-021.a")
def test_a_release_candidate_follows_next() -> None:
    running = Version.parse("1.2.0-rc.1")
    assert running.channel == "next"
    assert newer_release(running, "1.2.0-rc.2", "next") == Version.parse("1.2.0-rc.2")
    assert newer_release(running, "1.1.0", "stable") is None


@pytest.mark.spec("REL-019.c")
@pytest.mark.parametrize(("listed", "channel"), [("latest", "stable"), ("1.3.0-rc.1", "stable")])
def test_a_listed_version_that_does_not_fit_is_refused(listed: str, channel: str) -> None:
    with pytest.raises(InvalidVersionError):
        newer_release(Version.parse("1.1.0"), listed, channel)
