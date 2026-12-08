"""The release check on an instance (platform/releases, REL-017 to REL-021).

REL-017.d, REL-018.b, REL-018.d, REL-019.a to .c, REL-020.b, REL-020.c, REL-021.b. autodo.now is
a recording stand-in; every version is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import httpx2
import pytest

from autodo.instance import Instance
from autodo.ports.jobs import JobStatus
from autodo.release_check import JOB
from tests.fixtures.instance import Claimed, claim
from tests.fixtures.releases import Network, feed, releases_json


@dataclass
class Rc:
    claimed: Claimed
    network: Network

    @property
    def instance(self) -> Instance:
        return self.claimed.instance

    def run(self) -> tuple[JobStatus, str]:
        done = self.instance.run_job(JOB, started_by="user:alex")
        return done.status, done.message

    def events(self) -> list[str]:
        with self.instance.store.session() as session:
            return [e.summary for e in session.list_events(0, 200)]


@pytest.fixture
def rc(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Rc]:
    monkeypatch.setattr("autodo.__version__", "1.1.0")
    network = Network().serve(releases_json("1.2.0", "1.3.0-rc.1"))
    claimed = claim(tmp_path / "state", release_feed=feed(network))
    claimed.instance.add_user("alex", "sam", "correct horse battery", "correct horse battery")
    try:
        yield Rc(claimed, network)
    finally:
        claimed.instance.close()


# ── the setting (REL-017, REL-018) ──────────────────────────────────────────
@pytest.mark.spec("REL-017.d", "REL-018.b")
def test_unanswered_sends_nothing(rc: Rc) -> None:
    check = rc.instance.release_check
    assert not check.answered() and not check.enabled()
    assert JOB not in rc.instance.job_intervals()
    rc.claimed.clock.advance(days=2)
    assert rc.run() == (JobStatus.SKIPPED, "the release check is off")
    assert check.notice("alex") is None
    assert rc.network.requests == []


@pytest.mark.spec("REL-018.b")
def test_nothing_is_sent_while_off(rc: Rc) -> None:
    rc.instance.release_check.set_enabled("alex", False)
    assert JOB not in rc.instance.job_intervals()
    assert rc.run()[0] is JobStatus.SKIPPED
    assert rc.network.requests == []


@pytest.mark.spec("REL-018.d")
def test_an_unreleased_build_never_checks(rc: Rc, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("autodo.__version__", "0.0.0")
    rc.instance.release_check.set_enabled("alex", True)
    assert rc.run() == (JobStatus.SKIPPED, "a development build is not checked")
    assert rc.network.requests == []


# ── checking (REL-019) ──────────────────────────────────────────────────────
@pytest.mark.spec("REL-019.a")
def test_a_newer_release_is_kept(rc: Rc) -> None:
    check = rc.instance.release_check
    check.set_enabled("alex", True)
    assert rc.instance.job_intervals()[JOB] == timedelta(0)  # at start
    assert rc.run() == (JobStatus.SUCCEEDED, "autodo 1.2.0 is available on stable")
    assert rc.instance.job_intervals()[JOB] == timedelta(hours=24)  # then daily
    found = check.result()
    assert (found.available, found.changelog) == ("1.2.0", "https://autodo.now/changelog/#v1.2.0")
    assert found.checked_at == rc.claimed.clock.now and found.ok
    assert len(rc.network.requests) == 1
    assert "alex switched the release check on" in rc.events()


@pytest.mark.spec("REL-019.b")
def test_up_to_date(rc: Rc) -> None:
    rc.network.serve(releases_json("1.1.0"))
    rc.instance.release_check.set_enabled("alex", True)
    assert rc.run() == (JobStatus.SUCCEEDED, "autodo 1.1.0 is up to date on stable")
    assert rc.instance.release_check.result().available is None


@pytest.mark.spec("REL-019.c")
@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        (httpx2.Response(500), "autodo.now answered with HTTP status 500"),
        (releases_json("newest"), "autodo.now lists “newest”, not a release version for stable"),
    ],
)
def test_a_failed_check_keeps_the_earlier_result(
    rc: Rc, answer: httpx2.Response | bytes, reason: str
) -> None:
    check = rc.instance.release_check
    check.set_enabled("alex", True)
    rc.run()
    rc.network.serve(answer)
    rc.claimed.clock.advance(hours=1)
    assert rc.run() == (JobStatus.FAILED, reason)
    found = check.result()
    assert not found.ok and found.reason == reason and found.available == "1.2.0"
    assert found.checked_at == rc.claimed.clock.now
    assert len(rc.network.requests) == 2
    # not retried in a loop: the job is next due a day after its latest start
    assert rc.instance.job_intervals()[JOB] == timedelta(hours=24)


# ── the notice (REL-020) ────────────────────────────────────────────────────
@pytest.mark.spec("REL-020.b")
def test_dismissed_per_user_and_version(rc: Rc) -> None:
    check = rc.instance.release_check
    check.set_enabled("alex", True)
    rc.run()
    check.dismiss("alex")
    assert check.notice("alex") is None
    notice = check.notice("sam")
    assert notice is not None and notice.available == "1.2.0"
    rc.network.serve(releases_json("1.3.0"))
    rc.run()
    for user in ("alex", "sam"):
        later = check.notice(user)
        assert later is not None and later.available == "1.3.0"


@pytest.mark.spec("REL-020.c")
def test_turning_the_check_off_clears_it(rc: Rc) -> None:
    check = rc.instance.release_check
    check.set_enabled("alex", True)
    rc.run()
    check.set_enabled("sam", False)
    assert check.notice("alex") is None and check.notice("sam") is None
    assert check.result().available is None and check.result().checked_at is None
    assert "sam switched the release check off" in rc.events()


# ── the channel (REL-021) ───────────────────────────────────────────────────
@pytest.mark.spec("REL-021.a")
def test_the_channel_defaults_to_the_running_version(
    rc: Rc, monkeypatch: pytest.MonkeyPatch
) -> None:
    check = rc.instance.release_check
    assert check.channel() == "stable"
    monkeypatch.setattr("autodo.__version__", "1.2.0-rc.1")
    rc.network.serve(releases_json("1.1.0", "1.2.0-rc.2"))
    assert check.channel() == "next"
    check.set_enabled("alex", True)
    assert rc.run() == (JobStatus.SUCCEEDED, "autodo 1.2.0-rc.2 is available on next")


@pytest.mark.spec("REL-021.b")
def test_picking_a_channel(rc: Rc) -> None:
    check = rc.instance.release_check
    rc.network.serve(releases_json("1.1.0", "1.2.0-rc.1"))
    check.set_enabled("alex", True)
    rc.run()
    assert check.result().available is None
    check.set_channel("alex", "next")
    rc.run()
    assert check.result().available == "1.2.0-rc.1"
    assert "alex set the release check channel to next" in rc.events()
    check.set_channel("alex", "stable")
    assert check.result().available is None
