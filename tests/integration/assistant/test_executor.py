"""Tools, the executor, autonomy and the action log.

AUT-001.b/c, AUT-002.a, AUT-003.a/b/c (service), AUT-004.a/b, AUT-005.a, AUT-006.a-d, AUT-007.a/b,
ACT-001.a/b, ACT-002.a/b, ACT-003.a-d, ACT-005.a-c, ACT-006.a, ACT-007.a, MSC-006.a.
"""

from __future__ import annotations

import pytest

from autodo.assistant import RAISE_TOOL
from autodo.core.assistant.tools import (
    DeclarationRejected,
    Effect,
    InvalidInput,
    Kind,
    Level,
    Tool,
)
from autodo.core.scopes.modules import Module
from autodo.ports.assistant import ASSISTANT, State
from autodo.ports.scopes import Outcome
from autodo.scopes import ActionRefused
from tests.fixtures.assistant import action, item, level, scope, setting, svc, tag
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import assigned, events
from tests.fixtures.synthetic.assistant import REMOVED, runs, tag_of


def tag_value(rig: Rig, item_id: int) -> str:
    with rig.instance.store.session() as session:
        return tag_of(session, item_id)


def tag_runs(rig: Rig) -> int:
    with rig.instance.store.session() as session:
        return runs(session)


def advance(rig: Rig) -> None:
    rig.claimed.clock.advance(seconds=1)


# ── AUT-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-001.b")
def test_bad_declarations_are_refused(rig: Rig) -> None:
    def run(_call: object) -> dict[str, object]:
        return {}

    no_inverse = Tool(
        "bad.reversible",
        "No inverse.",
        {"type": "object"},
        Kind.ACT,
        run,
        effect=Effect.EXTERNAL_REVERSIBLE,
        default_level=Level.SUGGEST,
    )
    payment = Tool(
        "bad.payment",
        "Moves money.",
        {"type": "object"},
        Kind.ACT,
        run,
        effect="payment",  # type: ignore[arg-type]
        default_level=Level.SUGGEST,
    )
    with pytest.raises(DeclarationRejected, match=r"bad\.reversible .*needs an inverse"):
        svc(rig).declare(Module("bad", "Bad.", tools=(no_inverse,)))
    with pytest.raises(DeclarationRejected, match=r"bad\.payment .*unknown effect class payment"):
        svc(rig).declare(Module("bad2", "Bad.", tools=(payment,)))
    names = [t.name for t in svc(rig).tools.all()]
    assert "bad.reversible" not in names and "bad.payment" not in names


@pytest.mark.spec("AUT-001.c")
def test_input_must_match_the_schema(rig: Rig) -> None:
    household = scope(rig)
    with pytest.raises(InvalidInput, match="invalid input: tag"):
        svc(rig).request(
            "example.tag", household.id, {"item_id": 1, "tag": 3}, "A reason to tag it."
        )
    assert svc(rig).list_actions()[1] == 0
    assert tag_runs(rig) == 0


# ── AUT-002 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-002.a")
def test_read_tools_leave_out_sensitive_facts(rig: Rig) -> None:
    household = scope(rig)
    rig.instance.scopes.add_fact("alex", household.id, "Alarm code is 4321", sensitive=True)
    rig.instance.scopes.add_fact("alex", household.id, "Bin day is Tuesday")
    level(rig, household.id, "example.tag", "off")
    found = svc(rig).read("memory.search", household.id, {"text": "is"}, ASSISTANT)
    assert "Bin day is Tuesday" in [r["text"] for r in found["results"]]
    assert "Alarm code is 4321" not in str(found)


# ── AUT-013 (the pages are in tests/integration/web) ────────────────────────
@pytest.mark.spec("AUT-013.a")
def test_an_areas_own_level_and_clearing_it(rig: Rig) -> None:
    household = scope(rig)
    garden = scope(rig, "Garden")

    def row(scope_id: int) -> tuple[str, str]:
        found = next(r for r in svc(rig).levels(scope_id) if r.tool.name == "example.tag")
        return found.level.value, found.origin

    level(rig, household.id, "example.tag", "suggest")
    assert row(household.id) == ("suggest", "set here")
    assert row(garden.id) == ("act_with_undo", "default")
    level(rig, household.id, "example.tag", "")
    assert row(household.id) == ("act_with_undo", "default")
    said = [e.summary for e in events(rig)]
    assert "alex set example.tag in Household from the default to suggest" in said
    assert "alex set example.tag in Household from suggest to the default" in said


@pytest.mark.spec("AUT-013.b")
def test_irreversible_tools_stay_at_suggest(rig: Rig) -> None:
    household = scope(rig)
    for value in ("act_with_undo", "act"):
        with pytest.raises(ActionRefused, match="needs an approval for each action"):
            level(rig, household.id, "example.send", value)
    row = next(r for r in svc(rig).levels(household.id) if r.tool.name == "example.send")
    assert (row.level, row.origin) == (Level.SUGGEST, "default")


# ── AUT-004 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-004.a")
def test_off(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "off")
    done = tag(rig, household.id, letter)
    assert done.state == "off" and done.action_id is None
    assert tag_value(rig, letter) == ""
    assert svc(rig).list_actions()[1] == 0


@pytest.mark.spec("AUT-004.b")
def test_suggest(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    done = tag(rig, household.id, letter, reason="It is a bill.")
    assert done.state == "proposed"
    assert tag_value(rig, letter) == ""
    [row], _ = svc(rig).list_actions(states=[State.PROPOSED])
    assert row.action.reason == "It is a bill."
    assert row.action.state is State.PROPOSED


@pytest.mark.spec("AUT-004.c", "AUT-004.d")
def test_act_with_undo_and_act_apply(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    done = tag(rig, household.id, letter)
    assert done.state == "applied"
    assert action(rig, done.action_id).level == "act_with_undo"
    level(rig, household.id, "example.tag", "act")
    again = tag(rig, household.id, letter, "paid")
    assert again.state == "applied" and action(rig, again.action_id).level == "act"
    assert tag_value(rig, letter) == "paid"


# ── AUT-005 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-005.a")
def test_an_irreversible_action_always_waits(rig: Rig) -> None:
    household = scope(rig)
    with rig.instance.store.session() as session:
        session.set_autonomy(
            household.id, "example.send", "act", rig.instance.attribution("user:alex")
        )
    first = svc(rig).request("example.send", household.id, {}, "Send the reply.")
    second = svc(rig).request("example.send", household.id, {}, "Send it again.")
    assert (first.state, second.state) == ("proposed", "proposed")
    assert setting(rig, "example.sent") is None
    svc(rig).approve("alex", first.action_id or 0)
    assert setting(rig, "example.sent") == "1"
    assert action(rig, second.action_id).state is State.PROPOSED


# ── AUT-006 ─────────────────────────────────────────────────────────────────
def _approve_tags(rig: Rig, scope_id: int, letter: int, n: int, edit_last: bool = False) -> None:
    for i in range(n):
        done = tag(rig, scope_id, letter, f"tag-{i}")
        edited = {"item_id": letter, "tag": "edited"} if edit_last and i == n - 1 else None
        svc(rig).approve("alex", done.action_id or 0, edited)


def _raises(rig: Rig, scope_id: int) -> list[State]:
    found, _ = svc(rig).list_actions(scope_id=scope_id, tool=RAISE_TOOL)
    return [v.action.state for v in found]


@pytest.mark.spec("AUT-006.a")
def test_ten_approvals_propose_a_raise(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    advance(rig)
    _approve_tags(rig, household.id, letter, 9)
    assert _raises(rig, household.id) == []
    _approve_tags(rig, household.id, letter, 1)
    assert _raises(rig, household.id) == [State.PROPOSED]
    raise_action = svc(rig).pending_raise("example.tag", household.id)
    assert raise_action is not None
    assert raise_action.inputs == {"tool": "example.tag", "level": "act_with_undo"}
    assert svc(rig).level(svc(rig).tool("example.tag"), household.id).level is Level.SUGGEST
    svc(rig).approve("alex", raise_action.id)
    assert svc(rig).level(svc(rig).tool("example.tag"), household.id).level is Level.ACT_WITH_UNDO


@pytest.mark.spec("AUT-006.b")
def test_an_edit_breaks_the_run(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    advance(rig)
    _approve_tags(rig, household.id, letter, 10, edit_last=True)
    _approve_tags(rig, household.id, letter, 9)
    assert _raises(rig, household.id) == []


@pytest.mark.spec("AUT-006.c")
def test_declining_restarts_the_count(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    advance(rig)
    _approve_tags(rig, household.id, letter, 10)
    pending = svc(rig).pending_raise("example.tag", household.id)
    assert pending is not None
    svc(rig).reject("alex", pending.id)
    advance(rig)
    _approve_tags(rig, household.id, letter, 9)
    assert _raises(rig, household.id) == [State.REJECTED]
    _approve_tags(rig, household.id, letter, 1)
    assert _raises(rig, household.id) == [State.PROPOSED, State.REJECTED]


@pytest.mark.spec("AUT-006.d")
def test_irreversible_tools_are_never_raised(rig: Rig) -> None:
    household = scope(rig)
    for _ in range(10):
        done = svc(rig).request("example.send", household.id, {}, "Send the reply.")
        svc(rig).approve("alex", done.action_id or 0)
    assert setting(rig, "example.sent") == "10"
    assert _raises(rig, household.id) == []


# ── AUT-007 ─────────────────────────────────────────────────────────────────
def _applied(rig: Rig, scope_id: int, letter: int, n: int) -> list[int]:
    return [tag(rig, scope_id, letter, f"t{i}").action_id or 0 for i in range(n)]


@pytest.mark.spec("AUT-007.a")
def test_three_undos_lower_the_level(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "act")
    advance(rig)
    done = _applied(rig, household.id, letter, 10)
    for action_id in reversed(done[-3:]):
        svc(rig).undo("alex", action_id)
    row = next(r for r in svc(rig).levels(household.id) if r.tool.name == "example.tag")
    assert (row.level, row.origin) == (Level.ACT_WITH_UNDO, "set here")
    latest = next(e for e in events(rig) if e.kind == "autonomy")
    assert latest.actor == ASSISTANT
    assert latest.summary == (
        "the assistant lowered example.tag in Household from act to act_with_undo after 3 undos"
    )


@pytest.mark.spec("AUT-007.b")
def test_never_below_suggest(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    advance(rig)
    done = _applied(rig, household.id, letter, 10)
    for action_id in done[-3:]:
        svc(rig).undo("alex", action_id)
    tool = svc(rig).tool("example.tag")
    assert svc(rig).level(tool, household.id).level is Level.SUGGEST
    for action_id in done[:3]:
        svc(rig).undo("alex", action_id)
    assert svc(rig).level(tool, household.id).level is Level.SUGGEST


# ── ACT-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-001.a")
def test_an_applied_action_is_recorded_in_full(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "act")
    done = tag(rig, household.id, letter, call_ids=("call-1",), context_items=(letter,))
    a = action(rig, done.action_id)
    assert (a.actor, a.instance_id, a.scope_id) == (
        ASSISTANT,
        rig.instance.instance_id,
        household.id,
    )
    assert (a.tool, a.effect) == ("example.tag", "internal")
    assert a.inputs == {"item_id": letter, "tag": "urgent"}
    assert a.reason == "The letter asks for a reply this week."
    assert (a.call_ids, a.context_items) == (("call-1",), (letter,))
    assert a.state is State.APPLIED
    [view], _ = svc(rig).list_actions()
    assert view.undoable


@pytest.mark.spec("ACT-001.b")
def test_no_reason_no_action(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    with pytest.raises(ActionRefused, match="reason required"):
        tag(rig, household.id, letter, reason="  ")
    assert svc(rig).list_actions()[1] == 0 and tag_value(rig, letter) == ""


# ── ACT-002 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-002.a")
def test_approving_twice(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    done = tag(rig, household.id, letter)
    svc(rig).approve("alex", done.action_id or 0)
    with pytest.raises(ActionRefused, match="already applied"):
        svc(rig).approve("sam", done.action_id or 0)
    assert tag_runs(rig) == 1


@pytest.mark.spec("ACT-002.b")
def test_a_failing_tool_leaves_nothing(rig: Rig) -> None:
    household = scope(rig)
    done = svc(rig).request("example.broken", household.id, {}, "Try it.")
    a = action(rig, done.action_id)
    assert (a.state, a.error) == (State.FAILED, "broken on purpose")
    assert setting(rig, "example.broken.first") is None
    assert setting(rig, "example.broken.second") is None


# ── ACT-003 (the pages are in tests/integration/web) ────────────────────────
def _proposal(rig: Rig) -> tuple[int, int, int]:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    return household.id, letter, tag(rig, household.id, letter).action_id or 0


@pytest.mark.spec("ACT-003.a")
def test_approving_applies(rig: Rig) -> None:
    _household, letter, action_id = _proposal(rig)
    svc(rig).approve("alex", action_id)
    a = action(rig, action_id)
    assert (a.state, a.decided_by) == (State.APPLIED, "user:alex")
    assert tag_value(rig, letter) == "urgent"
    assert svc(rig).list_actions(states=[State.PROPOSED])[1] == 0


@pytest.mark.spec("ACT-003.b")
def test_editing_before_approving(rig: Rig) -> None:
    _household, letter, action_id = _proposal(rig)
    svc(rig).approve("alex", action_id, {"item_id": letter, "tag": "later"})
    a = action(rig, action_id)
    assert tag_value(rig, letter) == "later"
    assert a.edited and a.inputs["tag"] == "later"
    assert a.proposed_inputs == {"item_id": letter, "tag": "urgent"}


@pytest.mark.spec("ACT-003.c")
def test_rejecting(rig: Rig) -> None:
    _household, letter, action_id = _proposal(rig)
    svc(rig).reject("alex", action_id, "not this one")
    a = action(rig, action_id)
    assert (a.state, a.note) == (State.REJECTED, "not this one")
    assert tag_runs(rig) == 0 and tag_value(rig, letter) == ""


@pytest.mark.spec("ACT-003.d")
def test_a_proposal_that_no_longer_applies(rig: Rig) -> None:
    _household, letter, action_id = _proposal(rig)
    REMOVED[letter] = "its item was removed"
    with pytest.raises(ActionRefused, match="stale: its item was removed"):
        svc(rig).approve("alex", action_id)
    a = action(rig, action_id)
    assert a.state is State.STALE and tag_runs(rig) == 0
    with pytest.raises(ActionRefused, match="stale"):
        svc(rig).approve("alex", action_id)
    svc(rig).reject("alex", action_id)
    assert action(rig, action_id).state is State.REJECTED


# ── ACT-005 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-005.a")
def test_undo_runs_the_inverse(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    done = tag(rig, household.id, letter)
    svc(rig).undo("alex", done.action_id or 0)
    a = action(rig, done.action_id)
    assert tag_value(rig, letter) == ""
    assert (a.state, a.undone_by) == (State.UNDONE, "user:alex")
    [view], _ = svc(rig).list_actions()
    assert not view.undoable


@pytest.mark.spec("ACT-005.b")
def test_nothing_to_undo_for_irreversible_actions(rig: Rig) -> None:
    household = scope(rig)
    done = svc(rig).request("example.send", household.id, {}, "Send the reply.")
    svc(rig).approve("alex", done.action_id or 0)
    [view], _ = svc(rig).list_actions()
    assert view.action.state is State.APPLIED and not view.undoable
    with pytest.raises(ActionRefused, match="cannot be undone"):
        svc(rig).undo("alex", done.action_id or 0)


@pytest.mark.spec("ACT-005.c")
def test_a_failing_inverse(rig: Rig) -> None:
    household = scope(rig)
    done = svc(rig).request("example.stamp", household.id, {}, "Stamp it.")
    with pytest.raises(ActionRefused, match="undo failed: the inverse broke"):
        svc(rig).undo("alex", done.action_id or 0)
    a = action(rig, done.action_id)
    assert (a.state, a.error) == (State.APPLIED, "undo failed: the inverse broke")
    assert setting(rig, "example.stamp") == "on"


# ── ACT-006 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-006.a")
def test_filtering_the_log(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    for s in (household.id, bv.id):
        letter = item(rig, s)
        undone = tag(rig, s, letter).action_id or 0
        tag(rig, s, letter, "kept")
        svc(rig).undo("alex", undone)
        level(rig, s, "example.tag", "suggest")
        tag(rig, s, letter, "maybe")
    found, total = svc(rig).list_actions(scope_id=household.id, states=[State.UNDONE])
    assert total == 1
    assert [(v.scope, v.action.state) for v in found] == [("Household", State.UNDONE)]


# ── ACT-007, MSC-006 ────────────────────────────────────────────────────────
@pytest.mark.spec("ACT-007.a")
def test_an_undo_becomes_an_episode_and_feedback(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    rig.model("local-a", assigned(household.id))
    rig.add("local-a", "local")
    placed = rig.instance.scopes.assign("user:alex", "document", "Letter", "A letter", household.id)
    assert placed.call_id is not None
    done = tag(rig, household.id, letter, call_ids=(placed.call_id,))
    svc(rig).undo("alex", done.action_id or 0)
    view = rig.instance.scopes.memory(household.id)
    latest = view.episodes[0]
    assert latest.outcome is Outcome.UNDONE
    assert f"action {done.action_id}" in latest.what
    [row] = [r for r in rig.llm.score_rows() if r.workload == "scope.assign"]
    assert (row.agreements, row.outcomes) == (0, 1)


@pytest.mark.spec("MSC-006.a")
def test_approvals_and_undos_score_the_model(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    rig.model("local-a", assigned(household.id), assigned(household.id))
    rig.add("local-a", "local")
    calls = [
        rig.instance.scopes.assign("user:alex", "document", f"L{i}", "A letter", household.id)
        for i in range(2)
    ]
    level(rig, household.id, "example.tag", "suggest")
    first = tag(rig, household.id, letter, call_ids=(calls[0].call_id or "",))
    svc(rig).approve("alex", first.action_id or 0)
    level(rig, household.id, "example.tag", "act")
    second = tag(rig, household.id, letter, call_ids=(calls[1].call_id or "",))
    svc(rig).undo("alex", second.action_id or 0)
    [row] = [r for r in rig.llm.score_rows() if r.workload == "scope.assign"]
    assert (row.agreements, row.outcomes) == (1, 2)
