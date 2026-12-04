"""Known values are redacted for the cloud, with or without a local model (RED-005.a/c/d)."""

from __future__ import annotations

import json

import pytest

from autodo.core.llm.redaction import KnownValue
from autodo.core.llm.router import Answered, GatewayError
from tests.fixtures.llm import Rig, summary

KNOWN = (KnownValue("PERSON", "Jan Jansen"), KnownValue("CAR", "XX-99-ZZ"))
TEXT = "Jan Jansen parked XX-99-ZZ"


@pytest.mark.spec("RED-005.a")
def test_known_values_are_replaced_without_a_local_model(rig: Rig) -> None:
    cloud = rig.model("small-a", summary("[PERSON_1] owns [CAR_1]"))
    rig.add("small-a", "cloud_small")
    rig.add("local-down")  # no answers: not reachable
    outcome = rig.llm.gateway.call(
        "test.summary", {"subject": "Synthetic", "body": TEXT}, "user:alex", known=KNOWN
    )
    assert isinstance(outcome, Answered)
    assert outcome.connection == "small-a"
    sent = cloud.received_text()
    assert json.loads(cloud.received[0].input_json)["body"] == "[PERSON_1] parked [CAR_1]"
    assert "Jan Jansen" not in sent and "XX-99-ZZ" not in sent
    assert outcome.output["summary"] == "Jan Jansen owns XX-99-ZZ"


@pytest.mark.spec("RED-005.c")
def test_local_models_get_the_original_text(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    rig.llm.gateway.call(
        "test.summary", {"subject": "Synthetic", "body": TEXT}, "user:alex", known=KNOWN
    )
    assert json.loads(local.received[0].input_json)["body"] == TEXT


@pytest.mark.spec("RED-005.d")
@pytest.mark.parametrize(
    "bad",
    [
        KnownValue("PERSON", "  "),
        KnownValue("person", "Jan Jansen"),
        KnownValue("CAR-1", "XX-99-ZZ"),
    ],
)
def test_invalid_known_values_are_refused(rig: Rig, bad: KnownValue) -> None:
    local = rig.model("local-a", summary())
    cloud = rig.model("small-a", summary())
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    with pytest.raises(GatewayError) as error:
        rig.llm.gateway.call(
            "test.summary", {"subject": "s", "body": TEXT}, "user:alex", known=(bad,)
        )
    assert error.value.kind == "invalid input"
    assert local.received == [] and cloud.received == []
