"""An area's memory in short: made by the memory job, used when it doesn't all fit.

MEM-015.a/b/c, SCP-018.a/b/c.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from autodo.core.memory.summary import MEMORY_SUMMARISE, SUMMARY_MAX, cut
from tests.fixtures.llm import FakeModel, Rig, by_workload
from tests.fixtures.scopes import svc

SHORT = "A family of four; bins on Tuesday."


def _many(rig: Rig, scope_id: int, count: int = 40) -> list[int]:
    return [
        svc(rig).add_fact("alex", scope_id, f"Synthetic household fact {n:02d} about the bins")
        for n in range(count)
    ]


def _local(rig: Rig) -> FakeModel:
    local = rig.model(
        "local-a", by_workload(memory_summarise={"summary": SHORT, "confidence": 0.9})
    )
    rig.add("local-a", "local")
    return local


def _summarised(rig: Rig) -> tuple[int, list[int], FakeModel]:
    household = svc(rig).default_area().id
    svc(rig).set_charter("alex", household, "Family of four")
    made = _many(rig, household, 100)
    local = _local(rig)
    rig.instance.run_job("memory-update")
    return household, made, local


def _summarise_calls(local: FakeModel) -> list[dict[str, Any]]:
    return [json.loads(r.input_json) for r in local.received if r.workload == MEMORY_SUMMARISE.name]


@pytest.mark.spec("MEM-015.a")
def test_a_summary_is_made(rig: Rig) -> None:
    household = svc(rig).default_area().id
    made = _many(rig, household, 100)
    svc(rig).add_fact("alex", household, "Alarm code is 4321", sensitive=True)
    svc(rig).add_rule("alex", household, "Parcel updates are noise", "mail.triage")
    local = _local(rig)
    outcome = rig.instance.run_job("memory-update")
    assert outcome.message == "1 summary made"
    [sent] = _summarise_calls(local)
    text = json.dumps(sent)
    assert "Alarm code is 4321" not in text
    assert "Parcel updates are noise" not in text
    assert len(sent["facts"]) == 100
    found = svc(rig).summary(household)
    assert found is not None
    summary, items = found
    assert summary.text == SHORT
    assert sorted(k.item_id for k in items) == sorted(made)


@pytest.mark.spec("MEM-015.b")
def test_a_small_area_gets_no_summary(rig: Rig) -> None:
    garden = svc(rig).add_scope("alex", "Garden").id
    for text in ("Plot 12", "Water tap at the gate", "Shed key in the box"):
        svc(rig).add_fact("alex", garden, text)
    local = _local(rig)
    rig.instance.run_job("memory-update")
    assert _summarise_calls(local) == []
    assert svc(rig).summary(garden) is None


@pytest.mark.spec("MEM-015.c")
def test_nothing_changed_no_new_summary(rig: Rig) -> None:
    household, _, local = _summarised(rig)
    first = svc(rig).summary(household)
    rig.claimed.clock.advance(days=1)
    outcome = rig.instance.run_job("memory-update")
    assert outcome.message == "nothing to do: no scope has new episodes"
    assert len(_summarise_calls(local)) == 1
    assert svc(rig).summary(household) == first


@pytest.mark.spec("SCP-018.a")
def test_over_budget_the_summary_stands_in(rig: Rig) -> None:
    household, made, _ = _summarised(rig)
    rig.claimed.clock.advance(minutes=1)
    svc(rig).add_fact("alex", household, "Bin day is Tuesday")
    context = svc(rig).context(household, 120)
    assert "Family of four" in context.text
    assert f"In short: {SHORT}" in context.text
    assert "Bin day is Tuesday" in context.text
    assert "Synthetic household fact" not in context.text
    assert {e.item_id for e in context.summarised} == set(made)
    assert context.left_out == ()


@pytest.mark.spec("SCP-018.b")
def test_everything_fits_no_summary(rig: Rig) -> None:
    household, made, _ = _summarised(rig)
    context = svc(rig).context(household, 100_000)
    assert SHORT not in context.text
    assert context.text.count("Synthetic household fact") == len(made)


@pytest.mark.spec("SCP-018.c")
def test_a_forgotten_fact_stops_the_summary(rig: Rig) -> None:
    household, made, _ = _summarised(rig)
    rig.claimed.clock.advance(minutes=1)
    svc(rig).delete("alex", made[0])
    context = svc(rig).context(household, 120)
    assert SHORT not in context.text
    assert context.summarised == ()
    assert svc(rig).summary(household) is None


@pytest.mark.spec("MEM-015.a")
def test_a_long_summary_is_cut_at_a_sentence() -> None:
    text = "One sentence here. " * 200
    short = cut(text)
    assert len(short) <= SUMMARY_MAX
    assert short.endswith(".")
