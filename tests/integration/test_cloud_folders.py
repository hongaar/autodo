"""Choosing and moving the papers and backup folders on a cloud service (STO-022 to STO-024).

Proton Drive is a fake of its CLI and Google Drive an in-memory fake of its API. Synthetic only.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.cloud import CloudRefused
from autodo.core.objects import ObjectStore
from autodo.ports.jobs import JobStatus
from autodo.ports.storage import inbox_of
from autodo.restore import RestoreFailed, Source
from tests.fixtures.cloud import drivers, finish
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.followups import events
from tests.fixtures.inbox import Inboxed, inboxed
from tests.fixtures.instance import PASSWORD, new_instance
from tests.fixtures.sharing import Pair, pair

SCAN = b"%PDF-1.4 synthetic scan"


@pytest.fixture
def i(tmp_path: Path) -> Iterator[Inboxed]:
    with inboxed(tmp_path) as made:
        yield made


def drive(i: Inboxed) -> Path:
    return i.proton.state / "drive" / "my-files"


def argv(i: Inboxed, since: int = 0) -> list[list[str]]:
    return [[str(a) for a in c["argv"]] for c in i.proton.calls()[since:]]  # type: ignore[union-attr]


def moves(calls: list[list[str]]) -> list[list[str]]:
    return [c for c in calls if c[:2] in (["filesystem", "move"], ["filesystem", "rename"])]


def removals(calls: list[list[str]]) -> list[list[str]]:
    return [c for c in calls if c[:2] in (["filesystem", "trash"], ["filesystem", "delete"])]


def facts(i: Inboxed, code: str) -> list[dict[str, object]]:
    return [dict(e.facts) for e in events(i.instance, "setting") if e.code == code]


# ── the papers folder (STO-022) ─────────────────────────────────────────────
@pytest.mark.spec("STO-022.a")
def test_proton_moves_the_papers_folder_with_its_inbox(i: Inboxed) -> None:
    i.connect_proton()
    i.drop("scan.pdf", SCAN)
    instance = i.instance
    before = len(i.proton.calls())
    instance.cloud.set_papers_folder("proton_drive", "Documents/Papers", "alex")
    calls = argv(i, before)
    assert ["filesystem", "create-folder", "/my-files", "Documents"] in calls
    assert moves(calls) == [
        ["filesystem", "rename", "/my-files/autodo papers", "Papers"],
        ["filesystem", "move", "/my-files/Papers", "/my-files/Documents"],
    ]
    assert removals(calls) == []
    assert not (drive(i) / "autodo papers").exists()
    assert (drive(i) / "Documents" / "Papers" / "Inbox" / "scan.pdf").read_bytes() == SCAN
    backend = inbox_of(instance.cloud.backend_of("proton_drive"))
    assert backend is not None
    assert [e.path for e in backend.inbox_list()] == ["scan.pdf"]
    assert instance.inbox.location() == "/Documents/Papers/Inbox"
    assert instance.cloud.service("proton_drive").papers == "Documents/Papers"  # type: ignore[union-attr]
    assert facts(i, "cloud.papers_folder") == [
        {"service": "Proton Drive", "folder": "Documents/Papers", "was": "autodo papers"}
    ]


@pytest.mark.spec("STO-022.b")
def test_a_papers_path_that_is_taken_or_cant_be_used(i: Inboxed) -> None:
    i.connect_proton()
    i.drop("scan.pdf", SCAN)
    instance = i.instance
    (drive(i) / "Documents" / "Papers").mkdir(parents=True)
    vault = instance.cloud.folder_of("proton_drive")
    before = len(i.proton.calls())
    with pytest.raises(CloudRefused, match="already a folder there") as taken:
        instance.cloud.set_papers_folder("proton_drive", "Documents/Papers", "alex")
    assert taken.value.code == "taken"
    refused = {
        "Documents//Papers": "invalid",
        "../Papers": "invalid",
        "a/b/c/d/e/f": "invalid",
        "autodo papers/Old": "inside",
        f"{vault}/Papers": "inside",
    }
    for path, code in refused.items():
        with pytest.raises(CloudRefused) as caught:
            instance.cloud.set_papers_folder("proton_drive", path, "alex")
        assert caught.value.code == code, path
    assert moves(argv(i, before)) == []
    assert instance.cloud.service("proton_drive").papers == "autodo papers"  # type: ignore[union-attr]
    assert (drive(i) / "autodo papers" / "Inbox" / "scan.pdf").read_bytes() == SCAN
    assert facts(i, "cloud.papers_folder") == []


# ── the backup folder (STO-023) ─────────────────────────────────────────────
@pytest.mark.spec("STO-023.a")
def test_moving_the_backup_on_proton(i: Inboxed) -> None:
    i.connect_proton(papers=False)
    instance = i.instance
    vault_id = instance.keys.vault_id
    assert instance.run_job("sync").status is JobStatus.SUCCEEDED
    assert (drive(i) / "autodo" / vault_id / "vault.json").is_file()
    before = len(i.proton.calls())
    instance.cloud.set_backup_folder("proton_drive", "Backups/autodo", "alex")
    calls = argv(i, before)
    assert ["filesystem", "create-folder", "/my-files", "Backups"] in calls
    source = f"/my-files/autodo/{vault_id}"
    assert moves(calls) == [
        ["filesystem", "rename", source, "autodo"],
        ["filesystem", "move", "/my-files/autodo/autodo", "/my-files/Backups"],
    ]
    assert removals(calls) == []
    assert not (drive(i) / "autodo" / vault_id).exists()
    assert instance.cloud.folder() == "Backups/autodo"
    ObjectStore(instance.backend, instance.keys).put(b"synthetic object after the move")
    outcome = instance.run_job("sync")
    assert outcome.status is JobStatus.SUCCEEDED, outcome.message
    stored = {p.name for p in (drive(i) / "Backups" / "autodo").iterdir()}
    assert "vault.json" in stored and any(n.startswith("objects~") for n in stored)
    assert not (drive(i) / "autodo" / vault_id).exists()
    assert facts(i, "cloud.backup_folder") == [
        {"service": "Proton Drive", "folder": "Backups/autodo", "was": f"autodo/{vault_id}"}
    ]


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pair]:
    found = pair(tmp_path)
    yield found
    found.close()


@pytest.mark.spec("STO-023.b")
def test_the_backup_stays_while_another_computer_uses_the_data(p: Pair) -> None:
    folder = f"autodo-{p.vault_id}"
    before = {f.id: (f.name, list(f.parents)) for f in p.google.files.values()}
    with pytest.raises(CloudRefused, match="another computer uses this data") as caught:
        p.alex.cloud.set_backup_folder("google_drive", "Backups/autodo", "alex")
    assert caught.value.code == "shared"
    assert {f.id: (f.name, list(f.parents)) for f in p.google.files.values()} == before
    assert p.alex.cloud.folder() == folder


# ── finding a moved backup (STO-024) ────────────────────────────────────────
@pytest.mark.spec("STO-024.a")
def test_finding_a_moved_backup_by_its_path(i: Inboxed, tmp_path: Path) -> None:
    i.connect_proton(papers=False)
    old = i.instance
    vault_id = old.keys.vault_id
    assert old.run_job("sync").status is JobStatus.SUCCEEDED
    old.cloud.set_backup_folder("proton_drive", "Backups/autodo", "alex")
    assert old.run_job("sync").status is JobStatus.SUCCEEDED
    assert not (drive(i) / "autodo" / vault_id).exists()
    old.close()

    fresh = new_instance(tmp_path / "fresh", cloud_drivers=drivers(FakeGoogle(), i.proton))
    try:
        driver = fresh.cloud.drivers["proton_drive"]
        signed = finish(driver.start_sign_in())
        found = Source(fresh, driver, signed.credentials, signed.account)
        assert found.vaults() == []
        assert found.look("Backups/autodo") == vault_id
        assert found.vaults() == [vault_id]
        assert found.users(vault_id) == ["alex"]
        unlocked = found.unlock(vault_id, "alex", PASSWORD)
        found.commit_fresh(unlocked, found.stage(unlocked), "alex-new-laptop")
        assert fresh.cloud.folder() == "Backups/autodo"
        fresh.sharing.tick()
        fresh.run_job("sync")
        assert (drive(i) / "Backups" / "autodo" / "vault.json").is_file()
        assert not (drive(i) / "autodo" / vault_id).exists()
    finally:
        fresh.close()


def test_a_path_with_no_autodo_data(i: Inboxed, tmp_path: Path) -> None:
    (drive(i) / "Backups" / "other").mkdir(parents=True)
    fresh = new_instance(tmp_path / "fresh", cloud_drivers=drivers(FakeGoogle(), i.proton))
    try:
        driver = fresh.cloud.drivers["proton_drive"]
        found = Source(fresh, driver, finish(driver.start_sign_in()).credentials, "alex")
        with pytest.raises(RestoreFailed, match="no autodo data"):
            found.look("Backups/other")
        assert found.vaults() == []
    finally:
        fresh.close()
