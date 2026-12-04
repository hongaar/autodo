"""A scope tightens or loosens a workload's redaction profile (RED-006.a/b/c)."""

from __future__ import annotations

import pytest

from tests.fixtures.llm import Rig, by_workload, entities, summary
from tests.fixtures.scopes import assigned, summaries, svc


def _tree(rig: Rig) -> tuple[int, int]:
    s = svc(rig)
    household = s.add_scope("alex", "Household", None)
    garden = s.add_scope("alex", "Garden", household.id)
    return household.id, garden.id


@pytest.mark.spec("RED-006.a", "RED-004.d")
def test_tightening_applies_to_descendants(rig: Rig) -> None:
    household, garden = _tree(rig)
    local = rig.model("local-a", by_workload(redact_entities=entities(("name", "Jan Jansen"))))
    cloud = rig.model("small-a", summary())
    rig.add("local-a", "local")
    rig.add("small-a", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    svc(rig).set_redaction("alex", household, "test.summary", "identifiers_and_entities")
    data = {"subject": "Synthetic", "body": "Jan Jansen wrote"}
    rig.llm.gateway.call("test.summary", data, "user:alex", scope=garden)
    assert [r.workload for r in local.received] == ["redact.entities"]
    assert "Jan Jansen" not in cloud.received[0].input_json
    # The same call for no scope keeps the declared profile.
    local.received.clear()
    rig.llm.gateway.call("test.summary", data, "user:alex")
    assert local.received == []


@pytest.mark.spec("RED-006.b")
def test_loosening_and_the_nearest_setting(rig: Rig) -> None:
    household, garden = _tree(rig)
    local = rig.model("local-a", by_workload(redact_entities=entities()))
    cloud = rig.model("small-a", assigned(garden))
    rig.add("local-a", "local")
    rig.add("small-a", "cloud_small")
    rig.policy("scope.assign", "cloud_only", "cloud_small")
    s = svc(rig)
    s.set_redaction("alex", household, "scope.assign", "identifiers_and_entities")
    s.set_redaction("alex", garden, "scope.assign", "identifiers")
    data = {"item": "Jan Jansen", "default_scope": garden, "scopes": []}
    rig.llm.gateway.call("scope.assign", data, "user:alex", scope=garden)
    assert local.received == []
    assert "Jan Jansen" in cloud.received[0].input_json
    changes = [e for e in summaries(rig) if "redaction profile of scope.assign" in e]
    assert changes == [
        "alex set the redaction profile of scope.assign in Garden from the inherited profile "
        "to identifiers",
        "alex set the redaction profile of scope.assign in Household from the inherited "
        "profile to identifiers_and_entities",
    ]
    assert s.redaction_overrides()["scope.assign"] == [
        ("Household", "identifiers_and_entities"),
        ("Garden", "identifiers"),
    ]


@pytest.mark.spec("RED-006.c")
def test_locked_workloads_cannot_be_overridden(rig: Rig) -> None:
    household, _ = _tree(rig)
    from autodo.scopes import ActionRefused

    with pytest.raises(ActionRefused, match=r"the policy of redact\.entities is fixed"):
        svc(rig).set_redaction("alex", household, "redact.entities", "identifiers")
    assert svc(rig).own_redactions(household) == {}
