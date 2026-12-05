"""The briefing's sections, per user.

BRF-002.a/b, BRF-003.a, BRF-004.a, BRF-005.a, and the briefing parts of AUT-004.c/d and AUT-007.a.
The page itself (BRF-001.a) is in tests/integration/web.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from autodo.briefing import Briefing
from autodo.core.llm.router import NO_MODEL
from autodo.ports.assistant import ASSISTANT, NewAction, State
from tests.fixtures.assistant import item, level, scope, svc, tag
from tests.fixtures.llm import Rig


def visit(rig: Rig, user: str = "alex") -> Briefing:
    return rig.instance.briefing.visit(user)


def later(rig: Rig) -> None:
    rig.claimed.clock.advance(minutes=1)


def _three_actions(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    later(rig)
    tag(rig, household.id, letter, "one")
    tag(rig, household.id, letter, "two")
    level(rig, household.id, "example.tag", "act")
    tag(rig, household.id, letter, "three")
    later(rig)


@pytest.mark.spec("BRF-002.a", "AUT-004.c", "AUT-004.d")
def test_new_actions_since_the_last_visit(rig: Rig) -> None:
    visit(rig)
    _three_actions(rig)
    [group] = visit(rig).since
    assert group.scope == "Household"
    assert [v.action.inputs["tag"] for v in group.undoable] == ["two", "one"]
    assert all(v.undoable for v in group.undoable)
    assert group.others == 1


@pytest.mark.spec("BRF-002.b")
def test_each_user_has_their_own_last_visit(rig: Rig) -> None:
    visit(rig)
    _three_actions(rig)
    visit(rig)
    later(rig)
    assert visit(rig).nothing_since
    [group] = visit(rig, "sam").since
    assert (len(group.undoable), group.others) == (2, 1)


@pytest.mark.spec("AUT-007.a")
def test_the_briefing_says_when_a_level_was_lowered(rig: Rig) -> None:
    visit(rig)
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "act")
    later(rig)
    done = [tag(rig, household.id, letter, f"t{i}").action_id or 0 for i in range(10)]
    for action_id in done[-3:]:
        svc(rig).undo("alex", action_id)
    later(rig)
    [change] = visit(rig).autonomy
    assert change.actor == ASSISTANT and "from act to act_with_undo" in change.summary


@pytest.mark.spec("BRF-003.a")
def test_waiting_work(rig: Rig) -> None:
    down = rig.add("local-down", "local")
    rig.llm.test_connection("alex", down.id)
    with rig.instance.store.session() as session:
        for i in range(3):
            session.add_wait(
                f"call-{i}",
                "memory.update",
                NO_MODEL,
                "job:memory-update",
                rig.instance.instance_id,
                rig.claimed.clock(),
            )
    briefing = visit(rig)
    assert [c.name for c in briefing.unreachable] == ["local-down"]
    [waits] = briefing.waiting
    assert (waits.workload, waits.count) == ("memory.update", 3)
    assert waits.reason == NO_MODEL


@pytest.mark.spec("BRF-004.a")
def test_deadlines_within_and_outside_the_lead_time(rig: Rig) -> None:
    rig.claimed.clock.now = datetime(2027, 2, 10, 9, 0, tzinfo=UTC)
    household = scope(rig)
    level(rig, household.id, "todo.create", "off")  # deadlines without todos (BRF-004.c)
    for name, kind, due in (
        ("Family car", "car", "2027-03-01"),
        ("Jan Jansen", "person", "2027-06-01"),
        ("Rex", "dog", "2027-02-01"),
    ):
        rig.instance.subjects.create(
            "user:alex", household.id, name, kind, [{"key": "example.expiry", "value": due}]
        )
    rows = visit(rig).deadlines
    assert [(r.deadline.subject_name, r.deadline.overdue, r.scope) for r in rows] == [
        ("Rex", True, "Household"),
        ("Family car", False, "Household"),
    ]


@pytest.mark.spec("BRF-005.a")
def test_what_waits(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    tag(rig, household.id, letter, "a")
    tag(rig, household.id, letter, "b")
    with rig.instance.store.session() as session:
        session.add_action(
            NewAction(
                household.id,
                "autonomy.raise",
                "internal",
                "suggest",
                ASSISTANT,
                {"tool": "example.tag", "level": "act_with_undo"},
                "Kept ten times.",
                (),
                (),
                State.PROPOSED,
            ),
            rig.instance.attribution(ASSISTANT),
        )
    rig.instance.chat.raise_question(household.id, "Is Example Supplies a supplier?")
    rig.instance.subjects.create("user:alex", household.id, "Jan Jansen", "person")
    rig.claimed.clock.advance(days=1)
    level(rig, household.id, "subject.create", "act")
    rig.instance.subjects.create(ASSISTANT, household.id, "jan jansen", "person", [], "Named.")
    rig.claimed.clock.advance(days=1)
    briefing = visit(rig)
    assert briefing.proposals == [("Household", 2)]
    assert [v.action.inputs["tool"] for v in briefing.raises] == ["example.tag"]
    assert [q.text for q, _scope in briefing.questions] == ["Is Example Supplies a supplier?"]
    [row] = briefing.subjects
    assert (row.subject.name, row.duplicate_of) == ("jan jansen", "Jan Jansen")
