"""Backup, drill and job warnings on the dashboard (backup-restore BAK-007, jobs JOB-004)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from autodo.health import HealthService
from autodo.ports.jobs import JobStatus
from tests.fixtures.html import attr, one, select, texts
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import Site
from tests.integration.web.test_health_page import _indicator


@pytest.fixture(autouse=True)
def _no_health_checks(site: Site) -> None:
    site.health = None  # only the job warnings matter here


def _record(site: Site, job: str, status: JobStatus, ago: timedelta, message: str = "") -> None:
    at = site.clock() - ago
    instance = site.instance
    if not instance.unlocked:
        instance.login("alex", PASSWORD)
    with instance.store.session() as s:
        run = s.start_job_run(job, f"job:{job}", instance.instance_id, None, at)
        s.finish_job_run(run, status, message, at)


def _warnings(html: str) -> list[str]:
    return texts(html, "[data-section=attention] [data-kind] [data-testid=warning-text]")


def _fresh(site: Site) -> None:
    _record(site, "backup", JobStatus.SUCCEEDED, timedelta(hours=2))
    _record(site, "drill", JobStatus.SUCCEEDED, timedelta(days=3))


@pytest.mark.spec("BAK-007.a")
def test_backup_too_old_or_missing(site: Site) -> None:
    client = site.logged_in()
    assert "No backup has ever succeeded." in _warnings(client.get("/").text)
    for path in ("/settings", "/users", "/audit"):  # Home only; the status button shows it
        assert _warnings(client.get(path).text) == [], path
    _record(site, "backup", JobStatus.SUCCEEDED, timedelta(hours=50))
    texts = _warnings(client.get("/").text)
    assert any(
        t.startswith("The last successful backup was at") and "50 hours ago" in t for t in texts
    )
    assert 'role="alert"' in client.get("/").text


@pytest.mark.spec("BAK-007.b")
def test_drill_failed_or_overdue(site: Site) -> None:
    _record(site, "backup", JobStatus.SUCCEEDED, timedelta(hours=2))
    _record(site, "drill", JobStatus.SUCCEEDED, timedelta(days=40))
    client = site.logged_in()
    assert any(
        "No restore drill succeeded in the last 35 days" in t
        for t in _warnings(client.get("/").text)
    )
    _record(site, "drill", JobStatus.SUCCEEDED, timedelta(days=2))
    _record(site, "drill", JobStatus.FAILED, timedelta(days=1), "restic check failed: pack damaged")
    texts = _warnings(client.get("/").text)
    assert texts == [next(t for t in texts if t.startswith("Restore drill (drill) failed at"))]
    assert "restic check failed: pack damaged" in texts[0]


@pytest.mark.spec("BAK-007.c")
def test_everything_fresh(site: Site) -> None:
    _fresh(site)
    client = site.logged_in()
    html = client.get("/").text
    assert _warnings(html) == []
    assert 'data-section="attention"' not in html


@pytest.mark.spec("JOB-004.a")
def test_failed_job_warning(site: Site) -> None:
    _fresh(site)
    _record(site, "backup-check", JobStatus.FAILED, timedelta(minutes=5), "repository unreachable")
    client = site.logged_in()
    texts = _warnings(client.get("/").text)
    assert len(texts) == 1
    assert texts[0].startswith("Backup check (backup-check) failed at")
    assert "repository unreachable" in texts[0]
    assert not any("drill" in t for t in texts)


def test_login_page_shows_no_warnings(site: Site) -> None:
    assert 'data-section="attention"' not in site.client().get("/login").text


@pytest.mark.spec("BAK-007.a", "JOB-004.a")
def test_warnings_only_on_home(site: Site) -> None:
    _record(site, "backup-check", JobStatus.FAILED, timedelta(minutes=5), "repository unreachable")
    client = site.logged_in()
    home = client.get("/").text
    assert len(_warnings(home)) >= 2  # no backup yet, and the failed check
    assert 'id="attention"' in home and "Needs attention" in home
    for path in ("/users", "/settings", "/health", "/settings/backups"):
        html = client.get(path).text
        assert _warnings(html) == [], path
        assert 'data-section="attention"' not in html, path


@pytest.mark.spec("JOB-004.b")
def test_each_warning_links_to_its_fix(site: Site) -> None:
    _fresh(site)
    _record(site, "backup-check", JobStatus.FAILED, timedelta(minutes=5), "repository unreachable")
    _record(site, "llm.evals", JobStatus.FAILED, timedelta(minutes=5), "no model answered")
    _record(site, "memory-update", JobStatus.FAILED, timedelta(minutes=5), "synthetic failure")
    html = site.logged_in().get("/").text
    links = {
        attr(item, "data-job"): attr(one(item, "[data-testid=warning-fix]"), "href")
        for item in select(html, "[data-section=attention] [data-kind=job]")
    }
    assert links == {
        "backup-check": "/settings/backups",
        "llm.evals": "/scores",
        "memory-update": "/health#job-memory-update",
    }


@pytest.mark.spec("BAK-007.a", "BAK-007.b", "JOB-004.a")
def test_status_button_counts_them_on_every_page(site: Site) -> None:
    _record(site, "ingest", JobStatus.FAILED, timedelta(minutes=5), "synthetic failure")
    site.health = HealthService(site.instance).run
    client = site.logged_in()
    for path in ("/", "/users", "/settings"):
        indicator = _indicator(client.get(path).text)
        assert "failure" in indicator, (path, indicator)
