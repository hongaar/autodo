"""An area tightens or loosens a workload's redaction profile (RED-008.a/b, RED-004.d)."""

from __future__ import annotations

import pytest

from tests.fixtures.llm import Rig, by_workload, entities, summary
from tests.fixtures.scopes import summaries, svc


def _areas(rig: Rig) -> tuple[int, int]:
    s = svc(rig)
    household = s.default_area()
    bv = s.add_scope("alex", "Example BV")
    return household.id, bv.id


@pytest.mark.spec("RED-008.a", "RED-004.d")
def test_tightening_and_loosening_per_area(rig: Rig) -> None:
    household, bv = _areas(rig)
    local = rig.model("local-a", by_workload(redact_entities=entities(("name", "Jan Jansen"))))
    cloud = rig.model("small-a", summary())
    rig.add("local-a", "local")
    rig.add("small-a", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    s = svc(rig)
    s.set_redaction("alex", household, "test.summary", "identifiers_and_entities")
    data = {"subject": "Synthetic", "body": "Jan Jansen wrote"}
    rig.llm.gateway.call("test.summary", data, "user:alex", scope=household)
    assert [r.workload for r in local.received] == ["redact.entities"]
    assert "Jan Jansen" not in cloud.received[0].input_json
    # The area without a setting, and a call for no area, keep the declared profile.
    for scope in (bv, None):
        local.received.clear()
        rig.llm.gateway.call("test.summary", data, "user:alex", scope=scope)
        assert local.received == []
    changes = [e for e in summaries(rig) if "redaction profile of test.summary" in e]
    assert changes == [
        "alex set the redaction profile of test.summary in Household from the declared "
        "profile to identifiers_and_entities",
    ]
    assert s.redaction_overrides()["test.summary"] == [("Household", "identifiers_and_entities")]


@pytest.mark.spec("RED-008.b")
def test_locked_workloads_cannot_be_overridden(rig: Rig) -> None:
    household, _ = _areas(rig)
    from autodo.scopes import ActionRefused

    with pytest.raises(ActionRefused, match=r"the policy of redact\.entities is fixed"):
        svc(rig).set_redaction("alex", household, "redact.entities", "identifiers")
    assert svc(rig).own_redactions(household) == {}
