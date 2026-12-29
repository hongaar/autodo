"""The receipt, Put it back, and proposals as questions (change ``do-it-tell-me-after``).

ACT-008.a-c, ACT-009.a-c, ACT-010.a, ACT-011.a-c, ACT-012.a.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from autodo.core.generations import PUBLISHED
from autodo.core.jobs import JobFailed, JobRunner
from autodo.logbook import Logbook
from autodo.ports.assistant import State
from autodo.ports.jobs import JobStatus
from autodo.ports.scopes import Outcome
from autodo.receipt import Receipt, ReceiptLine
from autodo.scopes import ActionRefused
from tests.fixtures.assistant import action, item, scope, svc
from tests.fixtures.llm import Rig
from tests.fixtures.synthetic.assistant import STUCK, folder_of, tag_of


def receipt(rig: Rig) -> Receipt:
    return Receipt(rig.instance)


def folder(rig: Rig, item_id: int) -> str:
    with rig.instance.store.session() as session:
        return folder_of(session, item_id)


def file(rig: Rig, scope_id: int, item_id: int, folder: str = "Energy") -> int:
    done = svc(rig).request(
        "example.file", scope_id, {"item_id": item_id, "folder": folder}, "Bills go there."
    )
    assert done.state == "applied", done
    return done.action_id or 0


def in_a_run(
    rig: Rig,
    job: str,
    work: Callable[[], object],
    message: str = "done",
    status: JobStatus = JobStatus.SUCCEEDED,
) -> None:
    instance = rig.instance
    runner = JobRunner(
        instance.store, instance.instance_id, lambda _name: _no_lock(), instance.clock
    )

    def run() -> str:
        work()
        if status is JobStatus.FAILED:
            raise JobFailed(message)
        return message

    assert runner.run(job, run).status is status


class _no_lock:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *_: object) -> None:
        return None


def backup(rig: Rig) -> None:
    in_a_run(rig, "sync", lambda: None, f"{PUBLISHED} 1")


def line_of(rig: Rig, action_id: int) -> ReceiptLine:
    return receipt(rig).line(f"a{action_id}")


# ── ACT-008 ─────────────────────────────────────────────────────────────────
def _propose_rename(rig: Rig, scope_id: int, letter: int) -> int:
    done = svc(rig).request(
        "example.rename", scope_id, {"item_id": letter, "tag": "bill"}, "the scan has no name"
    )
    assert done.state == "proposed"
    return done.action_id or 0


@pytest.mark.spec("ACT-008.a")
def test_a_reversible_proposal_is_answered_on_the_card(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    action_id = _propose_rename(rig, household.id, letter)
    [card] = svc(rig).proposal_cards()
    assert (card.action.id, card.kind, card.code) == (action_id, "question", "rename_paper")
    assert (card.action.scope_id, card.action.reason) == (household.id, "the scan has no name")
    svc(rig).answer_proposal("alex", action_id, yes=True)
    done = action(rig, action_id)
    assert (done.state, done.decided_by) == (State.APPLIED, "user:alex")
    assert svc(rig).proposal_cards() == []


@pytest.mark.spec("ACT-008.b")
def test_an_irreversible_proposal_opens_first(rig: Rig) -> None:
    household = scope(rig)
    done = svc(rig).request("example.send", household.id, {}, "Reply to the school.")
    [card] = svc(rig).proposal_cards()
    assert (card.kind, card.undoable) == ("do", False)
    with pytest.raises(ActionRefused, match="open it to approve it"):
        svc(rig).answer_proposal("alex", done.action_id or 0, yes=True)
    assert action(rig, done.action_id).state is State.PROPOSED


@pytest.mark.spec("ACT-008.c")
def test_no_is_a_rejection(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    action_id = _propose_rename(rig, household.id, letter)
    svc(rig).answer_proposal("alex", action_id, yes=False)
    assert action(rig, action_id).state is State.REJECTED
    with rig.instance.store.session() as session:
        assert tag_of(session, letter) == ""
    latest = rig.instance.scopes.memory(household.id).episodes[0]
    assert latest.outcome is Outcome.REJECTED


# ── ACT-009 ─────────────────────────────────────────────────────────────────
def _a_day_and_today(rig: Rig) -> tuple[int, int, int]:
    household = scope(rig)
    match = svc(rig).request("example.flag", household.id, {}, "It matches the bill.")
    rig.claimed.clock.advance(days=1)
    filed = file(rig, household.id, item(rig, household.id, "Energy bill"))
    renamed = _propose_rename(rig, household.id, item(rig, household.id))
    svc(rig).approve("alex", renamed)
    tagged = svc(rig).request(
        "example.tag", household.id, {"item_id": item(rig, household.id), "tag": "trip"}, "A trip."
    )
    assert tagged.state == "applied"
    backup(rig)
    return match.action_id or 0, filed, renamed


@pytest.mark.spec("ACT-009.a")
def test_one_timeline(rig: Rig) -> None:
    svc(rig).set_kind("alex", "example.flag", "do")
    match, filed, renamed = _a_day_and_today(rig)
    lines = receipt(rig).lines()
    days = sorted({line.at.date() for line in lines}, reverse=True)
    assert len(days) == 2
    today = [line for line in lines if line.at.date() == days[0]]
    assert [(line.code, line.how, line.place, line.undo) for line in today] == [
        ("example_tag", "own", None, "can"),
        ("rename_paper", "asked", "papers", "can"),
        ("file_paper", "own", "papers", "can"),
    ]
    assert today[2].titles == ("Energy bill",)
    [yesterday] = [line for line in lines if line.at.date() == days[1]]
    assert yesterday.id == f"a{match}"
    assert (filed, renamed) == (int(today[2].id[1:]), int(today[1].id[1:]))


@pytest.mark.spec("ACT-009.b")
def test_filtered_by_place_and_by_how(rig: Rig) -> None:
    svc(rig).set_kind("alex", "example.flag", "do")
    _a_day_and_today(rig)
    counts, _, days = receipt(rig).view(lambda _scope: True, place="papers", how=None)
    assert counts["papers"] == 2 and counts["mail"] == 1
    assert [line.code for _day, lines in days for line in lines] == [
        "rename_paper",
        "file_paper",
    ]
    counts, _, days = receipt(rig).view(lambda _scope: True, place="papers", how="own")
    assert counts["papers"] == 1
    assert [line.code for _day, lines in days for line in lines] == ["file_paper"]
    _, _, days = receipt(rig).view(lambda _scope: True, place=None, how="asked")
    assert [line.code for _day, lines in days for line in lines] == ["rename_paper"]


@pytest.mark.spec("ACT-020.a")
def test_counted_since_yesterday(rig: Rig) -> None:
    household = scope(rig)
    file(rig, household.id, item(rig, household.id, "Old bill"))
    rig.claimed.clock.advance(days=2)
    file(rig, household.id, item(rig, household.id, "Yesterday's bill"))
    rig.claimed.clock.advance(days=1)
    wrong = file(rig, household.id, item(rig, household.id, "Today's bill"))
    counts, recent, days = receipt(rig).view(lambda _scope: True, place=None, how=None)
    assert (counts["papers"], recent["papers"], len(days)) == (3, 2, 3)
    receipt(rig).put_back("alex", f"a{wrong}")
    counts, recent, _ = receipt(rig).view(lambda _scope: True, place=None, how=None)
    assert (counts["papers"], recent["papers"]) == (2, 1)
    receipt(rig).undo("alex", f"a{wrong}")
    _, recent, _ = receipt(rig).view(lambda _scope: True, place=None, how=None)
    assert recent["papers"] == 2


@pytest.mark.spec("ACT-009.c")
def test_a_users_own_presses_are_not_autodos(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    svc(rig).request(
        "example.file", household.id, {"item_id": letter, "folder": "Done"}, actor="user:alex"
    )
    assert receipt(rig).lines() == []


@pytest.mark.spec("ACT-009.d")
def test_only_a_real_backup_is_a_line(rig: Rig) -> None:
    backup(rig)
    in_a_run(rig, "sync", lambda: None, "everything is up to date (generation 1)")
    in_a_run(rig, "sync", lambda: None, f"{PUBLISHED} 2", JobStatus.FAILED)
    assert receipt(rig).lines() == []
    days, _ = Logbook(rig.instance).view("backups")
    assert {(e.code, e.count) for _, lines in days for e in lines} == {
        ("backup.made", 1),
        ("backup.failed", 1),
    }


# ── ACT-010 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-010.a")
def test_fourteen_newsletters_are_one_line(rig: Rig) -> None:
    household = scope(rig)
    letters = [item(rig, household.id, f"Newsletter {n}") for n in range(14)]
    in_a_run(rig, "mail-sweep", lambda: [file(rig, household.id, i, "Archive") for i in letters])
    [line] = receipt(rig).lines()
    assert (line.count, line.undo) == (14, "can")
    assert [m.title for m in line.members] == [f"Newsletter {n}" for n in range(14)]


# ── ACT-011 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-011.a")
def test_put_back_and_listed(rig: Rig) -> None:
    household = scope(rig)
    bill = item(rig, household.id)
    filed = file(rig, household.id, bill)
    receipt(rig).put_back("alex", f"a{filed}")
    assert folder(rig, bill) == ""
    done = action(rig, filed)
    assert (done.state, done.undone_by) == (State.UNDONE, "user:alex")
    assert line_of(rig, filed).undo == "done"


@pytest.mark.spec("ACT-011.b")
def test_all_or_nothing(rig: Rig) -> None:
    household = scope(rig)
    mails = [item(rig, household.id, f"Order {n}") for n in range(5)]
    in_a_run(rig, "mail-sweep", lambda: [file(rig, household.id, i) for i in mails])
    STUCK.add(mails[3])
    [line] = receipt(rig).lines()
    with pytest.raises(ActionRefused, match="undo failed"):
        receipt(rig).put_back("alex", line.id)
    assert [folder(rig, i) for i in mails] == ["Energy"] * 5
    assert {m.action.state for m in receipt(rig).line(line.id).members} == {State.APPLIED}
    assert receipt(rig).line(line.id).error == "put_back_failed"


@pytest.mark.spec("ACT-011.c")
def test_nothing_to_put_back(rig: Rig) -> None:
    household = scope(rig)
    sent = svc(rig).request("example.send", household.id, {}, "Reply to the school.")
    svc(rig).approve("alex", sent.action_id or 0)
    lines = receipt(rig).lines()
    assert [(line.code, line.undo) for line in lines] == [("send_reply", "never")]
    with pytest.raises(ActionRefused, match="nothing to put back"):
        receipt(rig).put_back("alex", lines[0].id)


# ── ACT-012 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-012.a")
def test_back_again(rig: Rig) -> None:
    household = scope(rig)
    bill = item(rig, household.id)
    filed = file(rig, household.id, bill)
    receipt(rig).put_back("alex", f"a{filed}")
    receipt(rig).undo("alex", f"a{filed}")
    assert folder(rig, bill) == "Energy"
    line = line_of(rig, filed)
    assert line.undo == "can"
    [member] = line.members
    again = member.current
    assert (again.restores, again.actor, again.state) == (filed, "user:alex", State.APPLIED)
    receipt(rig).put_back("alex", f"a{filed}")
    assert folder(rig, bill) == ""
    assert line_of(rig, filed).undo == "done"


def test_a_gone_target_is_not_applied_again(rig: Rig) -> None:
    from tests.fixtures.synthetic.assistant import REMOVED

    household = scope(rig)
    bill = item(rig, household.id)
    filed = file(rig, household.id, bill)
    receipt(rig).put_back("alex", f"a{filed}")
    REMOVED[bill] = "the paper was deleted"
    with pytest.raises(ActionRefused, match="gone"):
        receipt(rig).undo("alex", f"a{filed}")
    assert folder(rig, bill) == ""
    assert line_of(rig, filed).error == "gone"
