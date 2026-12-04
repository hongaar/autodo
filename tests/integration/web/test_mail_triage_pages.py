"""Triage and tidying on the web pages (mail/triage, mail/mailbox-actions, platform/connections).

MTR-003.a, MTR-007.a/b, MIN-010.b, MBX-004.c (page), CON-011.d, CON-012.a/b/c.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.ports.assistant import State
from tests.fixtures.imap_server import ImapTestServer
from tests.fixtures.mail import PASS, USER, tls
from tests.fixtures.triage import CREATE, LABEL, MARK_READ, MOVE, Triaged, triaged
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


@dataclass
class TriageSite:
    t: Triaged
    site: Site
    client: TestClient


@pytest.fixture
def triage_site(tmp_path: Path) -> Iterator[TriageSite]:
    with triaged(tmp_path) as t:
        site = _site(t.instance, t.rig.claimed.clock)
        yield TriageSite(t, site, site.logged_in())


@pytest.fixture
def bare_site(tmp_path: Path) -> Iterator[TriageSite]:
    """The test server without an ``\\Archive`` mailbox and without new keywords."""
    cert = tls()
    server = ImapTestServer(context=cert.context)
    with triaged(tmp_path, server, cert) as t:
        site = _site(t.instance, t.rig.claimed.clock)
        yield TriageSite(t, site, site.logged_in())


def rows(page: str) -> list[str]:
    return re.findall(r"data-mail-title>([^<]*)<", page)


# ── workload and tools (MTR-003.a, MIN-010.b) ───────────────────────────────
@pytest.mark.spec("MTR-003.a")
def test_the_triage_workload_is_listed(site: Site) -> None:
    page = site.logged_in().get("/workloads").text
    found = re.search(r'data-workload="mail\.triage".*?</section>', page, re.S)
    assert found is not None
    section = " ".join(re.sub(r"<[^>]+>", " ", found.group(0)).split())
    assert "Mode local_first" in section and "identifiers_and_entities" in section
    assert re.search(r'id="threshold-defaults" name="threshold" value="0\.70?"', page)
    llm = site.instance.llm
    workload = llm.registry.get("mail.triage")
    assert workload is not None and not workload.locked
    assert llm.gateway.policy(workload).threshold_pm == 700


@pytest.mark.spec("MIN-010.b")
@pytest.mark.spec("MBX-002.a")
def test_the_mailbox_tools_are_listed(triage_site: TriageSite) -> None:
    page = triage_site.client.get("/tools").text
    for name, effect in (
        (MARK_READ, "external_reversible"),
        (LABEL, "external_reversible"),
        (MOVE, "external_reversible"),
        (CREATE, "external_irreversible"),
    ):
        found = re.search(rf'data-tool="{re.escape(name)}".*?</li>', page, re.S)
        assert found is not None, name
        block = re.sub(r"<[^>]+>", " ", found.group(0))
        block = " ".join(block.split())
        assert f"Effect {effect}" in block and "Module mail" in block


# ── the Mail page (MTR-007) ─────────────────────────────────────────────────
@pytest.mark.spec("MTR-007.a")
def test_filtering_by_category(triage_site: TriageSite) -> None:
    t = triage_site.t
    t.decisions["Pay the plumber"] = ("action", 0.9, "a bill to pay")
    t.decisions["Weekly deals"] = ("noise", 0.9, "advertising")
    t.decisions["Odd one"] = ("fyi", 0.2, "unsure")
    t.add(tidy=False)
    for subject in ("Pay the plumber", "Weekly deals", "Odd one"):
        t.deliver(subject)
    t.sweep()
    client = triage_site.client
    everything = client.get("/mail").text
    assert sorted(rows(everything)) == ["Odd one", "Pay the plumber", "Weekly deals"]
    assert 'data-category="action"' in everything and "needs review" in everything
    assert rows(client.get("/mail?category=action").text) == ["Pay the plumber"]
    assert rows(client.get("/mail?category=review").text) == ["Odd one"]
    assert rows(client.get("/mail?category=noise").text) == ["Weekly deals"]


@pytest.mark.spec("MTR-007.b")
def test_approve_all_on_the_mail_page(triage_site: TriageSite) -> None:
    t = triage_site.t
    t.decisions["Your receipt"] = ("document", 0.9, "a receipt to keep")
    t.add()
    t.deliver("Your receipt")
    t.sweep()
    mail = t.mail("Your receipt")
    page = triage_site.client.get(f"/mail/{mail.item_id}").text
    assert "a receipt to keep" in page and "local-a" in page
    assert "Approve all" in page and "Reject all" in page
    pending = [a for a in t.actions("Your receipt") if a.state is State.PROPOSED]
    assert len(pending) == 4  # scope label, Document label, mark read, move
    response = post(triage_site.client, f"/mail/{mail.item_id}/proposals", decision="approve")
    assert response.status_code == 200 and "Approved 4 proposals" in response.text
    done = t.actions("Your receipt")
    assert {a.state for a in done} == {State.APPLIED}
    assert {a.decided_by for a in done} == {"user:alex"}
    assert t.server.message("Archive", "Your receipt") is not None


@pytest.mark.spec("MTR-007.b")
def test_reject_all_on_the_mail_page(triage_site: TriageSite) -> None:
    t = triage_site.t
    t.add()
    t.deliver("Newsletter")
    t.sweep()
    mail = t.mail("Newsletter")
    post(triage_site.client, f"/mail/{mail.item_id}/proposals", decision="reject")
    assert {a.state for a in t.actions("Newsletter")} == {State.REJECTED}
    assert t.server.message("INBOX", "Newsletter") is not None


@pytest.mark.spec("MTR-008.a")
def test_setting_the_category_on_the_page(triage_site: TriageSite) -> None:
    t = triage_site.t
    t.add(tidy=False)
    t.deliver("A letter")
    t.sweep()
    mail = t.mail("A letter")
    response = post(triage_site.client, f"/mail/{mail.item_id}/category", category="document")
    assert response.status_code == 200 and "The category is now document" in response.text
    refused = post(triage_site.client, f"/mail/{mail.item_id}/category", category="spam")
    assert refused.status_code == 400


# ── tidying settings (CON-012) ──────────────────────────────────────────────
@pytest.mark.spec("CON-012.a")
def test_tidying_is_off_until_turned_on(triage_site: TriageSite) -> None:
    t = triage_site.t
    t.add(tidy=False)
    t.deliver("Weekly deals")
    t.sweep()
    assert t.actions("Weekly deals") == []
    assert t.writes() == []
    page = triage_site.client.get("/mailboxes").text
    assert 'data-tidy="off"' in page and "Tidying off" in page


@pytest.mark.spec("CON-012.b")
def test_turning_tidying_on_checks_the_server(bare_site: TriageSite) -> None:
    t = bare_site.t
    added = t.add(tidy=False)
    fields = {
        "tidy": "on",
        "label_mode": "keywords",
        "label_prefix": "",
        "completed_folder": "\\Archive",
        "folder_prefix": "",
        "noise_folder": "Noise",
    }
    refused = post(bare_site.client, f"/mailboxes/{added.id}/tidy", **fields)
    assert refused.status_code == 400 and "\\Archive" in refused.text
    assert not t.instance.mail.connection(added.id).tidy
    t.server.add_folder("Archive", "\\Archive")
    response = post(bare_site.client, f"/mailboxes/{added.id}/tidy", **fields)
    assert response.status_code == 200 and "Tidying is on" in response.text
    assert t.instance.mail.connection(added.id).tidy
    assert 'data-tidy="on"' in response.text
    audit = bare_site.client.get("/audit").text
    assert "tidying" in audit.lower()


@pytest.mark.spec("CON-012.c")
@pytest.mark.spec("MBX-004.c")
def test_the_test_reports_what_the_server_can_do(bare_site: TriageSite) -> None:
    t = bare_site.t
    t.server.add_folder("Archive", "\\Archive")
    t.server.permanent_flags = ("\\Seen", "\\Deleted")
    added = t.add()
    result = post(bare_site.client, f"/mailboxes/{added.id}/test").text
    assert "moves supported" in result and "completed folder: Archive" in result
    assert "this server can&#39;t keep labels as keywords" in result
    page = html.unescape(bare_site.client.get("/mailboxes").text)
    assert "data-keywords-warning" in page
    assert "This server can't keep labels as keywords" in page


# ── presets (CON-011.d) ─────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("preset", "expected"),
    [
        ("proton-bridge", ("label mailboxes", "Labels/", "\\Archive", "Folders/")),
        ("gmail", ("label mailboxes", "", "\\All", "")),
        ("other", ("keywords", "", "\\Archive", "")),
    ],
)
@pytest.mark.spec("CON-011.d")
def test_presets_fill_in_the_tidy_settings(
    triage_site: TriageSite, preset: str, expected: tuple[str, str, str, str]
) -> None:
    page = triage_site.client.get("/mailboxes").text
    attrs = re.search(rf'data-mail-preset="{preset}"[^>]*>', page)
    assert attrs is not None
    mode, label_prefix, completed, folder_prefix = expected
    assert f'data-label-mode="{mode}"' in attrs.group(0)
    assert f'data-label-prefix="{label_prefix}"' in attrs.group(0)
    assert f'data-completed-folder="{completed}"' in attrs.group(0)
    assert f'data-folder-prefix="{folder_prefix}"' in attrs.group(0)
    t = triage_site.t
    response = post(
        triage_site.client,
        "/mailboxes",
        preset=preset,
        name="preset-mail",
        host="127.0.0.1",
        port=str(t.server.port),
        security="starttls",
        user=USER,
        password=PASS,
        scope_id=str(t.household),
    )
    assert response.status_code == 200, response.text
    (c,) = t.instance.mail.connections()
    assert (c.label_mode, c.label_prefix, c.completed_folder, c.folder_prefix) == expected
    assert not c.tidy


# ── checking for new mail from the mail page (JOB-005) ──────────────────────
def test_checking_for_new_mail_from_the_mail_page(triage_site: TriageSite) -> None:
    t, client = triage_site.t, triage_site.client
    t.add(tidy=False)
    page = client.get("/mail").text
    assert "data-check-mail" in page
    t.deliver("Fresh off the server")
    assert "Fresh off the server" not in rows(client.get("/mail").text)
    answer = post(client, "/mail/check")
    assert answer.status_code == 303 and answer.headers["location"] == "/mail?checking=1"
    page = client.get(answer.headers["location"]).text
    assert "Fresh off the server" in rows(page) and "Checking for new mail" in page
    history = t.instance.histories()["mail-sweep"].latest
    assert history is not None and history.started_by == "user:alex"
