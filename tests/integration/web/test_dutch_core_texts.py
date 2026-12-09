"""Texts core builds itself show in Dutch on a Dutch instance: the write lease, health check
summaries and hints, dashboard warnings and the onboarding interview in chat (LNG-002, #157)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from autodo.core import health
from autodo.core.health import StorageObservation
from autodo.ports.jobs import JobStatus
from autodo.ports.lease import SINGLE_INSTANCE_TEXT
from tests.fixtures.html import one, select, text, texts
from tests.integration.web.conftest import Site
from tests.integration.web.test_assistant_pages import household, post
from tests.integration.web.test_health_page import FakeHealth
from tests.integration.web.test_warnings import _record  # pyright: ignore[reportPrivateUsage]


def _dutch(site: Site) -> None:
    site.instance.set_language("alex", "nl")


@pytest.mark.spec("LNG-002.b")
def test_the_write_lease_reads_in_dutch(site: Site) -> None:
    client = site.logged_in()
    _dutch(site)
    for path in ("/settings/cloud",):
        page = client.get(path).text
        assert SINGLE_INSTANCE_TEXT not in page, path
        assert "deze instantie heeft het schrijfslot (enige instantie)" in page, path


@pytest.mark.spec("LNG-002.b")
def test_health_summaries_and_hints_read_in_dutch(site: Site) -> None:
    now = site.clock()
    failed = health.jobs({})
    site.health = FakeHealth(
        site,
        health.storage(StorageObservation("local_dir", "/state/storage", SINGLE_INSTANCE_TEXT)),
        health.cloud_storage(False, {}, now),
        failed,
        health.disk_space([]),
    )
    client = site.logged_in()
    _dutch(site)
    page = client.get("/health").text
    lines = texts(page, "[data-check-line]")
    assert "Opgeslagen in /state/storage (een map op deze computer)." in lines
    assert "Deze instantie heeft het schrijfslot (enige instantie)." in lines
    assert (
        "Er is geen cloudopslag gekoppeld, dus de gegevens staan alleen op deze computer." in lines
    )
    assert "Bij geen enkele taak is de laatste uitvoering mislukt." in lines
    assert "Er kon geen bestandssysteem worden gemeten." in lines
    hints = [text(li) for li in select(page, "[data-check-hint]")]
    assert "Koppel het via Instellingen, Cloudopslag (/settings/cloud)." in hints
    indicator = text(one(page, "[data-testid=health-summary]"))
    assert indicator == "1 waarschuwing, 1 fout"
    assert "no cloud storage is connected" not in " ".join(lines)


@pytest.mark.spec("LNG-002.b")
def test_failed_jobs_read_in_dutch_on_the_health_page(site: Site) -> None:
    _record(site, "ingest", JobStatus.FAILED, timedelta(minutes=5), "inbox unreadable")
    site.health = FakeHealth(site, health.jobs(site.instance.histories()))
    client = site.logged_in()
    _dutch(site)
    page = client.get("/health").text
    lines = texts(page, "[data-check=jobs] [data-check-line]")
    assert lines == [
        "Laatste uitvoering mislukt: ingest.",
        "Zie Achtergrondtaken voor wat er gebeurde.",
    ]
    hints = [text(li) for li in select(page, "[data-check=jobs] [data-check-hint]")]
    assert hints == [
        "Los de oorzaak op die onder Achtergrondtaken staat en start de taak daarna opnieuw "
        "met Nu uitvoeren."
    ]


@pytest.mark.spec("LNG-002.b")
def test_dashboard_warnings_read_in_dutch(site: Site) -> None:
    site.health = None
    _record(site, "ingest", JobStatus.FAILED, timedelta(minutes=5), "inbox unreadable")
    client = site.logged_in()
    _dutch(site)
    home = client.get("/").text
    warnings = texts(home, "[data-section=attention] [data-testid=warning-text]")
    assert warnings[0].startswith("Je gegevens staan alleen op deze computer. Koppel cloudopslag")
    failed = next(w for w in warnings if "(ingest)" in w)
    assert " is mislukt op " in failed and failed.endswith(": inbox unreadable")
    assert "Your data exists only" not in home


@pytest.mark.spec("LNG-002.b")
def test_the_onboarding_interview_asks_in_dutch(site: Site) -> None:
    client = site.logged_in()
    bv = household(site, "Example BV")
    _dutch(site)
    started = post(client, f"/areas/{bv}/onboarding")
    page = client.get(started.headers["location"]).text
    assert "Waar is dit gebied voor?" in texts(page, "[data-chat-reply]")
    assert "What is this scope for?" not in page
