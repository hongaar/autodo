"""Redaction on the way to a cloud model, and restoration on the way back.

RED-001.a/c/d, RED-002.a, RED-003.a/c, RED-004.a.
"""

from __future__ import annotations

import json

import pytest

from autodo.core.llm.router import Answered, Waiting
from autodo.core.llm.workloads import Mode, Policy, Profile, Workload, confidence_schema
from tests.fixtures.llm import Rig, by_workload, entities, summary

IDENTIFIERS = (
    "Pay to NL91ABNA0417164300, BSN 111222333, card 4111 1111 1111 1111, "
    "passport SPECI2014, call +31 6 12345678"
)
VALUES = ("NL91ABNA0417164300", "111222333", "4111 1111 1111 1111", "SPECI2014", "+31 6 12345678")

NESTED = Workload(
    name="test.nested",
    description="Nested input (tests only).",
    instructions="Check the account NL91ABNA0417164300 against the list.",
    input_schema={
        "type": "object",
        "properties": {"items": {"type": "array"}},
        "required": ["items"],
    },
    output_schema=confidence_schema({"ok": {"type": "boolean"}}, ["ok"]),
    profile=Profile.IDENTIFIERS,
    default_policy=Policy(Mode.CLOUD_ONLY, threshold_pm=500, judge_rate_pm=0),
    context_tokens=100,
    min_quality_pm=0,
)


@pytest.mark.spec("RED-001.a")
def test_identifiers_are_replaced_in_what_is_sent(rig: Rig) -> None:
    cloud = rig.model("small-a", summary())
    rig.add("small-a", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    rig.call("test.summary", {"subject": "Synthetic", "body": IDENTIFIERS})
    from autodo.adapters.llm.fake import request_body

    sent = request_body(cloud.received[0]).decode()
    for value in VALUES:
        assert value not in sent
        assert json.dumps(value)[1:-1] not in sent
    for placeholder in ("[IBAN_1]", "[BSN_1]", "[CARD_1]", "[DOCUMENT_1]", "[PHONE_1]"):
        assert placeholder in sent


@pytest.mark.spec("RED-001.c")
def test_local_models_get_the_original_text(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    rig.call("test.summary", {"subject": "Synthetic", "body": IDENTIFIERS})
    assert json.loads(local.received[0].input_json)["body"] == IDENTIFIERS


@pytest.mark.spec("RED-001.d")
def test_every_string_field_is_covered(rig: Rig) -> None:
    rig.llm.registry.register(NESTED)
    cloud = rig.model("small-a", {"ok": True, "confidence": 1})
    rig.add("small-a", "cloud_small")
    rig.call("test.nested", {"items": [{"accounts": ["NL91ABNA0417164300"]}, "x"]})
    sent = cloud.received_text()
    assert "NL91ABNA0417164300" not in sent
    assert sent.count("[IBAN_1]") == 2


@pytest.mark.spec("RED-002.a")
def test_same_value_same_placeholder_restored(rig: Rig) -> None:
    cloud = rig.model("small-a", summary("Use [IBAN_2], not [IBAN_1]."))
    rig.add("small-a", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    body = "From NL91ABNA0417164300 to NL02ABNA0123456789; again NL91ABNA0417164300."
    outcome = rig.call("test.summary", {"subject": "Synthetic", "body": body})
    sent = json.loads(cloud.received[0].input_json)["body"]
    assert sent == "From [IBAN_1] to [IBAN_2]; again [IBAN_1]."
    assert outcome.output["summary"] == "Use NL02ABNA0123456789, not NL91ABNA0417164300."


@pytest.mark.spec("RED-003.a")
def test_names_and_addresses_are_replaced(rig: Rig) -> None:
    address = "Voorbeeldstraat 1, 1234 AB Voorbeeld"
    local = rig.model(
        "local-a",
        by_workload(
            redact_entities=entities(("name", "Jan Jansen"), ("address", address)),
            test_extract={"who": "nobody", "confidence": 0.1},
        ),
    )
    cloud = rig.model("small-a", {"who": "[NAME_1] at [ADDRESS_1]", "confidence": 0.95})
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    rig.policy("test.extract", "local_first")
    text = f"Jan Jansen lives at {address}."
    outcome = rig.call("test.extract", {"text": text})
    assert isinstance(outcome, Answered)
    sent = cloud.received_text()
    assert "Jan Jansen" not in sent and address not in sent
    assert "[NAME_1] lives at [ADDRESS_1]." in sent
    assert outcome.output["who"] == f"Jan Jansen at {address}"
    assert [r.workload for r in local.received] == ["test.extract", "redact.entities"]
    (egress,) = rig.attempts(egress_only=True)
    assert egress.entities_redacted is True


@pytest.mark.spec("RED-003.c")
def test_a_failed_entity_pass_counts_as_none(rig: Rig) -> None:
    rig.model("local-a", by_workload(redact_entities="{not json", test_extract="{not json"))
    cloud = rig.model("small-a", {"who": "x", "confidence": 0.95})
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    rig.policy("test.extract", "cloud_only", "cloud_small", without="wait")
    outcome = rig.call("test.extract", {"text": "Jan Jansen pays."})
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "no local redaction"
    assert cloud.received == []


@pytest.mark.spec("RED-003.d")
def test_the_entity_pass_asks_for_no_thinking(rig: Rig) -> None:
    local = rig.model("local-a", by_workload(redact_entities=entities(("name", "Jan Jansen"))))
    cloud = rig.model("small-a", {"who": "[NAME_1]", "confidence": 0.95})
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    rig.policy("test.extract", "cloud_only", "cloud_small", thinking="on")
    rig.call("test.extract", {"text": "Jan Jansen pays."})
    (entity_pass,) = local.received
    assert entity_pass.workload == "redact.entities"
    assert not entity_pass.thinking and entity_pass.max_output_tokens == 1024
    (sent,) = cloud.received
    assert sent.thinking and sent.max_output_tokens == 4096


@pytest.mark.spec("RED-004.a")
def test_identifiers_only_workloads_skip_the_entity_pass(rig: Rig) -> None:
    local = rig.model("local-a", by_workload(redact_entities=entities(("name", "Jan Jansen"))))
    cloud = rig.model("small-a", summary())
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    rig.call("test.summary", {"subject": "Jan Jansen", "body": "Pay NL91ABNA0417164300."})
    assert local.received == []
    sent = cloud.received_text()
    assert "Jan Jansen" in sent and "[IBAN_1]" in sent
