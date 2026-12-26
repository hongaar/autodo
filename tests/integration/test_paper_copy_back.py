"""Changes in the papers copy come back into autodo (ARC-033 to ARC-038, STO-025). Temporary
folders, fake Google Drive and Proton Drive, synthetic papers only."""

from __future__ import annotations

import shutil

import pytest

from autodo.paper_copy import ACTOR
from autodo.ports.assistant import State
from autodo.ports.scopes import Outcome
from autodo.receipt import Receipt
from tests.fixtures.followups import episodes
from tests.fixtures.inbox import inbox_files
from tests.fixtures.synthetic.pdf import pdf
from tests.integration.test_paper_copy import NAME, PDF, C, c, file_eneco

__all__ = ["c"]


def actions(c: C, tool: str) -> list[object]:
    with c.i.instance.store.session() as session:
        return list(session.actions(tool=tool, actor=ACTOR))


def titles(c: C) -> list[str]:
    return sorted(d.title for d in c.i.instance.archive.documents())


def folder_of(c: C, item_id: int) -> str:
    archive = c.i.instance.archive
    doc = archive.document(item_id)
    return archive.tree(doc.scope_id).path(doc.folder_id)


def problems(c: C) -> list[tuple[str, str]]:
    cards = [card for card in c.i.instance.today.cards() if card.problem]
    return [(card.cause.kind, card.cause.name) for card in cards if card.cause is not None]


@pytest.mark.spec("ARC-033.a")
def test_a_file_put_in_an_area_folder_is_taken_in(c: C) -> None:
    file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    asked = len(c.i.assign_requests)
    water = c.papers / "Household/Bills/Water bill.pdf"
    data = pdf("Example Water", "Bill for December")
    water.write_bytes(data)
    c.i.fields["Water bill.pdf"] = {
        "type": "letter",
        "title": "Something else",
        "folder": "Contracts",
    }
    assert "1 taken in" in c.run()
    (doc,) = [d for d in c.i.instance.archive.documents() if d.title == "Water bill"]
    assert folder_of(c, doc.item_id) == "Bills"
    (row,) = [f for f in inbox_files(c.i.instance) if f.name == "Water bill.pdf"]
    assert (row.origin, row.path) == ("cloud folder", "Household/Bills/Water bill.pdf")
    assert len(c.i.assign_requests) == asked
    assert water.read_bytes() == data
    assert "Household/Bills/Water bill.pdf" in c.files()
    assert "up to date" in c.run()


@pytest.mark.spec("ARC-033.b")
def test_an_area_named_inbox(c: C) -> None:
    from tests.fixtures.areas import area

    inbox = area(c.i.instance, "Inbox").id
    c.i.fields[NAME] = {"type": "letter", "title": "Eneco November"}
    c.i.upload((NAME, PDF, pdf("Eneco", "Bill November")), scope=inbox)
    c.on()
    c.run()
    assert "Inbox (area)/Eneco November.pdf" in c.files()
    assert not any(f.startswith("Inbox/") for f in c.files())


@pytest.mark.spec("ARC-033.c")
def test_an_edited_file_supersedes_the_original(c: C) -> None:
    original = file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    copied = c.papers / "Household/Bills/Energy/Eneco November.pdf"
    edited = pdf("Eneco", "Bill November", "With my notes")
    copied.write_bytes(edited)
    c.run()
    archive = c.i.instance.archive
    newer = [d for d in archive.documents() if d.item_id != original]
    (doc,) = newer
    assert folder_of(c, doc.item_id) == "Bills / Energy"
    assert archive.content(doc.item_id)[1] == edited
    with c.i.instance.store.session() as session:
        assert (doc.item_id, original) in session.supersedes_pairs()
    assert copied.read_bytes() == edited
    assert c.files() == ["Household/Bills/Energy/Eneco November.pdf"]
    c.run()
    assert copied.read_bytes() == edited


@pytest.mark.spec("ARC-034.a")
def test_a_file_moved_in_the_copy(c: C) -> None:
    doc = file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    moved = c.papers / "Household/Contracts/Energy/Eneco November.pdf"
    moved.parent.mkdir(parents=True)
    (c.papers / "Household/Bills/Energy/Eneco November.pdf").rename(moved)
    assert "1 moved" in c.run()
    assert folder_of(c, doc) == "Contracts / Energy"
    mine = [e for e in episodes(c.i.instance, c.i.household) if e.item_id == doc]
    assert [e.outcome for e in mine] == [Outcome.CORRECTED]
    (action,) = actions(c, "archive.move")
    assert action.state is State.APPLIED  # type: ignore[attr-defined]
    assert c.files() == ["Household/Contracts/Energy/Eneco November.pdf"]
    assert "up to date" in c.run()


@pytest.mark.spec("ARC-034.b")
def test_a_file_renamed_in_the_copy(c: C) -> None:
    doc = file_eneco(c, pdf("Eneco", "Bill November"))
    c.i.connect_google()
    c.i.instance.paper_copy.set_place("alex", "google_drive", confirm=True)
    c.run()
    google = c.i.google
    (found,) = [f for f in google.files.values() if f.name == NAME]
    found.name = "Eneco 2026-11.pdf"
    uploads = len([r for r in google.requests if "upload" in r[1]])
    c.run()
    assert c.i.instance.archive.document(doc).title == "Eneco 2026-11"
    assert len([r for r in google.requests if "upload" in r[1]]) == uploads
    names = [f.name for f in google.files.values() if f.content]
    assert "Eneco 2026-11.pdf" in names and NAME not in names


@pytest.mark.spec("ARC-035.a")
def test_a_file_removed_from_the_copy(c: C) -> None:
    c.i.fields["letter.pdf"] = {"type": "letter", "title": "Letter", "folder": "Contracts"}
    (got,) = c.i.upload(
        ("letter.pdf", PDF, pdf("Example Municipality", "A letter")), scope=c.i.household
    )
    (doc,) = c.i.instance.archive.documents_from(got.item_id)
    c.i.connect_proton(default=False)
    c.run()
    root = c.i.proton.state / "drive" / "my-files" / "autodo papers"
    (root / "Household/Contracts/Letter.pdf").unlink()
    calls = len(c.i.proton.calls())
    assert "1 removed" in c.run()
    assert titles(c) == []
    (action,) = actions(c, "archive.remove")
    assert action.state is State.APPLIED  # type: ignore[attr-defined]
    assert c.i.instance.assistant.tool("archive.remove").undoable
    later = [str(x["argv"][:2]) for x in c.i.proton.calls()[calls:]]  # type: ignore[index]
    assert "['filesystem', 'upload']" not in later
    assert doc.item_id not in [d.item_id for d in c.i.instance.archive.documents()]


@pytest.mark.spec("ARC-035.b")
def test_a_business_record_is_kept(c: C) -> None:
    today = c.i.instance.archive.today().isoformat()
    c.i.fields["invoice.pdf"] = {"type": "invoice", "title": "Invoice 7", "date": today}
    c.i.upload(("invoice.pdf", PDF, pdf("Example Supplier", "Invoice 7")), scope=c.i.household)
    c.on()
    c.run()
    (path,) = c.files()
    (c.papers / path).unlink()
    c.run()
    assert titles(c) == ["Invoice 7"]
    assert c.files() == [path]
    ((kind, name),) = problems(c)
    assert (kind, name) == ("kept", "Invoice 7")
    (card,) = [card for card in c.i.instance.today.cards() if card.problem]
    assert card.cause is not None and card.cause.until is not None
    assert card.cause.until[:4] == str(int(today[:4]) + 7)
    assert c.i.instance.today.done("alex", card.id)
    assert problems(c) == []


@pytest.mark.spec("ARC-036.a")
def test_a_new_file_at_the_top_goes_the_inbox_way(c: C) -> None:
    c.i.instance.inbox.set_default_scope("alex", c.i.household)
    c.i.fields["policy.pdf"] = {"type": "policy", "title": "Travel policy", "folder": "Insurance"}
    c.on()
    c.run()
    (c.papers / "policy.pdf").write_bytes(pdf("Example Insurer", "Travel policy"))
    assert "1 taken in" in c.run()
    (doc,) = c.i.instance.archive.documents()
    assert (doc.scope_id, folder_of(c, doc.item_id)) == (c.i.household, "Insurance")
    assert c.files() == ["Household/Insurance/Travel policy.pdf"]
    assert "taken in" not in c.run()
    assert len(c.i.instance.archive.documents()) == 1


@pytest.mark.spec("ARC-037.a")
def test_a_top_folder_that_is_no_area(c: C) -> None:
    file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    (c.papers / "Household").rename(c.papers / "Home")
    (c.papers / "Home" / "notes.pdf").write_bytes(pdf("My own notes"))
    c.run()
    names = [s.name for s in c.i.instance.scopes.scopes()]
    assert "Home" not in names and "Household" in names
    assert titles(c) == ["Eneco November"]
    assert c.files() == [
        "Home/Bills/Energy/Eneco November.pdf",
        "Home/notes.pdf",
        "Household/Bills/Energy/Eneco November.pdf",
    ]
    assert problems(c) == [("folder", "Home")]
    c.run()
    assert titles(c) == ["Eneco November"]


@pytest.mark.spec("ARC-038.a")
def test_the_app_wins(c: C) -> None:
    doc = file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    c.i.instance.archive.move("alex", doc, "Housing")
    moved = c.papers / "Household/Contracts/Eneco November.pdf"
    moved.parent.mkdir(parents=True)
    (c.papers / "Household/Bills/Energy/Eneco November.pdf").rename(moved)
    c.run()
    assert folder_of(c, doc) == "Housing"
    assert c.files() == ["Household/Housing/Eneco November.pdf"]
    assert actions(c, "archive.move") == []


@pytest.mark.spec("ARC-038.b")
def test_putting_a_change_back(c: C) -> None:
    doc = file_eneco(c, pdf("Eneco", "Bill November"))
    c.on()
    c.run()
    moved = c.papers / "Household/Contracts/Energy/Eneco November.pdf"
    moved.parent.mkdir(parents=True)
    (c.papers / "Household/Bills/Energy/Eneco November.pdf").rename(moved)
    c.run()
    (action,) = actions(c, "archive.move")
    [line] = [x for x in Receipt(c.i.instance).lines() if x.code == "move_paper"]
    assert [m.action.id for m in line.members] == [action.id]  # type: ignore[attr-defined]
    Receipt(c.i.instance).put_back("alex", line.id)
    assert folder_of(c, doc) == "Bills / Energy"
    c.run()
    assert c.files() == ["Household/Bills/Energy/Eneco November.pdf"]


@pytest.mark.spec("STO-025.a")
def test_google_drive_lists_only_its_own_files(c: C) -> None:
    file_eneco(c, pdf("Eneco", "Bill November"))
    c.i.connect_google()
    c.i.instance.paper_copy.set_place("alex", "google_drive", confirm=True)
    c.run()
    google = c.i.google
    household = next(f for f in google.files.values() if f.name == "Household")
    google.put_foreign(household.id, "scan.pdf", pdf("Someone else's scan"))
    assert "taken in" not in c.run()
    assert titles(c) == ["Eneco November"]
    assert "scan.pdf" in google.names_in(household.id)


def test_a_moved_file_is_found_without_ids(c: C) -> None:
    """Without the place's ids, a move is found by size and sha256 (ARC-034)."""
    doc = file_eneco(c, pdf("Eneco", "Bill November"))
    c.i.connect_proton(default=False)
    c.run()
    root = c.i.proton.state / "drive" / "my-files" / "autodo papers"
    (root / "Household/Contracts").mkdir(parents=True, exist_ok=True)
    shutil.move(root / "Household/Bills/Energy" / NAME, root / "Household/Contracts" / NAME)
    assert "1 moved" in c.run()
    assert folder_of(c, doc) == "Contracts"
