"""The Cloud storage page, the setup step and its warnings (CFG-006, STO-004.b, STO-005)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from autodo.core import generations
from autodo.ports.jobs import JobStatus
from tests.fixtures.cloud import fake_google
from tests.fixtures.html import one, select, text, texts
from tests.integration.web.conftest import ORIGIN, Site


def post(client: TestClient, path: str, **data: str) -> object:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def connect(site: Site, client: TestClient) -> None:
    post(client, "/settings/cloud/connect", driver="google_drive")
    page = client.get("/settings/cloud")
    assert "ABCD-EFGH" in page.text  # the first look shows the code; the next one finishes
    assert 'http-equiv="refresh"' in page.text
    done = client.get("/settings/cloud")
    assert "is connected" in done.text


def record(site: Site, job: str, status: JobStatus, ago: timedelta, message: str = "") -> None:
    instance = site.instance
    at = site.clock() - ago
    with instance.store.session() as session:
        run = session.start_job_run(job, f"job:{job}", instance.instance_id, None, at)
        session.finish_job_run(run, status, message, at)


@pytest.mark.spec("STO-005.a")
def test_skipping_needs_the_acknowledgement(site: Site) -> None:
    alex = site.logged_in()
    step = alex.get("/welcome/cloud").text
    assert "Skip for now" in step and 'data-driver="google_drive"' in step
    refused = post(alex, "/settings/cloud/skip")
    assert refused.status_code == 400  # type: ignore[attr-defined]
    assert "Tick the box" in refused.text  # type: ignore[attr-defined]
    done = post(alex, "/settings/cloud/skip", understood="on")
    assert done.status_code == 303 and done.headers["location"] == "/welcome/updates"  # type: ignore[attr-defined]
    assert not site.instance.cloud.connected()
    with site.instance.store.session() as session:
        summaries = [e.summary for e in session.list_events(0, 20)]
    assert any("chose to go without cloud storage" in s for s in summaries)


@pytest.mark.spec("STO-005.b")
def test_home_warns_first_while_none_is_connected(site: Site) -> None:
    alex = site.logged_in()
    home = alex.get("/").text
    attention = one(home, "#attention")
    first = select(attention, "[data-kind]")[0]
    assert first.get("data-kind") == "cloud"
    assert "only on this computer" in text(first)
    assert one(str(first), "[data-testid=warning-fix]").get("href") == "/settings/cloud"
    for path in ("/settings", "/users"):
        page = alex.get(path).text
        assert one(page, "[data-testid=health-indicator]").get("data-status") == "fail"
        assert not select(page, "[data-kind=cloud]")


@pytest.mark.spec("CFG-006.a", "STO-004.b")
def test_connecting_from_the_page(site: Site) -> None:
    alex = site.logged_in()
    before = alex.get("/settings/cloud").text
    assert "Not connected" in before
    assert "autodo volume" in before and 'name="storage"' not in before
    connect(site, alex)
    page = alex.get("/settings/cloud").text
    assert text(one(page, "[data-testid=cloud-account]")) == "alex@example.com"
    assert "Last synced" in text(one(page, "[data-testid=last-sync]"))
    google = fake_google(site.instance)
    folder = google.folder(site.instance.keys.vault_id)
    assert folder is not None and generations.VAULT_HEADER in google.names_in(folder.id)
    with site.instance.store.session() as session:
        summaries = [e.summary for e in session.list_events(0, 20)]
    assert any("alex connected Google Drive" in s for s in summaries)


@pytest.mark.spec("CFG-006.b")
def test_one_driver_at_a_time(site: Site) -> None:
    alex = site.logged_in()
    connect(site, alex)
    page = alex.get("/settings/cloud").text
    assert not select(page, "[data-testid=cloud-choices]")
    assert "disconnect this one first" in text(one(page, "[data-testid=one-driver]"))
    refused = post(alex, "/settings/cloud/connect", driver="proton_drive")
    assert refused.status_code == 400  # type: ignore[attr-defined]


@pytest.mark.spec("CFG-006.c")
def test_the_old_address_still_works(site: Site) -> None:
    alex = site.logged_in()
    response = alex.get("/settings/backups")
    assert response.status_code == 303
    assert response.headers["location"] == "/settings/cloud"


@pytest.mark.spec("STO-005.c")
def test_disconnecting_asks_first_and_keeps_the_copy(site: Site) -> None:
    alex = site.logged_in()
    connect(site, alex)
    google = fake_google(site.instance)
    before = google.content(site.instance.keys.vault_id)
    asked = post(alex, "/settings/cloud/disconnect")
    assert "confirm-disconnect" in asked.text  # type: ignore[attr-defined]
    assert site.instance.cloud.connected()
    post(alex, "/settings/cloud/disconnect", confirm="yes")
    assert not site.instance.cloud.connected()
    assert google.content(site.instance.keys.vault_id) == before
    home = alex.get("/").text
    assert "only on this computer" in home


@pytest.mark.spec("STO-006.d")
def test_a_declined_sign_in_is_said_plainly(site: Site) -> None:
    alex = site.logged_in()
    fake_google(site.instance).deny = True
    post(alex, "/settings/cloud/connect", driver="google_drive")
    page = alex.get("/settings/cloud")
    assert page.status_code == 400
    assert "declined in Google" in page.text
    assert not site.instance.cloud.connected()
    assert not site.instance.cloud.credentials_file.exists()


@pytest.mark.spec("STO-012.a")
def test_stale_sync_warning(site: Site) -> None:
    alex = site.logged_in()
    connect(site, alex)  # the first sync runs now
    site.clock.advance(hours=50)
    alex = site.logged_in()  # the old session expired meanwhile
    home = alex.get("/").text
    found = texts(home, "[data-kind=sync] [data-testid=warning-text]")
    assert found and "50 hours ago" in found[0]
    assert "The last successful sync" not in alex.get("/users").text


@pytest.mark.spec("JOB-004.b")
def test_failed_sync_warning_links_to_the_cloud_page(site: Site) -> None:
    alex = site.logged_in()
    connect(site, alex)  # the first sync runs now
    site.clock.advance(minutes=5)
    record(site, "sync", JobStatus.FAILED, timedelta(minutes=1), "Google Drive answered 503")
    home = alex.get("/").text
    (failed,) = select(home, "[data-kind=job][data-job=sync]")
    assert "Google Drive answered 503" in text(failed)
    assert one(str(failed), "[data-testid=warning-fix]").get("href") == "/settings/cloud"


@pytest.mark.spec("JOB-005.a")
def test_sync_now_from_the_page(site: Site) -> None:
    alex = site.logged_in()
    connect(site, alex)
    response = post(alex, "/settings/cloud/run/sync")
    assert response.headers["location"] == "/settings/cloud?saved=started-sync"  # type: ignore[attr-defined]
    latest = site.instance.histories()["sync"].latest
    assert latest is not None and latest.started_by == "user:alex"
    assert latest.actor == "job:sync"
