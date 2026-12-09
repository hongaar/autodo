"""Cloud storage and job warnings on the dashboard (STO-005.b, STO-012, JOB-004)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from autodo.adapters.state import CloudSettings
from autodo.health import HealthService
from autodo.ports.jobs import JobStatus
from tests.fixtures.html import attr, one, select, text, texts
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


def _connected(site: Site) -> None:
    """Cloud storage counts as connected: settings in /state and sealed credentials present."""
    instance = site.instance
    if not instance.unlocked:
        instance.login("alex", PASSWORD)
    instance.set_cloud(CloudSettings("google_drive", "alex@example.com"))
    instance.cloud.credentials_file.parent.mkdir(parents=True, exist_ok=True)
    instance.cloud.credentials_file.write_bytes(b"synthetic")


def _fresh(site: Site) -> None:
    _connected(site)
    _record(site, "sync", JobStatus.SUCCEEDED, timedelta(hours=2))


@pytest.mark.spec("STO-012.a")
def test_sync_too_old_or_missing(site: Site) -> None:
    _connected(site)
    client = site.logged_in()
    assert "Nothing has been synced to cloud storage yet." in _warnings(client.get("/").text)
    for path in ("/settings", "/users", "/audit"):  # Home only; the status button shows it
        assert _warnings(client.get(path).text) == [], path
    _record(site, "sync", JobStatus.SUCCEEDED, timedelta(hours=50))
    texts = _warnings(client.get("/").text)
    assert any(
        t.startswith("The last successful sync to cloud storage was at") and "50 hours ago" in t
        for t in texts
    )
    assert 'role="alert"' in client.get("/").text


@pytest.mark.spec("JOB-004.c")
def test_a_removed_jobs_old_failure_is_not_shown(site: Site) -> None:
    _fresh(site)
    site.health = HealthService(site.instance).run
    client = site.logged_in()
    before = _indicator(client.get("/").text)
    _record(site, "drill", JobStatus.FAILED, timedelta(days=1), "object objects/aa/x is missing")
    html = client.get("/").text
    assert select(html, "[data-section=attention] [data-kind=job]") == []
    assert not any("drill" in t for t in _warnings(html))
    assert _indicator(html) == before  # the old drill run isn't counted
    with site.instance.store.session() as s:
        assert [r.job for r in s.list_job_runs()].count("drill") == 1


def test_everything_fresh(site: Site) -> None:
    _fresh(site)
    client = site.logged_in()
    html = client.get("/").text
    assert _warnings(html) == []
    assert 'data-section="attention"' not in html


@pytest.mark.spec("JOB-004.a")
def test_failed_job_warning(site: Site) -> None:
    _fresh(site)
    _record(site, "sync", JobStatus.FAILED, timedelta(minutes=5), "Google Drive answered 503")
    client = site.logged_in()
    texts = _warnings(client.get("/").text)
    assert len(texts) == 1
    assert texts[0].startswith("Sync to cloud storage (sync) failed at")
    assert "Google Drive answered 503" in texts[0]


def test_login_page_shows_no_warnings(site: Site) -> None:
    assert 'data-section="attention"' not in site.client().get("/login").text


@pytest.mark.spec("STO-005.b", "JOB-004.a")
def test_warnings_only_on_home(site: Site) -> None:
    _record(site, "ingest", JobStatus.FAILED, timedelta(minutes=5), "inbox unreadable")
    client = site.logged_in()
    home = client.get("/").text
    assert len(_warnings(home)) >= 2  # no cloud storage, and the failed job
    assert 'id="attention"' in home and "Needs attention" in home
    for path in ("/users", "/settings", "/health", "/settings/cloud"):
        html = client.get(path).text
        assert _warnings(html) == [], path
        assert 'data-section="attention"' not in html, path


@pytest.mark.spec("JOB-004.b")
def test_each_warning_links_to_its_fix(site: Site) -> None:
    _fresh(site)
    _record(site, "sync", JobStatus.FAILED, timedelta(minutes=5), "Google Drive answered 503")
    _record(site, "llm.evals", JobStatus.FAILED, timedelta(minutes=5), "no model answered")
    _record(site, "memory-update", JobStatus.FAILED, timedelta(minutes=5), "synthetic failure")
    html = site.logged_in().get("/").text
    links = {
        attr(item, "data-job"): attr(one(item, "[data-testid=warning-fix]"), "href")
        for item in select(html, "[data-section=attention] [data-kind=job]")
    }
    assert links == {
        "sync": "/settings/cloud",
        "llm.evals": "/scores",
        "memory-update": "/health#job-memory-update",
    }


@pytest.mark.spec("STO-012.a", "JOB-004.a")
def test_status_button_counts_them_on_every_page(site: Site) -> None:
    _record(site, "ingest", JobStatus.FAILED, timedelta(minutes=5), "synthetic failure")
    site.health = HealthService(site.instance).run
    client = site.logged_in()
    for path in ("/", "/users", "/settings"):
        indicator = _indicator(client.get(path).text)
        assert "failure" in indicator, (path, indicator)


LONG = "the cloud folder can't be reached: " + "synthetic detail " * 15


@pytest.mark.spec("JOB-006.a")
def test_one_failing_sync_is_one_warning(site: Site) -> None:
    _connected(site)
    _record(site, "sync", JobStatus.FAILED, timedelta(minutes=3), LONG)
    _record(site, "search-embed", JobStatus.FAILED, timedelta(minutes=5), LONG)
    html = site.logged_in().get("/").text
    [item] = select(html, "[data-section=attention] [data-kind]")
    assert attr(item, "data-job") == "sync" and attr(item, "data-also") == "search-embed"
    [shown] = texts(item, "[data-testid=warning-text]")
    assert shown.startswith("Sync to cloud storage (sync) failed at") and shown.endswith("…")
    assert len(shown) <= 160
    assert texts(item, "[data-testid=same-reason]") == [
        "Prepare search by meaning failed for the same reason."
    ]
    [full] = select(item, "[data-testid=full-text]")
    assert " ".join(LONG.split()) in " ".join(text(full).split())
    assert "Nothing has been synced" not in html


@pytest.mark.spec("BRF-003.b")
def test_a_failed_job_is_not_listed_twice(site: Site) -> None:
    _fresh(site)
    _record(site, "sync", JobStatus.FAILED, timedelta(minutes=3), "Google Drive answered 503")
    html = site.logged_in().get("/").text
    assert len(select(html, "[data-section=attention] [data-job=sync]")) == 1
    assert 'id="behind"' not in html
    assert "Everything is reachable and up to date" in texts(html, "[data-testid=quiet]")[0]


EXPIRED = "the Google sign-in has expired; sign in again (Settings, Cloud storage)"


def _expired_sync(site: Site) -> None:
    """Connected fake Google Drive whose sign-in expired, and a sync and an embed that failed."""
    from tests.fixtures.cloud import fake_google

    instance = site.instance
    if not instance.unlocked:
        instance.login("alex", PASSWORD)
    instance.cloud.start("google_drive", "alex")
    while not instance.cloud.poll():
        pass
    google = fake_google(instance)
    google.access_token = "ya29.another"  # noqa: S105 - synthetic
    google.refresh_token = "1//revoked"  # noqa: S105 - synthetic
    instance.cloud._backend = None  # pyright: ignore[reportPrivateUsage] - as after a restart
    _record(site, "sync", JobStatus.FAILED, timedelta(minutes=3), EXPIRED)
    _record(site, "search-embed", JobStatus.FAILED, timedelta(minutes=5), EXPIRED)
    _record(site, "drill", JobStatus.FAILED, timedelta(days=9), "object objects/aa/x is missing")
    site.health = HealthService(instance).run


@pytest.mark.spec("HLT-011.a")
def test_one_failing_sync_on_system_status(site: Site) -> None:
    _expired_sync(site)
    html = site.logged_in().get("/health").text
    for check in ("cloud-storage", "storage"):
        [row] = select(html, f"[data-check={check}]")
        assert attr(row, "data-status") == "fail", check
        assert any(
            "The latest sync failed, see Sync to cloud storage" in line
            for line in texts(row, "[data-check-line]")
        ), check
        assert select(row, "[data-check-hint]") == [], check
    assert html.count("The Google sign-in has expired") == 1
    [embed] = select(html, "[data-job=search-embed]")
    assert attr(one(embed, "[data-same-as]"), "data-same-as") == "sync"
    assert "Failed for the same reason as Sync to cloud storage." in text(embed)
    assert select(html, "[data-job=drill]") == []


@pytest.mark.spec("HLT-011.b")
def test_no_alert_for_a_failure_already_listed(site: Site) -> None:
    _expired_sync(site)
    html = site.logged_in().get("/").text
    assert [attr(i, "data-job") for i in select(html, "[data-section=attention] [data-kind]")] == [
        "sync"
    ]
    assert 'data-kind="health"' not in html
