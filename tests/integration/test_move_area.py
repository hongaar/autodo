"""Moving a mail or a paper to another area (SCP-016, ARC-027, MTR-028).

Every value is synthetic: example.com senders, fictional counterparties, PDFs made at runtime.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.archive import ActionRefused
from autodo.ports.assistant import State
from autodo.ports.todos import TodoState
from tests.fixtures.folders import make_folders
from tests.fixtures.followups import episodes, events
from tests.fixtures.site import make_site
from tests.fixtures.synthetic.pdf import pdf
from tests.fixtures.triage import LABEL, MARK_READ, MOVE, Triaged, triaged
from tests.integration.test_archive import ArchiveSite


@pytest.fixture(name="s")
def archive_site(tmp_path: Path) -> Iterator[ArchiveSite]:
    with triaged(tmp_path) as t:
        t.add(tidy=False)
        yield ArchiveSite(t, make_site(t.instance, t.rig.claimed.clock))


@pytest.fixture(name="t")
def tidy_site(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.add()
        yield made


def scope_of(s: ArchiveSite, item_id: int) -> int:
    return s.t.instance.scopes.item(item_id).scope_id


def todo(s: ArchiveSite, title: str, follows_up: int) -> int:
    done = s.t.instance.assistant.request(
        "todo.create", s.t.household, {"title": title, "follows_up": follows_up}, "a test"
    )
    (found,) = [x for x in s.t.instance.todos.following(follows_up) if x.title == title]
    assert done.state == "applied"
    return found.item_id


def path_of(s: ArchiveSite, item_id: int) -> str:
    archive = s.t.instance.archive
    doc = archive.document(item_id)
    return archive.tree(doc.scope_id).path(doc.folder_id)


# ── what goes along (SCP-016) ───────────────────────────────────────────────
def mail_with_todos(s: ArchiveSite) -> tuple[int, int, int, int, int]:
    t = s.t
    make_folders(t.instance, t.household, "Receipts / Travel")
    fields = {"type": "letter", "title": "Travel summary November", "folder": "Receipts / Travel"}
    doc = s.file("Travel summary", "summary.pdf", pdf("Travel summary"), fields)
    t.deliver("Other trip")
    t.sweep()
    mail = t.mail("Travel summary").item_id
    other = t.mail("Other trip").item_id
    only = todo(s, "Claim the trip", mail)
    done = todo(s, "Check the summary", mail)
    t.instance.todos.set_state("alex", done, TodoState.DONE)
    both = todo(s, "Compare both trips", mail)
    t.instance.subjects.link("user:alex", both, other, "follows_up", "both trips")
    return mail, doc.item_id, only, done, both


@pytest.mark.spec("SCP-016.a")
def test_its_todo_and_papers_go_along(s: ArchiveSite) -> None:
    mail, doc, only, done, both = mail_with_todos(s)
    s.t.instance.mail.move_area("alex", mail, s.t.bv)
    assert [scope_of(s, i) for i in (mail, doc, only)] == [s.t.bv] * 3
    assert [scope_of(s, i) for i in (done, both)] == [s.t.household] * 2
    assert path_of(s, doc) == "Receipts / Travel"


@pytest.mark.spec("SCP-016.b")
def test_undo_brings_it_all_back(s: ArchiveSite) -> None:
    mail, doc, only, _done, _both = mail_with_todos(s)
    came_from = s.t.instance.mail.move_area("alex", mail, s.t.bv)
    s.t.instance.mail.move_area("alex", mail, came_from, back=True)
    assert [scope_of(s, i) for i in (mail, doc, only)] == [s.t.household] * 3
    assert path_of(s, doc) == "Receipts / Travel"


# ── a paper to another area (ARC-027) ───────────────────────────────────────
@pytest.mark.spec("ARC-027.a")
def test_moving_to_another_area_keeps_the_folder(s: ArchiveSite) -> None:
    make_folders(s.t.instance, s.t.household, "Bills / Health")
    fields = {"type": "letter", "title": "Bill 2026-1187", "folder": "Bills / Health"}
    doc = s.file("Dentist", "bill.pdf", pdf("Bill 2026-1187"), fields).item_id
    archive = s.t.instance.archive
    assert archive.tree(s.t.bv).find("Bills") is None
    came_from, area = archive.move("alex", doc, None, area=s.t.bv)
    assert (came_from, area) == ("Bills / Health", s.t.household)
    assert scope_of(s, doc) == s.t.bv
    assert path_of(s, doc) == "Bills / Health"
    assert archive.tree(s.t.household).find("Bills") is None
    (moved,) = [e for e in events(s.t.instance, "item") if e.code == "item.moved"]
    assert (moved.facts["old"], moved.facts["area"]) == ("Household", "Example BV")
    assert any("Example BV" in e.what for e in episodes(s.t.instance, s.t.bv))
    archive.move("alex", doc, came_from, area=area, back=True)
    assert (scope_of(s, doc), path_of(s, doc)) == (s.t.household, "Bills / Health")


def test_moving_to_an_area_that_does_not_exist_is_refused(s: ArchiveSite) -> None:
    fields = {"type": "bill", "title": "Bill 7", "folder": "Bills"}
    doc = s.file("Seven", "seven.pdf", pdf("Bill 7"), fields).item_id
    with pytest.raises(ActionRefused):
        s.t.instance.archive.move("alex", doc, None, area=9999)
    assert scope_of(s, doc) == s.t.household


# ── a mail to another area (MTR-028) ────────────────────────────────────────
@pytest.mark.spec("MTR-028.a")
def test_mailbox_proposals_follow_the_area(t: Triaged) -> None:
    t.level(LABEL, "act")
    t.decisions["Newsletter"] = ("fyi", 0.9, "for reading")
    t.deliver("Newsletter")
    t.sweep()
    before = t.actions("Newsletter")
    applied = [a for a in before if a.state is State.APPLIED]
    pending = [a for a in before if a.state is State.PROPOSED]
    assert [str(a.inputs.get("label")) for a in applied] == ["Household"]
    assert sorted(a.tool for a in pending) == [MARK_READ, MOVE]
    t.instance.mail.move_area("alex", t.mail("Newsletter").item_id, t.bv)
    after = {a.id: a for a in t.actions("Newsletter")}
    assert all(after[a.id].state is State.REJECTED for a in pending)
    assert after[applied[0].id].state is State.APPLIED
    new = [a for a in after.values() if a.id not in {b.id for b in before}]
    assert sorted(a.tool for a in new) == sorted([LABEL, MARK_READ, MOVE])
    assert all(a.state is State.PROPOSED and a.scope_id == t.bv for a in new)
    assert [str(a.inputs["label"]) for a in new if a.tool == LABEL] == ["Example BV"]
