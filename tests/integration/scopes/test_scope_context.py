"""Effective context, names without behaviour, and sensitive facts.

SCP-005.a/b, SCP-001.d, MEM-004.a.
"""

from __future__ import annotations

import pytest

from autodo.core.scopes.context import tokens
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import assigned, episode, svc


@pytest.mark.spec("SCP-005.a")
def test_ancestors_come_first(rig: Rig) -> None:
    s = svc(rig)
    household = s.add_scope("alex", "Household", None)
    garden = s.add_scope("alex", "Garden", household.id)
    s.set_charter("alex", household.id, "Family of four")
    s.add_fact("alex", household.id, "Bin day is Tuesday")
    s.set_charter("alex", garden.id, "Allotment garden")
    assert s.context(garden.id).text == (
        f"## Scope {household.id}: Household\n"
        "Charter: Family of four\n"
        "Facts:\n"
        "- Bin day is Tuesday\n"
        "\n"
        f"## Scope {garden.id}: Garden\n"
        "Charter: Allotment garden"
    )


@pytest.mark.spec("SCP-005.b")
def test_over_budget_distant_ancestors_go_first(rig: Rig) -> None:
    s = svc(rig)
    household = s.add_scope("alex", "Household", None)
    garden = s.add_scope("alex", "Garden", household.id)
    s.set_charter("alex", household.id, "Family of four")
    s.set_charter("alex", garden.id, "Allotment garden")
    pinned = s.add_fact("alex", household.id, "The house number is 4")
    s.set_pinned("alex", pinned, True)
    h1 = s.add_fact("alex", household.id, "Bin day is Tuesday")
    h2 = s.add_fact("alex", household.id, "The boiler was serviced in May")
    g1 = s.add_fact("alex", garden.id, "Plot 12 is ours")
    g2 = s.add_fact("alex", garden.id, "The rent is due in March")
    full = s.context(garden.id, 10_000)
    assert not full.left_out
    expected_text = full.text.replace("- Bin day is Tuesday\n", "").replace(
        "- The boiler was serviced in May\n", ""
    )
    built = s.context(garden.id, tokens(expected_text))
    assert built.text == expected_text
    assert {e.item_id for e in built.left_out} == {h1, h2}
    assert "The house number is 4" in built.text
    assert "Family of four" in built.text and "Allotment garden" in built.text
    assert {g1, g2} <= {e.item_id for e in built.scopes[1].facts}
    assert not built.over_budget


@pytest.mark.spec("SCP-001.d")
def test_names_carry_no_behaviour(rig: Rig) -> None:
    s = svc(rig)
    business = s.add_scope("alex", "Business", None)
    other = s.add_scope("alex", "Scope 2", None)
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
    household = s.add_scope("alex", "Household", None)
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
