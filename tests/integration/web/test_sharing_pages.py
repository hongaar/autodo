"""Sharing in the browser's view: the setup wizard's existing-data path, the read-only view, the
lease and fork controls on the Cloud storage page, and replacing data (platform/shared-data).

Two instances share a vault through an in-memory fake of Google Drive. Synthetic only.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.core.objects import ObjectStore
from autodo.sharing import Mode
from tests.fixtures.instance import PASSWORD, new_instance
from tests.fixtures.sharing import Pair, add_todo, connect_google, drivers, pair, titles
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

NEW_PASSWORD = "a new synthetic passphrase"  # noqa: S105 - synthetic


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pair]:
    found = pair(tmp_path)
    yield found
    found.close()


def post(client: Any, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def site_of(p: Pair, instance: Any) -> Site:
    return _site(instance, p.clock)


def logged_in(p: Pair, instance: Any, user: str) -> Any:
    return site_of(p, instance).logged_in(user)


def events(instance: Any) -> list[str]:
    with instance.store.session() as session:
        return [e.summary for e in session.list_events(0, 500)]


# ── the read-only view (SHR-004) ────────────────────────────────────────────
@pytest.mark.spec("SHR-004.b")
def test_changes_are_refused_on_a_reader(p: Pair) -> None:
    client = logged_in(p, p.sam, "sam")
    home = client.get("/")
    assert 'data-testid="lease-banner"' in home.text
    assert "Read-only: alex is making changes on alex-laptop since" in home.text
    scope = p.sam.scopes.scopes()[0]
    before = (titles(p.sam), [u.name for u in p.sam.users()], p.sam.vault.header_bytes())
    attempts = [
        ("/todos", {"scope_id": str(scope.id), "title": "synthetic refused todo"}),
        (f"/scopes/{scope.id}/settings", {"name": "Renamed"}),
        ("/users", {"username": "kim", "password": PASSWORD, "password2": PASSWORD}),
        ("/settings/recovery-key", {}),
    ]
    for path, data in attempts:
        response = post(client, path, **data)
        assert response.status_code == 423, path
        assert "while alex makes changes on alex-laptop" in response.text, path
    after = (titles(p.sam), [u.name for u in p.sam.users()], p.sam.vault.header_bytes())
    assert after == before
    assert p.sam.scopes.scopes()[0].name == scope.name
    recovery = post(
        site_of(p, p.sam).client(),
        "/recovery",
        recovery_key=p.alex_claimed.recovery_key,
        username="sam",
        password=NEW_PASSWORD,
        password2=NEW_PASSWORD,
    )
    assert recovery.status_code == 423
    assert "while alex makes changes on alex-laptop" in recovery.text
    assert p.sam.vault.header_bytes() == before[2]


@pytest.mark.spec("STO-003.b", "CFG-006.d")
def test_lease_state_on_both_computers(p: Pair) -> None:
    alex = logged_in(p, p.alex, "alex")
    page = alex.get("/settings/cloud").text
    assert 'data-mode="holder"' in page
    assert "this instance holds the write lease" in page
    sam = logged_in(p, p.sam, "sam")
    page = sam.get("/settings/cloud").text
    assert 'data-mode="reader"' in page
    assert "read-only while alex makes changes on alex-laptop, last heartbeat" in page
    rows = re.findall(r'<tr data-peer="([^"]+)">(.*?)</tr>', page, re.S)
    assert {m for m, _ in rows} == {"alex-laptop", "sam-laptop"}
    assert all(re.search(r"\d{4}-\d\d-\d\d \d\d:\d\d UTC", row) for _, row in rows)
    assert "Making changes" in dict(rows)["alex-laptop"]
    assert "Read-only" in dict(rows)["sam-laptop"]
    assert "Request handover" in page
    assert "Release the write lease" not in page


@pytest.mark.spec("STO-012.c")
def test_a_reader_warns_when_the_holder_stopped_publishing(p: Pair) -> None:
    p.clock.advance(hours=49)
    p.tick(p.sam)
    p.sam.run_job("sync")
    home = logged_in(p, p.sam, "sam").get("/").text
    assert "The newest data from alex-laptop is more than 48 hours old" in home
    assert "/settings/cloud" in home


# ── handover and takeover in the page (SHR-005, SHR-006) ────────────────────
@pytest.mark.spec("SHR-005.a")
def test_handing_over_from_the_pages(p: Pair) -> None:
    sam = logged_in(p, p.sam, "sam")
    assert post(sam, "/settings/cloud/lease/request").status_code == 200
    p.tick(p.alex)
    alex = logged_in(p, p.alex, "alex")
    home = alex.get("/").text
    assert 'data-testid="handover-request"' in home
    assert "sam on sam-laptop asks to make changes." in home
    assert post(alex, "/settings/cloud/lease/hand-over").status_code == 200
    p.tick(p.sam)
    p.clock.advance(seconds=31)
    p.tick(p.sam)
    assert p.sam.sharing.mode is Mode.HOLDER
    assert "lease-banner" not in sam.get("/").text


@pytest.mark.spec("SHR-006.a")
def test_taking_over_asks_first(p: Pair) -> None:
    p.clock.advance(minutes=11)
    p.tick(p.sam)
    sam = logged_in(p, p.sam, "sam")
    first = post(sam, "/settings/cloud/lease/take-over")
    assert 'data-testid="confirm-takeover"' in first.text
    assert p.sam.sharing.mode is Mode.READER
    second = post(sam, "/settings/cloud/lease/take-over", confirm="yes")
    assert second.status_code == 200
    assert p.sam.sharing.mode is Mode.CLAIMING


@pytest.mark.spec("SHR-006.b")
def test_a_live_lease_cannot_be_taken_over_from_the_page(p: Pair) -> None:
    sam = logged_in(p, p.sam, "sam")
    response = post(sam, "/settings/cloud/lease/take-over", confirm="yes")
    assert response.status_code == 400
    assert "still active" in response.text
    assert p.sam.sharing.mode is Mode.READER


# ── forks on the page (SHR-008) ─────────────────────────────────────────────
@pytest.mark.spec("SHR-008.a", "SHR-008.b")
def test_picking_a_branch_on_the_page(p: Pair) -> None:
    p.clock.advance(minutes=11)
    p.tick(p.sam)
    p.sam.sharing.take_over("sam")
    p.clock.advance(seconds=31)
    p.tick(p.sam)
    add_todo(p.sam, "synthetic todo on sam's branch")
    p.sam.run_job("sync")
    add_todo(p.alex, "synthetic todo on alex's branch")
    p.tick(p.alex, p.sam)
    sam = logged_in(p, p.sam, "sam")
    page = sam.get("/settings/cloud").text
    assert 'data-mode="forked"' in page
    assert 'data-branch="alex-laptop"' in page and 'data-branch="sam-laptop"' in page
    assert "todo:" in page
    stem = next(b.stem for b in p.sam.sharing.branches() if b.machine == "sam-laptop")
    asked = post(sam, "/settings/cloud/fork/pick", stem=stem)
    assert 'data-testid="confirm-pick"' in asked.text
    assert p.sam.sharing.mode is Mode.FORKED
    done = post(sam, "/settings/cloud/fork/pick", stem=stem, confirm="yes")
    assert done.status_code == 200
    assert p.sam.sharing.mode is Mode.HOLDER
    assert 'data-testid="set-asides"' in sam.get("/settings/cloud").text


# ── tied connections (SHR-010.a) ────────────────────────────────────────────
@pytest.mark.spec("SHR-010.a")
def test_removing_another_computers_mailbox(p: Pair) -> None:
    scope = str(p.alex.scopes.scopes()[0].id)
    p.alex.mail.add_connection(
        "alex", "home-mail", "mail.example.com", "993", "tls", "alex", "synth-pass", scope, False
    )
    p.sam.sharing.request_handover("sam")
    p.tick(p.alex)
    p.alex.sharing.hand_over("alex")
    p.tick(p.sam)
    p.clock.advance(seconds=31)
    p.tick(p.sam)
    found = p.sam.mail.connections()[0]
    sam = logged_in(p, p.sam, "sam")
    asked = post(sam, f"/mailboxes/{found.id}/remove")
    assert "It is tied to alex-laptop" in asked.text
    assert [c.name for c in p.sam.mail.connections()] == ["home-mail"]
    post(sam, f"/mailboxes/{found.id}/remove", confirm="yes")
    assert p.sam.mail.connections() == []
    assert any("sam removed the mailbox home-mail" in e for e in events(p.sam))


# ── the setup wizard's existing-data path (SHR-001, CFG-001) ────────────────
def wizard_site(p: Pair, tmp_path: Path, name: str = "fresh") -> Site:
    instance = new_instance(
        tmp_path / name, p.clock, cloud_drivers=drivers(p.google, tmp_path / f"{name}-p")
    )
    return _site(instance, p.clock)


def to_folder(site: Site) -> Any:
    client = site.client()
    post(client, "/setup", token=site.setup.issue())
    assert 'data-testid="use-existing"' in client.get("/setup").text
    post(client, "/setup/existing")
    assert 'data-step="cloud"' in client.get("/setup").text
    post(client, "/setup/cloud", driver="google_drive")
    for _ in range(10):
        page = client.get("/setup").text
        if 'data-step="folder"' in page:
            return client
    raise AssertionError("the sign-in did not finish")


@pytest.mark.spec("SHR-001.a")
def test_restoring_in_the_wizard(p: Pair, tmp_path: Path) -> None:
    add_todo(p.alex, "synthetic todo to restore")
    ObjectStore(p.alex.backend, p.alex.keys).put(b"synthetic restored document")
    p.alex.run_job("sync")
    p.clock.advance(minutes=11)
    site = wizard_site(p, tmp_path)
    client = to_folder(site)
    post(client, "/setup/folder", vault=p.vault_id)
    post(client, "/setup/machine", name="alex-new-laptop")
    assert 'data-step="unlock"' in client.get("/setup").text
    without = post(
        client,
        "/setup/unlock",
        username="alex",
        recovery_key=p.alex_claimed.recovery_key,
        new_password=NEW_PASSWORD,
        new_password2=NEW_PASSWORD,
    )
    assert without.status_code == 400 and "take over" in without.text
    done = post(
        client,
        "/setup/unlock",
        username="alex",
        recovery_key=p.alex_claimed.recovery_key,
        new_password=NEW_PASSWORD,
        new_password2=NEW_PASSWORD,
        takeover="on",
    )
    assert done.status_code == 303 and done.headers["location"] == "/"
    instance = site.instance
    p.clock.advance(seconds=31)
    instance.sharing.tick()
    assert instance.holds_lease()
    assert "synthetic todo to restore" in client.get("/todos").text
    assert client.get("/setup").status_code == 404
    instance.close()
    instance.login("alex", NEW_PASSWORD)
    instance.close()


@pytest.mark.spec("SHR-001.e")
def test_no_vault_in_the_account_offers_a_fresh_start(tmp_path: Path) -> None:
    from tests.fixtures.fake_drive import FakeGoogle
    from tests.fixtures.instance import Clock

    google, clock = FakeGoogle(), Clock()
    instance = new_instance(tmp_path / "s", clock, cloud_drivers=drivers(google, tmp_path / "p"))
    site = _site(instance, clock)
    client = to_folder(site)
    page = client.get("/setup").text
    assert 'data-testid="no-vault"' in page
    post(client, "/setup/existing", choice="fresh")
    assert 'data-step="machine"' in client.get("/setup").text
    post(client, "/setup/machine", name="alex-laptop")
    post(client, "/setup/user", username="alex", password=PASSWORD, password2=PASSWORD)
    key = re.findall(r'data-group="([0-9A-Z]{4})"', client.get("/setup").text)
    groups = key or re.findall(r">([0-9A-Z]{4})<", client.get("/setup").text)
    done = post(client, "/setup/confirm", last_group=groups[-1])
    assert done.status_code == 303
    assert instance.cloud.connected()  # the sign-in was kept
    instance.close()


@pytest.mark.spec("CFG-001.b")
def test_stopping_after_picking_a_folder_writes_nothing(p: Pair, tmp_path: Path) -> None:
    site = wizard_site(p, tmp_path)
    client = to_folder(site)
    post(client, "/setup/folder", vault=p.vault_id)
    state = site.instance.paths
    assert not state.instance_file.exists()
    assert not state.db.exists()
    assert not state.default_storage.exists()
    assert not (state.root / "cloud").exists()


@pytest.mark.spec("CFG-001.c")
def test_existing_data_steps_cannot_be_skipped(p: Pair, tmp_path: Path) -> None:
    site = wizard_site(p, tmp_path)
    client = site.client()
    post(client, "/setup", token=site.setup.issue())
    for path, data in (
        ("/setup/folder", {"vault": p.vault_id}),
        ("/setup/unlock", {"username": "sam", "password": PASSWORD}),
        ("/setup/cloud", {"driver": "google_drive"}),
    ):
        response = post(client, path, **data)
        assert response.status_code == 303 and response.headers["location"] == "/setup", path
    assert 'data-step="machine"' in client.get("/setup").text
    assert not site.instance.paths.instance_file.exists()


# ── replacing this computer's data (SHR-011) ────────────────────────────────
@pytest.fixture
def other(p: Pair, tmp_path: Path) -> Iterator[Any]:
    from tests.fixtures.instance import claim

    found = claim(
        tmp_path / "kim", p.clock, user="kim", cloud_drivers=drivers(p.google, tmp_path / "kp")
    ).instance
    found.rename("kim", "kim-laptop")
    found.scopes.add_scope("kim", "Business", None)
    add_todo(found, "synthetic todo in kim's vault")
    connect_google(found, "kim")
    found.run_job("sync")
    yield found
    found.close()


@pytest.mark.spec("SHR-011.a", "SHR-011.b")
def test_replacing_from_the_page(p: Pair, other: Any) -> None:
    add_todo(p.alex, "synthetic change in no cloud copy")
    client = logged_in(p, p.alex, "alex")
    page = client.get("/settings/cloud/replace").text
    assert "I understand this computer&#39;s changes since" in page
    data = {"vault": other.keys.vault_id, "username": "kim", "password": PASSWORD}
    refused = post(client, "/settings/cloud/replace", **data)
    assert refused.status_code == 400 and "Tick the box" in refused.text
    assert p.alex.keys.vault_id == p.vault_id
    done = post(client, "/settings/cloud/replace", understood="on", **data)
    assert done.status_code == 303 and done.headers["location"].startswith("/login")
    kim = logged_in(p, p.alex, "kim")
    assert "synthetic todo in kim&#39;s vault" in kim.get("/todos").text


@pytest.mark.spec("SHR-011.c")
def test_a_damaged_vault_is_refused_on_the_page(p: Pair, other: Any) -> None:
    from autodo.core import generations

    backend = other.cloud.backend()
    gen = generations.newest(backend.list(), other.instance_id)
    assert gen is not None
    data = bytearray(backend.get(gen.database))
    data[-1] ^= 1
    backend.put(gen.database, bytes(data))
    client = logged_in(p, p.alex, "alex")
    response = post(
        client,
        "/settings/cloud/replace",
        vault=other.keys.vault_id,
        username="kim",
        password=PASSWORD,
        understood="on",
    )
    assert response.status_code == 400 and "does not verify" in response.text
    assert client.get("/").status_code == 200  # still logged in
    assert p.alex.keys.vault_id == p.vault_id


@pytest.mark.spec("SHR-011.d")
def test_only_this_computers_own_vault(p: Pair) -> None:
    page = logged_in(p, p.alex, "alex").get("/settings/cloud/replace").text
    assert 'data-testid="no-other-vault"' in page
