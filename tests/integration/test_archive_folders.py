"""Folders, OCR, supersedes and retention of the document archive (documents/archive, MTR-011).

Every value is synthetic: example.com senders, fictional counterparties, scans made at runtime.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from autodo.archive import FOLDERS, REMOVE, SUPERSEDES, ActionRefused, FileSource
from autodo.core.archive.fields import FILE
from autodo.core.assistant.links import ABOUT, CONFIRMED
from autodo.core.jobs import JobStatus
from autodo.core.objects import ObjectStore
from autodo.ports.archive import Document
from autodo.ports.assistant import State
from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from tests.fixtures.followups import at, episodes, events, feedback, invoice_pdf
from tests.fixtures.ocr import FakeOcr, scan
from tests.fixtures.site import make_site
from tests.fixtures.synthetic.pdf import pdf
from tests.fixtures.triage import triaged
from tests.integration.test_archive import INVOICE, PDF, ArchiveSite

PNG = "image/png"
SUMMARY = {"from": "office@example.com", "subject": "Papers", "date": "2027-01-10", "text": ""}


@pytest.fixture(name="s")
def archive_site(tmp_path: Path) -> Iterator[ArchiveSite]:
    with triaged(tmp_path) as t:
        t.add(tidy=False)
        site = make_site(t.instance, t.rig.claimed.clock)
        yield ArchiveSite(t, site)


# ── helpers ─────────────────────────────────────────────────────────────────
def ocr(s: ArchiveSite) -> FakeOcr:
    engine = s.t.instance.options.ocr_engine
    assert isinstance(engine, FakeOcr)
    return engine


def folder(s: ArchiveSite, path: str, scope: int | None = None) -> int:
    found = s.t.instance.archive.tree(scope or s.t.household).find(path)
    assert found is not None, path
    return found


def make(s: ArchiveSite, *paths: str) -> None:
    """Folders made by ``alex``, each path's parent first."""
    archive = s.t.instance.archive
    for path in paths:
        *parent, name = [p.strip() for p in path.split("/")]
        above = folder(s, " / ".join(parent)) if parent else None
        archive.create_folder("alex", s.t.household, above, name)


def paths(s: ArchiveSite, scope: int | None = None) -> list[str]:
    tree = s.t.instance.archive.tree(scope or s.t.household)
    return [tree.path(i) for i in tree.ordered()]


def path_of(s: ArchiveSite, document: Document) -> str:
    now = s.t.instance.archive.document(document.item_id)
    return s.t.instance.archive.tree(now.scope_id).path(now.folder_id)


def file_from(
    s: ArchiveSite, mail_subject: str, name: str, content: bytes, fields: dict[str, Any], mime: str
) -> Document:
    """Deliver a ``document`` mail with one attachment and return what was filed from it."""
    t = s.t
    t.decisions[mail_subject] = ("document", 0.9, "a document to keep")
    t.fields[name] = fields
    t.deliver(mail_subject, attachments=((name, mime, content),))
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    (found,) = t.instance.archive.documents_from(t.mail(mail_subject).item_id)
    return found


def actions(s: ArchiveSite, tool: str) -> list[int]:
    with s.t.instance.store.session() as session:
        found = session.actions(limit=200)
    return [a.id for a in found if a.tool == tool]


def links(s: ArchiveSite, item_id: int, kind: str) -> list[int]:
    with s.t.instance.store.session() as session:
        return [
            k.to_item
            for k in session.links_of(item_id)
            if k.type == kind and k.from_item == item_id
        ]


def titles(s: ArchiveSite, superseded: bool = False) -> list[str]:
    listed = s.t.instance.archive.listing(superseded=superseded)
    return sorted(d.title for d in listed.documents)


# ── folders (ARC-006) ───────────────────────────────────────────────────────
@pytest.mark.spec("ARC-006.a")
def test_users_manage_folders(s: ArchiveSite) -> None:
    archive = s.t.instance.archive
    archive.create_folder("alex", s.t.household, None, "Insurance")
    archive.create_folder("alex", s.t.household, folder(s, "Insurance"), "Car")
    archive.rename_folder("alex", folder(s, "Insurance / Car"), "Vehicles")
    assert paths(s) == ["Insurance", "Insurance / Vehicles"]
    changes = events(s.t.instance, "folder")
    assert [e.actor for e in changes] == ["user:alex"] * 3
    assert sorted(e.summary for e in changes) == [
        "alex created the folder Insurance",
        "alex created the folder Insurance / Car",
        "alex renamed the folder Insurance / Car to Insurance / Vehicles",
    ]


@pytest.mark.spec("ARC-006.b")
def test_a_folder_that_holds_anything_is_not_removed(s: ArchiveSite) -> None:
    make(s, "Insurance")
    s.t.fields["policy.pdf"] = {"type": "policy", "title": "Home insurance", "folder": "Insurance"}
    found = s.file("Policy", "policy.pdf", pdf("Home insurance"), s.t.fields["policy.pdf"])
    assert path_of(s, found) == "Insurance"
    with pytest.raises(ActionRefused, match="holds 1 document"):
        s.t.instance.archive.remove_folder("alex", folder(s, "Insurance"))
    assert paths(s) == ["Insurance"]


# ── bootstrap (ARC-007) ─────────────────────────────────────────────────────
@pytest.mark.spec("ARC-007.a")
def test_bootstrap_in_an_empty_scope(s: ArchiveSite) -> None:
    s.t.taxonomy = ["Insurance", "Housing", "Taxes"]
    policy = {"type": "policy", "title": "Home insurance", "folder": "Insurance"}
    found = s.file("Policy", "policy.pdf", pdf("Home insurance"), policy)
    assert paths(s) == ["Housing", "Insurance", "Taxes"]
    assert path_of(s, found) == "Insurance"
    (request,) = s.t.taxonomy_requests
    assert "Family of four" in request["scope_context"]
    (bootstrap,) = actions(s, FOLDERS)
    s.t.instance.assistant.undo("alex", bootstrap)
    assert paths(s) == []
    assert path_of(s, found) == "Unsorted"


@pytest.mark.spec("ARC-007.b")
def test_no_bootstrap_where_folders_exist(s: ArchiveSite) -> None:
    make(s, "Papers")
    s.t.taxonomy = ["Insurance", "Housing", "Taxes"]
    s.file("Letter", "letter.pdf", pdf("A letter"), {"type": "letter", "title": "Road works"})
    assert s.t.taxonomy_requests == []
    assert paths(s) == ["Papers"]
    assert actions(s, FOLDERS) == []


# ── adopt and extend (ARC-008, ARC-002.c, ARC-003.d) ────────────────────────
@pytest.mark.spec("ARC-008.a")
def test_filing_into_an_existing_folder(s: ArchiveSite) -> None:
    make(s, "Insurance", "Housing")
    policy = {"type": "policy", "title": "Home insurance", "folder": "Insurance"}
    found = s.file("Policy", "policy.pdf", pdf("Home insurance"), policy)
    assert path_of(s, found) == "Insurance"
    assert s.t.file_requests[-1]["folders"] == ["Housing", "Insurance"]


@pytest.mark.spec("ARC-008.b")
def test_extending_with_a_new_folder(s: ArchiveSite) -> None:
    make(s, "Insurance")
    policy = {"type": "policy", "title": "Travel insurance", "folder": "Insurance / Travel"}
    found = s.file("Policy", "policy.pdf", pdf("Travel insurance"), policy)
    assert paths(s) == ["Insurance", "Insurance / Travel"]
    assert path_of(s, found) == "Insurance / Travel"


@pytest.mark.spec("ARC-002.c")
def test_undo_also_removes_a_folder_the_filing_created(s: ArchiveSite) -> None:
    make(s, "Insurance")
    policy = {"type": "policy", "title": "Travel insurance", "folder": "Insurance / Travel"}
    found = s.file("Policy", "policy.pdf", pdf("Travel insurance"), policy)
    (filing,) = [
        a
        for a in actions(s, FILE)
        if (s.t.instance.assistant.action(a).result or {}).get("item_id") == found.item_id
    ]
    s.t.instance.assistant.undo("alex", filing)
    assert paths(s) == ["Insurance"]
    assert s.t.instance.archive.documents() == []


@pytest.mark.spec("ARC-008.c")
def test_moving_a_document_is_a_correction(s: ArchiveSite) -> None:
    make(s, "Insurance", "Housing")
    policy = {"type": "policy", "title": "Home insurance", "folder": "Insurance"}
    found = s.file("Policy", "policy.pdf", pdf("Home insurance"), policy)
    assert found.call_id is not None
    s.t.instance.archive.move("alex", found.item_id, folder(s, "Housing"))
    assert path_of(s, found) == "Housing"
    mine = [e for e in episodes(s.t.instance, s.t.household) if e.item_id == found.item_id]
    assert [e.outcome for e in mine] == [Outcome.CORRECTED]
    assert feedback(s.t.instance, found.call_id) == [("alex", "disagree")]
    cases = s.t.rig.llm.personal_cases()
    assert [(c.workload, c.expect.get("folder")) for c in cases] == [
        ("document.extract_fields", "Housing")
    ]


@pytest.mark.spec("ARC-003.d")
def test_folder_and_supersedes_are_kept_only_if_valid(s: ArchiveSite) -> None:
    s.t.places["Elsewhere"] = s.t.bv
    other = {"type": "letter", "title": "BV letter", "counterparty": "Example Energy"}
    elsewhere = s.file("Elsewhere", "bv.pdf", pdf("Example Energy", "A letter"), other)
    assert elsewhere.scope_id == s.t.bv
    make(s, "A", "A / B", "A / B / C")
    odd = {
        "type": "policy",
        "title": "Energy policy",
        "counterparty": "Example Energy",
        "folder": "A / B / C / D",
        "supersedes": elsewhere.item_id,
    }
    found = s.file("Odd", "odd.pdf", pdf("Example Energy", "A policy"), odd)
    assert path_of(s, found) == "Unsorted"
    assert paths(s) == ["A", "A / B", "A / B / C"]
    assert links(s, found.item_id, SUPERSEDES) == []
    assert (found.doc_type, found.title, found.counterparty) == (
        "policy",
        "Energy policy",
        "Example Energy",
    )


# ── subjects as folders (ARC-009) ───────────────────────────────────────────
def _car(s: ArchiveSite, name: str = "Family car") -> int:
    made = s.t.instance.subjects.create("user:alex", s.t.household, name, "car")
    assert made is not None
    return made


def _file_about(s: ArchiveSite, subject_id: int, fields: dict[str, Any]) -> Document:
    """A mail ``about`` the subject, with a PDF filed from it."""
    s.t.deliver("Car insurance")
    assert s.t.sweep()[0] is JobStatus.SUCCEEDED
    mail_id = s.t.mail("Car insurance").item_id
    with s.t.instance.store.session() as session:
        session.add_link(
            mail_id, subject_id, ABOUT, 1000, CONFIRMED, s.t.instance.attribution("user:alex")
        )
    s.t.fields["car-policy.pdf"] = fields
    source = FileSource(mail_id, "1:car", "car-policy.pdf", PDF, pdf("Car insurance"), SUMMARY)
    s.t.instance.archive.file("assistant", s.t.household, source, "a policy to keep")
    (found,) = s.t.instance.archive.documents_from(mail_id)
    return found


@pytest.mark.spec("ARC-009.a")
def test_a_document_about_a_subject_goes_to_its_folder(s: ArchiveSite) -> None:
    car = _car(s)
    found = _file_about(s, car, {"type": "policy", "title": "Car insurance", "folder": "Insurance"})
    rows = s.t.instance.archive.folder_rows(s.t.household)
    assert [(r.path, r.subject_id, r.parent_id) for r in rows] == [("Family car", car, None)]
    assert path_of(s, found) == "Family car"
    assert links(s, found.item_id, ABOUT) == [car]


@pytest.mark.spec("ARC-009.b")
def test_a_subject_folder_follows_a_merge(s: ArchiveSite) -> None:
    car = _car(s)
    _file_about(s, car, {"type": "policy", "title": "Car insurance"})
    blue = _car(s, "Blue car")
    s.t.instance.subjects.merge("alex", car, blue)
    rows = s.t.instance.archive.folder_rows(s.t.household)
    assert [r.path for r in rows] == ["Blue car"]


# ── OCR (ARC-010, MTR-011.c) ────────────────────────────────────────────────
@pytest.mark.spec("ARC-010.a")
def test_a_scanned_pdf_is_read_by_ocr(s: ArchiveSite) -> None:
    data = scan("Gemeente Voorbeeld", "Aanslag afvalstoffenheffing 2027")
    ocr(s).scans[data] = "Gemeente Voorbeeld\nAanslag afvalstoffenheffing 2027"
    found = file_from(
        s, "Aanslag", "aanslag.pdf", data, {"type": "letter", "title": "Aanslag"}, PDF
    )
    assert "Aanslag afvalstoffenheffing 2027" in s.t.file_requests[-1]["file"]["text"]
    assert found.ocr_sha is not None and found.ocr_sha != found.object_sha
    store = ObjectStore(s.t.instance.backend, s.t.instance.keys)
    assert store.get(found.object_sha) == data
    assert s.t.instance.archive.ocr_content(found.item_id)[1].startswith(b"%PDF")
    assert s.t.instance.archive.content(found.item_id)[1] == data


@pytest.mark.spec("ARC-010.b")
def test_a_photo_is_read_by_ocr(s: ArchiveSite) -> None:
    data = b"\x89PNG\r\n\x1a\n" + b"synthetic receipt photo"
    ocr(s).scans[data] = "Example Bakery\nTotal EUR 4.50"
    receipt = {"type": "receipt", "title": "Bread", "amount": "4.50", "currency": "EUR"}
    found = file_from(s, "Receipt", "receipt.png", data, receipt, PNG)
    assert "Total EUR 4.50" in s.t.file_requests[-1]["file"]["text"]
    assert found.mime == PNG and found.ocr_sha is not None


@pytest.mark.spec("ARC-010.c")
def test_ocr_failure_files_without_text(s: ArchiveSite) -> None:
    data = scan("Gemeente Voorbeeld")
    engine = ocr(s)
    engine.scans[data] = "Gemeente Voorbeeld"
    engine.fail = True
    found = file_from(
        s, "Aanslag", "aanslag.pdf", data, {"type": "letter", "title": "Aanslag"}, PDF
    )
    assert s.t.file_requests[-1]["file"]["text"] == ""
    assert found.ocr_sha is None
    assert engine.calls == [PDF]


@pytest.mark.spec("MTR-011.c")
def test_an_image_attachment_is_filed_with_its_ocr_text(s: ArchiveSite) -> None:
    data = b"\x89PNG\r\n\x1a\n" + b"synthetic receipt photo"
    ocr(s).scans[data] = "Example Bakery\nTotal EUR 4.50"
    s.t.fields["receipt.png"] = {"type": "receipt", "title": "Bread"}
    s.t.deliver("Your receipt", attachments=(("receipt.png", PNG, data),))
    assert s.t.sweep()[0] is JobStatus.SUCCEEDED
    (found,) = s.t.instance.archive.documents_from(s.t.mail("Your receipt").item_id)
    assert found.filename == "receipt.png"
    assert "Example Bakery" in s.t.file_requests[-1]["file"]["text"]


# ── supersedes (ARC-011) ────────────────────────────────────────────────────
@pytest.mark.spec("ARC-011.a")
def test_a_renewed_contract_supersedes_the_old_one(s: ArchiveSite) -> None:
    s.site.clock.now = at("2027-01-15")
    old_fields = {
        "type": "contract",
        "title": "Energy contract 2026",
        "counterparty": "Example Energy",
        "date": "2026-03-01",
        "end_date": "2027-03-01",
    }
    old = s.file("Energy 2026", "energy-2026.pdf", pdf("Example Energy", "2026"), old_fields)
    (todo,) = s.t.instance.todos.following(old.item_id)
    assert todo.title == "Decide on renewal: Energy contract 2026"
    new_fields = {
        **old_fields,
        "title": "Energy contract 2027",
        "date": "2027-02-01",
        "end_date": "2028-03-01",
        "supersedes": old.item_id,
    }
    new = s.file("Energy 2027", "energy-2027.pdf", pdf("Example Energy", "2027"), new_fields)
    assert [e["id"] for e in s.t.file_requests[-1]["earlier"]] == [old.item_id]
    assert links(s, new.item_id, SUPERSEDES) == [old.item_id]
    successor = s.t.instance.archive.view(old.item_id).successor
    assert successor is not None and successor.title == "Energy contract 2027"
    assert s.t.instance.todos.todo(todo.item_id).state is TodoState.DONE


def _pair(s: ArchiveSite) -> tuple[Document, Document]:
    letter = {"type": "letter", "title": "Rules 2026", "counterparty": "Example Club"}
    old = s.file("Rules 2026", "rules-2026.pdf", pdf("Example Club", "2026"), letter)
    newer = {**letter, "title": "Rules 2027", "supersedes": old.item_id}
    new = s.file("Rules 2027", "rules-2027.pdf", pdf("Example Club", "2027"), newer)
    assert links(s, new.item_id, SUPERSEDES) == [old.item_id]
    return old, new


@pytest.mark.spec("ARC-011.c")
def test_superseded_documents_are_hidden(s: ArchiveSite) -> None:
    old, new = _pair(s)
    assert titles(s) == ["Rules 2027"]
    assert titles(s, superseded=True) == ["Rules 2026", "Rules 2027"]
    assert s.t.instance.archive.listing(superseded=True).superseded == {old.item_id}
    assert new.item_id != old.item_id


@pytest.mark.spec("ARC-011.b")
def test_a_user_clears_a_supersedes_link(s: ArchiveSite) -> None:
    old, new = _pair(s)
    s.t.instance.archive.set_supersedes("alex", new.item_id, None)
    assert links(s, new.item_id, SUPERSEDES) == []
    assert s.t.instance.archive.view(old.item_id).successor is None
    assert s.t.instance.archive.view(new.item_id).predecessors == ()
    assert titles(s) == ["Rules 2026", "Rules 2027"]


# ── retention (ARC-012) ─────────────────────────────────────────────────────
@pytest.mark.spec("ARC-012.a")
def test_keep_until_of_a_business_record(s: ArchiveSite) -> None:
    found = s.file("Invoice", "invoice.pdf", invoice_pdf(), INVOICE)
    assert s.t.instance.archive.view(found.item_id).keep_until == date(2034, 12, 31)
    assert s.t.instance.archive.listing().keep[found.item_id] == date(2034, 12, 31)


@pytest.mark.spec("ARC-012.b")
def test_removing_a_business_record_too_early_is_refused(s: ArchiveSite) -> None:
    found = s.file("Invoice", "invoice.pdf", invoice_pdf(), INVOICE)
    s.site.clock.now = at("2030-06-01")
    with pytest.raises(ActionRefused, match="2034-12-31"):
        s.t.instance.archive.remove("alex", found.item_id)
    assert titles(s) == ["Invoice 2027-001"]


@pytest.mark.spec("ARC-012.c")
def test_removing_a_letter_and_undoing_it(s: ArchiveSite) -> None:
    make(s, "Letters")
    letter = {"type": "letter", "title": "Road works", "folder": "Letters"}
    found = s.file("Letter", "letter.pdf", pdf("Road works"), letter)
    s.t.instance.archive.remove("alex", found.item_id)
    assert titles(s) == []
    store = ObjectStore(s.t.instance.backend, s.t.instance.keys)
    assert store.get(found.object_sha) == pdf("Road works")
    (removal,) = actions(s, REMOVE)
    assert s.t.instance.assistant.action(removal).state is State.APPLIED
    s.t.instance.assistant.undo("alex", removal)
    assert titles(s) == ["Road works"]
    assert path_of(s, found) == "Letters"
