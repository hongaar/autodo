"""Health page, header indicator and jobs (spec HLT-007, HLT-009, JOB-005)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from markupsafe import escape

from autodo.core.health import HOST_ENCRYPTION_ADVICE, CheckResult, HealthReport, Status
from autodo.ports.jobs import JobStatus
from tests.fixtures.html import attr, one, select, text
from tests.integration.web.conftest import ORIGIN, Site


class FakeHealth:
    """A health factory whose results the test controls, counting how often it runs."""

    def __init__(self, site: Site, *results: CheckResult) -> None:
        self.site = site
        self.results = list(results)
        self.runs = 0

    def __call__(self) -> HealthReport:
        self.runs += 1
        return HealthReport(tuple(self.results), self.site.clock())


MIXED = (
    CheckResult("storage", Status.OK, "local_dir at /state/storage"),
    CheckResult("disk-space", Status.WARN, "/backup: 8.0 GiB free (5%)", "free space"),
    CheckResult("backups", Status.FAIL, "no backup target is set", "set the backup target"),
)


def _with_health(site: Site, *results: CheckResult) -> FakeHealth:
    fake = FakeHealth(site, *results)
    site.health = fake
    return fake


def _indicator(html: str) -> str:
    return text(one(html, "[data-testid=health-indicator] [data-testid=health-summary]"))


def _health_alert(html: str) -> bool:
    return 'data-kind="health"' in html


@pytest.mark.spec("HLT-007.a")
def test_health_page_lists_every_check(site: Site) -> None:
    _with_health(site, *MIXED)
    html = site.logged_in().get("/health").text
    rows = [
        (attr(r, "data-check"), attr(r, "data-status"), text(r))
        for r in select(html, "[data-check]")
    ]
    assert [(name, status) for name, status, _ in rows] == [
        ("storage", "ok"),
        ("disk-space", "warn"),
        ("backups", "fail"),
    ]
    assert "free space" in rows[1][2].lower() and "set the backup target" in rows[2][2].lower()
    assert "Checks ran at 2026-12-01 09:00:00 UTC" in html


@pytest.mark.spec("HLT-007.b")
def test_indicator_and_alert_on_every_page(site: Site) -> None:
    fake = _with_health(site, *MIXED)
    client = site.logged_in()
    for path in ("/", "/settings", "/users", "/audit", "/health"):
        html = client.get(path).text
        assert _indicator(html) == "1 warning, 1 failure", path
        assert _health_alert(html) == (path == "/"), path  # the alert is on Home only
    fake.results = [CheckResult("storage", Status.OK, "fine")]
    html = client.get("/health").text  # recompute now
    html = client.get("/").text
    assert _indicator(html) == "OK"
    assert not _health_alert(html)


@pytest.mark.spec("HLT-007.c")
def test_indicator_refreshes_after_five_minutes(site: Site) -> None:
    fake = _with_health(site, *MIXED)
    client = site.logged_in()
    assert _health_alert(client.get("/").text)
    fake.results = [CheckResult("backups", Status.OK, "fresh")]
    site.clock.advance(minutes=4)
    assert _health_alert(client.get("/").text)  # still the cached result
    runs = fake.runs
    site.clock.advance(minutes=1, seconds=1)
    html = client.get("/").text
    assert fake.runs == runs + 1
    assert _indicator(html) == "OK" and not _health_alert(html)


@pytest.mark.spec("HLT-007.d")
def test_nothing_before_login(site: Site) -> None:
    fake = _with_health(site, *MIXED)
    client = site.client()
    login = client.get("/login").text
    assert "Health" not in login and not _health_alert(login)
    response = client.get("/health")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert fake.runs == 0


@pytest.mark.spec("HLT-007.a")
def test_real_checks_on_the_page(site: Site) -> None:
    html = site.logged_in().get("/health").text
    names = [attr(r, "data-check") for r in select(html, "[data-check]")]
    assert names == ["storage", "backups", "jobs", "disk-space"]


@pytest.mark.spec("HLT-009.a")
def test_host_encryption_advice(site: Site) -> None:
    _with_health(site, CheckResult("storage", Status.OK, "fine"))
    client = site.logged_in()
    html = client.get("/health").text
    assert str(escape(HOST_ENCRYPTION_ADVICE)) in html
    assert "1 ok, 0 warnings, 0 failures" in html
    assert _indicator(client.get("/").text) == "OK"


@pytest.mark.spec("JOB-005.a")
def test_back_up_now(site: Site, tmp_path: Path) -> None:
    if shutil.which("restic") is None:
        pytest.fail("`restic` is required for this test")
    client = site.logged_in()
    instance = site.instance
    instance.backups.set_target("alex", str(tmp_path / "backup"))
    page = client.get("/health").text
    assert "as soon as possible" in text(one(page, "[data-job=backup]"))

    started: list[object] = []
    real = site.context

    def context():
        ctx = real()
        import dataclasses

        return dataclasses.replace(ctx, start_job=started.append)

    site.context = context  # type: ignore[method-assign]
    held = site.client()
    held.cookies.update(client.cookies)
    response = held.post("/jobs/backup/run", headers={"Origin": ORIGIN})
    assert response.status_code == 303 and response.headers["location"] == "/health"
    assert len(started) == 1
    with instance.store.session() as session:  # show it as running while it runs
        run_id = session.start_job_run(
            "backup", "job:backup", instance.instance_id, "user:alex", site.clock()
        )
    assert 'data-status="running"' in held.get("/health").text
    with instance.store.session() as session:
        session.finish_job_run(run_id, JobStatus.SKIPPED, "test", site.clock())
    started[0]()  # type: ignore[operator]
    with instance.store.session() as session:
        runs = [r for r in session.list_job_runs() if r.status is not JobStatus.SKIPPED]
    (run,) = runs
    assert (run.job, run.actor, run.started_by, run.status) == (
        "backup", "job:backup", "user:alex", JobStatus.SUCCEEDED
    )  # fmt: skip
    page = held.get("/health").text
    row = one(page, "[data-job=backup]")
    assert attr(row, "data-status") == "succeeded"
    due = run.started_at.replace(microsecond=0) + __import__("datetime").timedelta(hours=24)
    assert due.strftime("%Y-%m-%d %H:%M UTC") in text(row)
    assert instance.latest_starts()["backup"] == run.started_at


def test_unknown_job_is_not_found(site: Site) -> None:
    client = site.logged_in()
    assert client.post("/jobs/nope/run", headers={"Origin": ORIGIN}).status_code == 404
