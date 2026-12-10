"""Effective context, names without behaviour, and sensitive facts.

SCP-015.a/b/c, SCP-013.c, MEM-004.a.
"""

from __future__ import annotations

import pytest

from autodo.core.scopes.context import tokens
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import assigned, episode, svc


@pytest.mark.spec("SCP-015.a")
def test_only_the_areas_own_context(rig: Rig) -> None:
    s = svc(rig)
    household = s.default_area()
    garden = s.add_scope("alex", "Garden")
    s.set_charter("alex", household.id, "Family of four")
    s.add_fact("alex", household.id, "Bin day is Tuesday")
    s.set_charter("alex", garden.id, "Allotment garden")
    assert s.context(garden.id).text == f"## Scope {garden.id}: Garden\nCharter: Allotment garden"


def weak_and_strong(rig: Rig) -> tuple[int, list[int], list[int]]:
    """``Household`` of SCP-015.b: a charter, a pinned fact, two facts at 0.5 and two at 0.9."""
    s = svc(rig)
    household = s.default_area().id
    s.set_charter("alex", household, "Family of four")
    pinned = s.add_fact("alex", household, "The house number is 4")
    s.set_pinned("alex", pinned, True)
    weak = [s.add_fact("alex", household, t) for t in ("Bin day is Tuesday", "Plot 12 is ours")]
    strong = [
        s.add_fact("alex", household, t)
        for t in ("The boiler was serviced in May", "The rent is due in March")
    ]
    at = rig.instance.attribution("user:alex")
    with rig.instance.store.session() as session:
        for item_id in weak:
            session.update_fact(item_id, at, confidence_pm=500)
        for item_id in strong:
            session.update_fact(item_id, at, confidence_pm=900)
    return household, weak, strong


@pytest.mark.spec("SCP-015.b")
def test_over_budget_the_weakest_facts_go_first(rig: Rig) -> None:
    s = svc(rig)
    household, weak, strong = weak_and_strong(rig)
    full = s.context(household, 10_000)
    assert not full.left_out
    expected_text = full.text.replace("- Bin day is Tuesday\n", "").replace(
        "- Plot 12 is ours\n", ""
    )
    built = s.context(household, tokens(expected_text))
    assert built.text == expected_text
    assert {e.item_id for e in built.left_out} == set(weak)
    assert "The house number is 4" in built.text and "Family of four" in built.text
    assert set(strong) <= {e.item_id for e in built.scopes[0].facts}
    assert not built.over_budget


@pytest.mark.spec("SCP-015.c")
def test_the_preview_reports_what_was_left_out(rig: Rig) -> None:
    import dataclasses

    s = svc(rig)
    household, weak, _ = weak_and_strong(rig)
    full = s.context(household, 10_000).text
    kept = full.replace("- Bin day is Tuesday\n", "").replace("- Plot 12 is ours\n", "")
    registry = rig.instance.llm.registry
    assert rig.instance.assistant  # declares scope.assign
    registry.workloads["scope.assign"] = dataclasses.replace(
        registry.workloads["scope.assign"], context_tokens=tokens(kept)
    )
    preview = s.preview(household, "scope.assign")
    assert {e.item_id for e in preview.left_out} == set(weak)


@pytest.mark.spec("SCP-013.c")
def test_names_carry_no_behaviour(rig: Rig) -> None:
    s = svc(rig)
    business = s.add_scope("alex", "Business")
    other = s.add_scope("alex", "Scope 2")
    for scope in (business, other):
        s.set_charter("alex", scope.id, "Dutch BV, quarterly BTW")
        s.add_rule("alex", scope.id, "Invoices from example.com belong here")
        s.add_fact("alex", scope.id, "The accountant is Example Accountants")

    def anonymous(scope_id: int, name: str) -> str:
        return s.context(scope_id).text.replace(f"Scope {scope_id}: {name}", "Scope ?")

    assert anonymous(business.id, "Business") == anonymous(other.id, "Scope 2")


@pytest.mark.spec("MEM-004.a")
@pytest.mark.parametrize("mode", ["local_only", "local_first"])
def test_sensitive_facts_are_left_out(rig: Rig, mode: str) -> None:
    s = svc(rig)
    household = s.default_area()
    s.add_fact("alex", household.id, "Alarm code is 4321", sensitive=True)
    s.add_fact("alex", household.id, "Bin day is Tuesday")
    local = rig.model("local-a", assigned(household.id, 0.2))
    cloud = rig.model("small-a", assigned(household.id, 0.9))
    rig.add("local-a", "local")
    rig.add("small-a", "cloud_small")
    rig.policy("scope.assign", mode)
    s.assign("user:alex", "test", "A synthetic item", "A letter about the bins", household.id)
    episode(rig, household.id)
    rig.policy("memory.update", mode)
    local.answers[:] = [{"proposals": [], "confidence": 0.9}]
    s.run_memory_update()
    received = [*local.received, *cloud.received]
    assert {r.workload for r in received} >= {"scope.assign", "memory.update"}
    if mode == "local_first":
        assert cloud.received
    for request in received:
        if request.workload == "redact.entities":
            continue
        assert "Alarm code is 4321" not in request.input_json
        assert "Bin day is Tuesday" in request.input_json
