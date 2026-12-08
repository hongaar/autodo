"""The release check in the web UI (platform/releases).

REL-017.a to .c, REL-019.d, REL-020.a, REL-021.b. autodo.now is a recording stand-in; every
version is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.instance import Instance
from autodo.ports.jobs import JobStatus
from tests.fixtures.html import attr, one, select, text
from tests.fixtures.instance import PASSWORD, Clock, claim, new_instance
from tests.fixtures.releases import Network, feed, releases_json
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN}, follow_redirects=False)


@pytest.fixture
def network() -> Network:
    return Network().serve(releases_json("1.2.0", "1.3.0-rc.1"))


@pytest.fixture
def site(tmp_path: Path, network: Network, monkeypatch: pytest.MonkeyPatch) -> Iterator[Site]:
    """A claimed instance on 1.1.0 with users ``alex`` and ``sam``; the check is unanswered."""
    monkeypatch.setattr("autodo.__version__", "1.1.0")
    claimed = claim(tmp_path / "state", release_feed=feed(network))
    claimed.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    s = _site(claimed.instance, claimed.clock, claimed.recovery_key)
    yield s
    claimed.instance.close()


def updates(client: TestClient) -> Any:
    return one(client.get("/settings/computer").text, "#updates")


# ── the setup step (REL-017) ────────────────────────────────────────────────
@pytest.mark.spec("REL-017.a")
def test_asked_during_setup(tmp_path: Path, network: Network) -> None:
    clock = Clock()
    instance: Instance = new_instance(tmp_path / "fresh", clock, release_feed=feed(network))
    s = _site(instance, clock)
    try:
        client = s.client()
        assert post(client, "/setup", token=s.setup.issue()).status_code == 303
        assert post(client, "/setup/machine", name="alex-laptop").status_code == 303
        made = post(client, "/setup/user", username="alex", password=PASSWORD, password2=PASSWORD)
        assert made.status_code == 303
        groups = [text(g) for g in select(client.get("/setup").text, "[data-testid=key-group]")]
        assert post(client, "/setup/confirm", last_group=groups[-1]).status_code == 303
        skipped = post(client, "/settings/cloud/skip", understood="on")
        assert skipped.headers["location"] == "/welcome/updates"
        page = client.get("/welcome/updates").text
        step = one(page, "[data-step=updates]")
        assert "autodo.now" in text(step) and "sends nothing about you" in text(step)
        assert one(step, "input[data-choice=on]").get("checked") is not None
        assert one(step, "input[data-choice=off]").get("checked") is None
        assert network.requests == []
    finally:
        instance.close()


@pytest.mark.spec("REL-017.b")
def test_keep_on_is_audited_and_declares_the_host(site: Site, network: Network) -> None:
    client = site.logged_in()
    kept = post(client, "/welcome/updates", check="on")
    assert kept.headers["location"] == "/"
    assert "alex switched the release check on during setup" in client.get("/audit").text
    hosts = [text(li) for li in select(client.get("/connections").text, "[data-host]")]
    assert "autodo.now: Release check" in hosts
    line = one(client.get("/settings").text, "[data-settings-page=computer] [data-release-state]")
    assert text(line).startswith("release check on")
    assert len(network.requests) == 1  # the first check ran
    assert client.get("/welcome/updates").headers["location"] == "/"  # asked once


@pytest.mark.spec("REL-017.c")
def test_turn_off(site: Site, network: Network) -> None:
    client = site.logged_in("sam")
    post(client, "/welcome/updates", check="off")
    assert "sam switched the release check off during setup" in client.get("/audit").text
    assert attr(updates(client), "data-enabled") == "false"
    hosts = [attr(li, "data-host") for li in select(client.get("/connections").text, "[data-host]")]
    assert "autodo.now" not in hosts
    post(client, "/settings/updates", enabled="on")
    post(client, "/settings/updates", enabled="")
    assert client.get("/audit").text.count("sam switched the release check off") == 2
    assert len(network.requests) == 1  # only while it was on


@pytest.mark.spec("REL-017.d")
def test_not_answered_shows_off(site: Site, network: Network) -> None:
    section = updates(site.logged_in())
    assert attr(section, "data-enabled") == "false"
    assert one(section, "[data-release-outcome=unanswered]") is not None
    assert network.requests == []


# ── Check now (REL-019) ─────────────────────────────────────────────────────
@pytest.mark.spec("REL-019.a", "REL-019.d")
def test_check_now(site: Site, network: Network) -> None:
    client = site.logged_in()
    site.instance.release_check.set_enabled("alex", True)
    response = post(client, "/settings/updates/check")
    assert response.headers["location"] == "/settings/computer#updates"
    assert len(network.requests) == 1
    section = updates(client)
    assert attr(one(section, "[data-release-available]"), "data-release-available") == "1.2.0"
    assert "2026-12-01 09:00 UTC" in text(section)
    latest = site.instance.histories()["release-check"].latest
    assert latest is not None and latest.status is JobStatus.SUCCEEDED
    assert latest.started_by == "user:alex"


@pytest.mark.spec("REL-019.b")
def test_up_to_date_is_shown(site: Site, network: Network) -> None:
    client = site.logged_in()
    site.instance.release_check.set_enabled("alex", True)
    network.serve(releases_json("1.1.0"))
    post(client, "/settings/updates/check")
    shown = one(updates(client), "[data-release-outcome=up-to-date]")
    assert "Up to date" in text(shown) and "2026-12-01 09:00 UTC" in text(shown)


@pytest.mark.spec("REL-018.d")
def test_a_development_build_says_so(
    site: Site, network: Network, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("autodo.__version__", "0.0.0")
    client = site.logged_in()
    site.instance.release_check.set_enabled("alex", True)
    section = updates(client)
    assert "development build is not checked" in text(one(section, "[data-release-outcome]"))
    assert select(section, "[data-testid=release-check-now]") == []
    assert network.requests == []


@pytest.mark.spec("REL-019.c")
def test_a_failed_check_is_shown(site: Site, network: Network) -> None:
    client = site.logged_in()
    site.instance.release_check.set_enabled("alex", True)
    network.serve(b"not json")
    post(client, "/settings/updates/check")
    failed = one(updates(client), "[data-release-outcome=failed]")
    assert "not valid JSON" in text(one(failed, "[data-reason]"))


# ── the notice (REL-020) ────────────────────────────────────────────────────
@pytest.mark.spec("REL-020.a", "REL-020.b")
def test_the_notice_on_home(site: Site) -> None:
    site.instance.release_check.set_enabled("alex", True)
    site.instance.run_job("release-check", started_by="user:alex")
    alex = site.logged_in()
    notice = one(alex.get("/").text, "[data-section=new-release]")
    assert "autodo 1.2.0 is available" in text(notice)
    assert attr(one(notice, "a[data-changelog]"), "href") == "https://autodo.now/changelog/#v1.2.0"
    assert text(one(notice, "[data-upgrade]")) == "autodo upgrade"
    assert post(alex, "/release-notice/dismiss").headers["location"] == "/"
    assert select(alex.get("/").text, "[data-section=new-release]") == []
    sam = site.logged_in("sam")
    assert select(sam.get("/").text, "[data-section=new-release]") != []


@pytest.mark.spec("REL-020.c")
def test_turning_it_off_hides_the_notice(site: Site) -> None:
    site.instance.release_check.set_enabled("alex", True)
    site.instance.run_job("release-check", started_by="user:alex")
    client = site.logged_in()
    post(client, "/settings/updates", enabled="")
    assert select(client.get("/").text, "[data-section=new-release]") == []
    assert select(updates(client), "[data-release-available]") == []


# ── the channel (REL-021) ───────────────────────────────────────────────────
@pytest.mark.spec("REL-021.b")
def test_picking_a_channel_on_the_page(site: Site) -> None:
    client = site.logged_in()
    assert attr(one(updates(client), "[data-release-channel]"), "data-release-channel") == "stable"
    assert post(client, "/settings/updates/channel", channel="next").status_code == 303
    assert attr(one(updates(client), "[data-release-channel]"), "data-release-channel") == "next"
    assert "alex set the release check channel to next" in client.get("/audit").text
    assert post(client, "/settings/updates/channel", channel="nightly").status_code == 400
