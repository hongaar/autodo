"""The readable copy of the papers in a folder on this computer (ARC-014 to ARC-016, change
papers-folder). Temporary folders and synthetic papers only."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

from autodo.core.jobs import JobStatus
from autodo.paper_copy import CONFIRM_UNENCRYPTED, JOB, CopyRefused
from tests.fixtures.areas import area
from tests.fixtures.cloud import FakeProton, drivers
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.followups import events
from tests.fixtures.inbox import Inboxed
from tests.fixtures.llm import make_rig
from tests.fixtures.synthetic.pdf import pdf

PDF = "application/pdf"
NAME = "Eneco November.pdf"


@dataclass
class C:
    i: Inboxed
    papers: Path

    def run(self) -> str:
        outcome = self.i.instance.run_job(JOB)
        assert outcome.status is JobStatus.SUCCEEDED, outcome.message
        return outcome.message

    def files(self) -> list[str]:
        return sorted(
            str(p.relative_to(self.papers)) for p in self.papers.rglob("*") if p.is_file()
        )

    def on(self) -> None:
        self.i.instance.paper_copy.set_place("alex", "this_computer", confirm=True)


@pytest.fixture
def c(tmp_path: Path) -> Iterator[C]:
    papers = tmp_path / "papers"
    papers.mkdir()
    google, proton = FakeGoogle(), FakeProton(tmp_path / "proton")
    rig = make_rig(tmp_path / "state", cloud_drivers=drivers(google, proton), papers_dir=papers)
    household = area(rig.instance, "Household").id
    bv = area(rig.instance, "Example BV").id
    made = Inboxed(rig, proton, google, household, bv)
    rig.model("local-a", made.answer)
    rig.add("local-a", "local")
    archive = rig.instance.archive
    bills = archive.create_folder("alex", household, None, "Bills")
    archive.create_folder("alex", household, bills, "Energy")
    archive.create_folder("alex", household, None, "Contracts")
    try:
        yield C(made, papers)
    finally:
        rig.instance.close()


def file_eneco(c: C, data: bytes) -> int:
    c.i.fields[NAME] = {"type": "letter", "title": "Eneco November", "folder": "Bills / Energy"}
    (got,) = c.i.upload((NAME, PDF, data), scope=c.i.household)
    (doc,) = c.i.instance.archive.documents_from(got.item_id)
    return doc.item_id


@pytest.mark.spec("ARC-014.a")
def test_papers_appear_in_the_folder(c: C) -> None:
    data = pdf("Eneco", "Bill November")
    file_eneco(c, data)
    c.on()
    assert "paper-copy" in c.i.instance.job_intervals()
    c.run()
    assert c.files() == ["Household/Bills/Energy/Eneco November.pdf"]
    assert (c.papers / "Household/Bills/Energy/Eneco November.pdf").read_bytes() == data
    assert "up to date" in c.run()


@pytest.mark.spec("ARC-014.b")
def test_the_copy_follows_the_archive(c: C) -> None:
    doc = file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    archive = c.i.instance.archive
    contracts = archive.tree(c.i.household).find("Contracts")
    archive.move("alex", doc, contracts)
    c.run()
    assert c.files() == ["Household/Contracts/Eneco November.pdf"]
    assert not (c.papers / "Household/Bills").exists()
    archive.remove("alex", doc)
    c.run()
    assert c.files() == []


@pytest.mark.spec("ARC-014.c")
def test_off_by_default(c: C) -> None:
    file_eneco(c, pdf("Eneco", "Bill November"))
    instance = c.i.instance
    assert instance.paper_copy.place() == "nowhere"
    assert "paper-copy" not in instance.job_intervals()
    c.i.rig.claimed.clock.advance(days=1)
    for job in instance.job_intervals():
        instance.run_job(job)
    assert "off" in c.run()
    assert c.files() == []


@pytest.mark.spec("ARC-015.a")
def test_the_persons_own_files_are_left_alone(c: C) -> None:
    data = pdf("Eneco", "Bill November")
    file_eneco(c, data)
    c.on()
    c.run()
    notes = c.papers / "Household" / "notes.txt"
    notes.write_text("my own notes", encoding="utf-8")
    copied = c.papers / "Household/Bills/Energy/Eneco November.pdf"
    copied.write_bytes(b"something else entirely")
    c.run()
    assert notes.read_text(encoding="utf-8") == "my own notes"
    assert copied.read_bytes() == data
    assert all(d.filename != "notes.txt" for d in c.i.instance.archive.documents())


def test_a_name_someone_else_uses_is_not_replaced(c: C) -> None:
    taken = c.papers / "Household/Bills/Energy/Eneco November.pdf"
    taken.parent.mkdir(parents=True)
    taken.write_bytes(b"their own file")
    file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    assert taken.read_bytes() == b"their own file"
    assert (c.papers / "Household/Bills/Energy/Eneco November (2).pdf").is_file()


@pytest.mark.spec("ARC-016.a")
def test_picking_a_place_asks_for_confirmation(c: C) -> None:
    service = c.i.instance.paper_copy
    with pytest.raises(CopyRefused) as refused:
        service.set_place("alex", "drive")
    assert refused.value.code == CONFIRM_UNENCRYPTED
    assert service.place() == "nowhere"
    service.set_place("alex", "drive", confirm=True)
    assert service.place() == "drive"
    (event,) = [e for e in events(c.i.instance, "setting") if e.code.startswith("paper_copy.")]
    assert event.code == "paper_copy.drive"


@pytest.mark.spec("ARC-016.b")
def test_turning_it_off_removes_what_autodo_wrote(c: C) -> None:
    file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    notes = c.papers / "Household" / "notes.txt"
    notes.write_text("my own notes", encoding="utf-8")
    c.i.instance.paper_copy.set_place("alex", "nowhere", remove=True)
    assert c.files() == ["Household/notes.txt"]
    codes = [e.code for e in events(c.i.instance, "setting")]
    assert "paper_copy.stopped_removed" in codes
    c.i.rig.claimed.clock.advance(minutes=5)
    assert "paper-copy" not in c.i.instance.job_intervals()


@pytest.mark.spec("STO-017.b")
def test_only_the_papers_folder_is_plain(c: C) -> None:
    data = pdf("Eneco", "Bill November")
    file_eneco(c, data)
    c.i.connect_google()
    c.i.instance.paper_copy.set_place("alex", "drive", confirm=True)
    outcome = c.i.instance.run_job("sync")
    assert outcome.status is JobStatus.SUCCEEDED, outcome.message
    assert "1 written" in outcome.message
    google = c.i.google
    papers = next(f for f in google.files.values() if f.name == "autodo papers")
    vault = google.folder(c.i.instance.keys.vault_id)
    assert vault is not None and papers.parents == []

    def under(f: object, root: str) -> bool:
        seen = getattr(f, "parents", [])
        while seen:
            if root in seen:
                return True
            parent = google.files.get(seen[0])
            seen = parent.parents if parent else []
        return False

    plain = [f for f in google.files.values() if under(f, papers.id) and f.content]
    assert [(f.name, f.content) for f in plain] == [("Eneco November.pdf", data)]
    for f in google.files.values():
        if under(f, vault.id) and f.name != "vault.json":
            assert b"Bill November" not in f.content, f.name
