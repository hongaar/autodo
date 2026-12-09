"""``scope.assign``, correcting a placement, and episodes.

SCP-007.b/c, SCP-009.a/b, SCP-006.b, MEM-003.a.
"""

from __future__ import annotations

import json
import re

import pytest

from autodo.core.llm.router import NO_MODEL
from autodo.core.scopes.context import tokens
from autodo.ports.scopes import ASSISTANT, Outcome
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import assigned, summaries, svc


def _two(rig: Rig) -> tuple[int, int]:
    s = svc(rig)
    household = s.add_scope("alex", "Household", None)
    bv = s.add_scope("alex", "Example BV", None)
    s.set_charter("alex", household.id, "Family of four")
    s.set_charter("alex", bv.id, "Dutch BV, quarterly BTW")
    return household.id, bv.id


@pytest.mark.spec("SCP-007.b")
def test_a_confident_answer_moves_the_item(rig: Rig) -> None:
    household, bv = _two(rig)
    local = rig.model("local-a", assigned(bv, 0.9))
    rig.add("local-a", "local")
    item = svc(rig).assign("job:test", "test", "Invoice", "Invoice 42 from example.com", household)
    assert item.scope_id == bv
    assert item.placed_by == ASSISTANT
    assert item.needs_review is None
    sent = json.loads(local.received[0].input_json)
    assert sent["default_scope"] == household
    by_id = {s["id"]: s["context"] for s in sent["scopes"]}
    assert set(by_id) == {household, bv}
    assert "Dutch BV, quarterly BTW" in by_id[bv]
    assert "Family of four" in by_id[household]


@pytest.mark.spec("SCP-007.c")
@pytest.mark.parametrize("case", ["unknown scope", "low confidence", "waiting"])
def test_otherwise_the_item_stays_and_needs_review(rig: Rig, case: str) -> None:
    household, bv = _two(rig)
    if case != "waiting":
        answer = assigned(999, 0.9) if case == "unknown scope" else assigned(bv, 0.4)
        rig.model("local-a", answer)
        rig.add("local-a", "local")
    item = svc(rig).assign("job:test", "test", "Letter", "A synthetic letter", household)
    assert item.scope_id == household
    assert item.needs_review == (NO_MODEL if case == "waiting" else case)
    assert item.placed_by == "job:test"


@pytest.mark.spec("SCP-006.b")
def test_correcting_an_assistants_placement(rig: Rig) -> None:
    household, bv = _two(rig)
    rig.model("local-a", assigned(household, 0.9))
    rig.add("local-a", "local")
    s = svc(rig)
    item = s.assign("job:test", "test", "Invoice", "Invoice 42 from example.com", household)
    assert item.placed_by == ASSISTANT
    s.move_item("alex", item.id, bv)
    moved = s.item(item.id)
    assert moved.scope_id == bv
    assert moved.placed_by == "user:alex"
    assert f"alex moved test {item.id} from Household to Example BV" in summaries(rig)
    episodes = s.memory(bv).episodes
    assert len(episodes) == 1
    assert episodes[0].outcome is Outcome.CORRECTED
    assert "Household" in episodes[0].what and "Example BV" in episodes[0].what
    assert s.memory(household).episodes == []


@pytest.mark.spec("MEM-003.a")
def test_episodes_are_listed(rig: Rig) -> None:
    household, bv = _two(rig)
    local = rig.model("local-a", assigned(household, 0.9))
    rig.add("local-a", "local")
    s = svc(rig)
    item = s.assign("job:test", "test", "Invoice", "Invoice 42 from example.com", household)
    s.move_item("alex", item.id, bv)
    rig.claimed.clock.advance(minutes=1)
    fact = s.add_fact("alex", bv, "The accountant is Example Accountants")
    local.answers[:] = [
        {
            "proposals": [
                {"op": "remove_fact", "target_id": fact, "reason": "Stale", "episode_ids": [1]}
            ],
            "confidence": 0.9,
        }
    ]
    s.run_memory_update()
    proposal = s.memory(bv).proposals[0].proposal
    s.reject("alex", proposal.id)
    episodes = s.memory(bv).episodes
    assert [e.outcome for e in episodes] == [Outcome.REJECTED, Outcome.CORRECTED]
    assert episodes[0].at > episodes[1].at
    for e in episodes:
        assert e.actor == "user:alex"
        assert e.why
    assert episodes[1].item_id == item.id


def _subject(rig: Rig, scope_id: int, name: str, kind: str = "property") -> int:
    made = rig.instance.subjects.create("user:alex", scope_id, name, kind, [])
    assert made is not None
    return made


@pytest.mark.spec("SCP-009.a")
def test_only_a_subject_identifies_the_scope(rig: Rig) -> None:
    household, bv = _two(rig)
    street = _subject(rig, bv, "Example Street 1")
    rental = _subject(rig, bv, "the rental")
    rig.instance.subjects.merge("user:alex", rental, street)
    cloud = rig.model("cloud-a", assigned(bv, 0.9))
    rig.add("cloud-a", "cloud_small", key="sk-synthetic")
    letter = "Tenant letter about the rental at Example Street 1"
    item = svc(rig).assign("job:test", "test", "Letter", letter, household)
    assert item.scope_id == bv
    sent = json.loads(cloud.received[0].input_json)
    raw = cloud.received[0].input_json
    assert "Example Street 1" not in raw
    assert "the rental" not in raw
    by_id = {s["id"]: s["context"] for s in sent["scopes"]}
    placeholders = set(re.findall(r"\[[A-Z]+_\d+\]", sent["item"]))
    assert len(placeholders) >= 1
    for placeholder in placeholders:
        assert placeholder in by_id[bv]
        assert placeholder not in by_id[household]
    assert "Subjects:" in by_id[bv] and "(property; also: " in by_id[bv]
    assert by_id[bv].split("Subjects:")[1].count("\n- ") == 1


@pytest.mark.spec("SCP-009.a")
def test_subjects_before_redaction(rig: Rig) -> None:
    household, bv = _two(rig)
    street = _subject(rig, bv, "Example Street 1")
    rental = _subject(rig, bv, "the rental")
    rig.instance.subjects.merge("user:alex", rental, street)
    s = svc(rig)
    context = s.assign_context(bv, 4000)
    assert context.endswith("Subjects:\n- Example Street 1 (property; also: the rental)")
    assert "Dutch BV, quarterly BTW" in context
    assert "Subjects:" not in s.assign_context(household, 4000)


@pytest.mark.spec("SCP-009.b")
def test_over_budget_aliases_and_then_the_newest_subjects_go_first(rig: Rig) -> None:
    _household, bv = _two(rig)
    made = []
    for name in ("Example Street 1", "Example Street 2", "Example Street 3"):
        made.append(_subject(rig, bv, name))
        rig.claimed.clock.advance(minutes=1)
    rental = _subject(rig, bv, "the first rental")
    rig.instance.subjects.merge("user:alex", rental, made[0])
    two = "Subjects:\n- Example Street 1 (property)\n- Example Street 2 (property)"
    budget = 2 * tokens(two)
    context = svc(rig).assign_context(bv, budget)
    assert "Dutch BV, quarterly BTW" in context
    assert context.endswith(two)
    assert "Example Street 3" not in context
    assert "the first rental" not in context
