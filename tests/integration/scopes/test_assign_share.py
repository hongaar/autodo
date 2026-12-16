"""``scope.assign`` shares its context size over the areas by need (SCP-017)."""

from __future__ import annotations

import json

import pytest

from autodo.core.scopes.context import share_budget, tokens
from autodo.core.scopes.workloads import SCOPE_ASSIGN
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import assigned, svc


def _fill(rig: Rig, scope_id: int, label: str, count: int) -> None:
    for n in range(count):
        svc(rig).add_fact(
            "alex", scope_id, f"{label} synthetic fact number {n:03d} about bins and bills"
        )


def _sent(rig: Rig, default: int) -> dict[int, str]:
    local = rig.model("local-a", assigned(default, 0.9))
    rig.add("local-a", "local")
    svc(rig).assign("job:test", "test", "Letter", "A synthetic letter", default)
    sent = json.loads(local.received[0].input_json)
    return {s["id"]: s["context"] for s in sent["scopes"]}


@pytest.mark.spec("SCP-017.a")
def test_a_small_area_leaves_room_for_a_large_one(rig: Rig) -> None:
    household = svc(rig).default_area().id
    garden = svc(rig).add_scope("alex", "Garden").id
    svc(rig).set_charter("alex", garden, "Allotment garden")
    _fill(rig, household, "Home", 400)
    by_id = _sent(rig, household)
    assert "Allotment garden" in by_id[garden]
    assert tokens(by_id[household]) > SCOPE_ASSIGN.context_tokens // 2
    assert tokens(by_id[household]) + tokens(by_id[garden]) <= SCOPE_ASSIGN.context_tokens


@pytest.mark.spec("SCP-017.b")
def test_the_default_area_counts_twice(rig: Rig) -> None:
    household = svc(rig).default_area().id
    bv = svc(rig).add_scope("alex", "Example BV").id
    garden = svc(rig).add_scope("alex", "Garden").id
    for scope_id, label in ((household, "Home"), (bv, "Office"), (garden, "Plot")):
        _fill(rig, scope_id, label, 200)
    by_id = _sent(rig, household)
    home, office, plot = (tokens(by_id[i]) for i in (household, bv, garden))
    assert 1.8 < home / office < 2.2
    assert 0.9 < office / plot < 1.1


@pytest.mark.spec("SCP-017.a", "SCP-017.b")
@pytest.mark.parametrize(
    ("needs", "total", "favoured", "expected"),
    [
        ({1: 100, 2: 5000}, 4000, 1, {1: 100, 2: 3900}),
        ({1: 9000, 2: 9000, 3: 9000}, 4000, 1, {1: 2000, 2: 1000, 3: 1000}),
        ({1: 900, 2: 9000, 3: 9000}, 4000, 1, {1: 900, 2: 1550, 3: 1550}),
        ({1: 10, 2: 20}, 4000, 1, {1: 10, 2: 20}),
    ],
)
def test_sharing(
    needs: dict[int, int], total: int, favoured: int, expected: dict[int, int]
) -> None:
    assert share_budget(needs, total, favoured) == expected
