"""The gateway: one chosen model, redaction on the way out, waiting, costs and the egress log.

LLM-001, LLM-006, LLM-008.b, LLM-009, LLM-014, LLM-015, LLM-017.e, LLM-020, LLM-021, MSC-010.a,
RED-001, RED-002.a, RED-009.a/b, RED-010, RED-011.a/b, CON-004.b.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace

import pytest

from autodo.adapters.llm.fake import request_body
from autodo.core.llm.gateway import Answered, GatewayError, Waiting
from autodo.core.llm.workloads import Workload, confidence_schema
from autodo.ports.llm import ModelAnswer
from tests.fixtures.llm import MESSAGE_TEXTS, Rig, summary
from tests.fixtures.scopes import line

MESSAGE = {"subject": "Synthetic subject", "body": "Synthetic body text."}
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
    context_tokens=100,
)


def sent(rig: Rig, name: str) -> str:
    return "\n".join(request_body(r).decode() for r in rig.factory.models[name].received)


def events(rig: Rig) -> list[str]:
    with rig.instance.store.session() as session:
        return [line(e) for e in session.list_events(0, 200)]


# ── LLM-001 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-001.a", "MTR-003.a", "SCP-007.a", "CHT-002.a")
def test_declared_workloads_are_listed(rig: Rig) -> None:
    found = {w.name: w for w in rig.llm.registry.all()}
    assert found["mail.triage"].description
    assert found["mail.triage"].context_tokens > 0
    assert found["mail.triage"].input_schema and found["mail.triage"].output_schema
    assert "scope.assign" in found
    assert found["chat.respond"].tools
    assert "redact.entities" not in found


@pytest.mark.spec("LLM-001.b")
def test_undeclared_workloads_are_refused(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    with pytest.raises(GatewayError) as error:
        rig.call("unknown.workload", MESSAGE)
    assert error.value.kind == "unknown workload"
    assert local.received == []


@pytest.mark.spec("LLM-001.c")
def test_invalid_input_is_refused(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    with pytest.raises(GatewayError) as error:
        rig.call("test.summary", {"subject": "only a subject"})
    assert error.value.kind == "invalid input"
    assert "'body'" in error.value.detail
    assert local.received == []


# ── LLM-020, LLM-021 ───────────────────────────────────────────────────────
@pytest.mark.spec("LLM-020.a")
def test_every_task_goes_to_the_chosen_model(rig: Rig) -> None:
    laptop = rig.model("laptop", summary("laptop"))
    online = rig.model("online", summary("online"))
    rig.add("laptop", choose=False)
    rig.choose(rig.add("online", "cloud"))
    rig.llm.registry.register(NESTED)
    online.answers = [summary("online"), summary("online"), {"ok": True, "confidence": 0.9}]
    for _ in range(2):
        assert rig.call("test.summary", {"subject": "S", "body": IDENTIFIERS}).service == "online"
    assert rig.call("test.nested", {"items": [["NL91ABNA0417164300"]]}).service == "online"
    assert laptop.received == []
    assert len(online.received) == 3
    for value in VALUES:
        assert value not in sent(rig, "online")


@pytest.mark.spec("LLM-020.b", "RED-001.c")
def test_a_model_on_this_computer_gets_the_text_as_it_is(rig: Rig) -> None:
    laptop = rig.model("laptop", summary())
    rig.add("laptop")
    rig.hide("Jan Jansen")
    body = f"Jan Jansen. {IDENTIFIERS}"
    rig.call("test.summary", {"subject": "Synthetic", "body": body})
    assert json.loads(laptop.received[0].input_json)["body"] == body
    assert rig.attempts(egress_only=True) == []
    assert rig.names.calls == 0


@pytest.mark.spec("LLM-020.c")
def test_changing_the_model(rig: Rig) -> None:
    online = rig.model("online", summary())
    laptop = rig.model("laptop", summary())
    on = rig.add("online", "cloud")
    lap = rig.add("laptop", choose=False)
    assert rig.call("test.summary", MESSAGE).service == "online"
    rig.choose(lap)
    assert rig.call("test.summary", MESSAGE).service == "laptop"
    assert len(online.received) == 1 and len(laptop.received) == 1
    audit = [e for e in events(rig) if "ai.model" in e]
    assert any(f"{on.id}/online" in e and f"{lap.id}/laptop" in e for e in audit)


@pytest.mark.spec("LLM-020.d")
def test_no_model_chosen(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a", choose=False)
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "no model chosen"
    assert local.received == []


@pytest.mark.spec("LLM-021.a")
def test_the_embedding_model_embeds(rig: Rig) -> None:
    chat = rig.model("local-chat", summary())
    embed = rig.model("local-embed")
    rig.add("local-chat")
    rig.add("local-embed", embedding=True)
    rig.llm.registry.register(
        Workload("test.embed", "Embeds (tests only).", "", {}, {}, 100, embedding=True)
    )
    assert not isinstance(rig.llm.gateway.embed("test.embed", MESSAGE_TEXTS, "job:t"), Waiting)
    rig.call("test.summary", MESSAGE)
    assert len(embed.embedded) == 1 and embed.received == []
    assert len(chat.received) == 1 and chat.embedded == []


@pytest.mark.spec("LLM-021.b")
def test_searching_by_meaning_is_off(rig: Rig) -> None:
    chat = rig.model("local-chat", summary())
    rig.add("local-chat")
    rig.llm.registry.register(
        Workload("test.embed", "Embeds (tests only).", "", {}, {}, 100, embedding=True)
    )
    outcome = rig.llm.gateway.embed("test.embed", ["A text."], "job:t")
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "searching by meaning is off"
    assert chat.embedded == [] and chat.received == []


# ── LLM-006, CON-004 ───────────────────────────────────────────────────────
@pytest.mark.spec("LLM-006.a")
def test_nothing_reachable(rig: Rig) -> None:
    rig.model("local-down")  # no answers: refuses like a closed port
    rig.add("local-down")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "no model reachable"


@pytest.mark.spec("LLM-006.b", "RED-010.a")
def test_waiting_is_visible_and_names_must_be_hidden(rig: Rig) -> None:
    online = rig.model("online", summary())
    rig.add("online", "cloud")
    rig.names.fail = True
    for _ in range(3):
        outcome = rig.call("test.summary", MESSAGE)
        assert isinstance(outcome, Waiting)
        assert outcome.reason == "names could not be hidden"
    assert online.received == []
    waits = rig.llm.waits()["test.summary"]
    assert (waits.count, waits.last_reason) == (3, "names could not be hidden")


@pytest.mark.spec("CON-004.b")
def test_a_portable_service_works_on_any_instance(rig: Rig) -> None:
    online = rig.model("online", summary())
    service = rig.add("online", "cloud")
    assert service.usable_on("another-instance")
    gateway = rig.llm.gateway
    gateway.instance_id = lambda: "another-instance"
    assert isinstance(rig.call("test.summary", MESSAGE), Answered)
    assert len(online.received) == 1


# ── LLM-008, LLM-009, MSC-010 ──────────────────────────────────────────────
@pytest.mark.spec("LLM-008.b")
def test_a_reached_budget_keeps_work_off_the_cloud(rig: Rig) -> None:
    online = rig.model("online", summary(), tokens_in=500_000, tokens_out=0)
    rig.add("online", "cloud", price_in="1.00", price_out="1.00")
    rig.set("ai.monthly_limit", "1.00")
    rig.call("test.summary", MESSAGE)
    rig.call("test.summary", MESSAGE)
    assert rig.llm.spent_micro() == 1_000_000
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "budget reached"
    assert len(online.received) == 2


@pytest.mark.spec("LLM-009.a")
def test_a_cloud_call_is_logged(rig: Rig) -> None:
    online = rig.model("online", summary())
    rig.add("online", "cloud", price_in="0.15", price_out="0.60")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Answered)
    [entry] = rig.attempts(egress_only=True)
    assert entry.service_name == "online"
    assert entry.host == "online.example.com"
    assert entry.model == "online"
    assert entry.workload == "test.summary"
    assert entry.fields == ("subject", "body")
    assert entry.body_sha256 == hashlib.sha256(request_body(online.received[0])).hexdigest()
    assert (entry.tokens_in, entry.tokens_out) == (100, 20)
    assert entry.cost_micro == 27
    assert entry.latency_ms == 5
    assert entry.outcome == "accepted"


@pytest.mark.spec("LLM-009.b")
def test_no_payloads_are_kept(rig: Rig) -> None:
    rig.model("online", summary("synthetic-marker-7f3a"))
    rig.add("online", "cloud")
    rig.call("test.summary", {"subject": "S", "body": "synthetic-marker-7f3a"})
    rig.instance.close()
    for path in rig.claimed.state.rglob("*"):
        if path.is_file():
            assert b"synthetic-marker-7f3a" not in path.read_bytes()


@pytest.mark.spec("LLM-009.c", "LLM-014.a")
def test_local_calls_are_measured_but_not_egress(rig: Rig) -> None:
    rig.model("local-test", summary())
    rig.add("local-test")
    told: list[str] = []
    rig.llm.gateway.call("test.summary", MESSAGE, "user:alex", progress=told.append)
    assert told == ["local-test"]
    assert rig.attempts(egress_only=True) == []
    assert len(rig.attempts()) == 1


@pytest.mark.spec("LLM-009.d")
def test_the_count_of_masked_values(rig: Rig) -> None:
    rig.model("online", summary())
    rig.add("online", "cloud")
    rig.hide("Jan Jansen")
    body = "NL91ABNA0417164300, NL02ABNA0123456789 and Jan Jansen"
    rig.call("test.summary", {"subject": "S", "body": body})
    [entry] = rig.attempts(egress_only=True)
    assert entry.masked == 3
    text = sent(rig, "online")
    assert "NL91ABNA0417164300" not in text and "Jan Jansen" not in text


@pytest.mark.spec("MSC-010.a")
def test_a_call_is_measured(rig: Rig) -> None:
    rig.model("local-a", summary(confidence=0.4))
    rig.add("local-a")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Answered) and outcome.low_confidence
    [attempt] = rig.attempts()
    assert attempt.call_id == outcome.call_id
    assert attempt.outcome == "low confidence"
    assert (attempt.latency_ms, attempt.tokens_in, attempt.tokens_out) == (5, 100, 20)
    assert attempt.cost_micro == 0


# ── LLM-014, LLM-015, LLM-017 ──────────────────────────────────────────────
@pytest.mark.spec("LLM-014.b")
def test_told_when_names_are_hidden(rig: Rig) -> None:
    rig.model("small-1", summary())
    rig.add("small-1", "cloud")
    told: list[str] = []
    rig.llm.gateway.call("test.summary", MESSAGE, "user:alex", progress=told.append)
    assert told == ["hiding names", "small-1"]


@pytest.mark.spec("LLM-022.c")
def test_names_are_put_back_in_thinking(rig: Rig) -> None:
    rig.model(
        "small-1", ModelAnswer(json.dumps(summary()), 10, 5, 5, b"", thinking="Ask [NAME_1].")
    )
    rig.add("small-1", "cloud")
    rig.hide("Noor Jansen")
    thoughts: list[str] = []
    body = {"subject": "S", "body": "Noor Jansen wrote."}
    rig.llm.gateway.call("test.summary", body, "user:alex", thoughts=thoughts.append)
    assert "Noor Jansen" not in sent(rig, "small-1")
    assert thoughts == ["Ask Noor Jansen."]


@pytest.mark.spec("LLM-015.a")
def test_an_answer_cut_off_at_the_output_limit(rig: Rig) -> None:
    rig.model("local-a", ModelAnswer('{"summary": "half', 100, 1024, 5, b"", truncated=True))
    rig.add("local-a")
    with pytest.raises(GatewayError) as error:
        rig.call("test.summary", MESSAGE)
    assert error.value.kind == "no valid output"
    assert error.value.why == "local-a: cut off at the output limit"


@pytest.mark.spec("LLM-015.b")
def test_a_wrong_shape_is_named_by_its_path(rig: Rig) -> None:
    rig.llm.registry.register(
        Workload(
            "test.tools",
            "Tool calls (tests only).",
            "Call tools.",
            {"type": "object"},
            confidence_schema(
                {
                    "tool_calls": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"input": {"type": "object"}},
                        },
                    }
                },
                ["tool_calls"],
            ),
            100,
        )
    )
    rig.model("local-a", {"tool_calls": [{"input": "synthetic-marker-7f3a"}], "confidence": 0.9})
    rig.add("local-a")
    with pytest.raises(GatewayError) as error:
        rig.call("test.tools", {})
    assert "wrong shape at tool_calls/0/input" in str(error.value)
    assert "synthetic-marker-7f3a" not in str(error.value)


@pytest.mark.spec("LLM-015.c")
def test_a_confidence_given_as_a_percentage(rig: Rig) -> None:
    rig.model("local-a", summary(confidence=95), summary(confidence=50), summary(confidence=150))
    rig.add("local-a")
    rig.set("ai.threshold", "0.70")
    first = rig.call("test.summary", MESSAGE)
    assert first.output["confidence"] == 0.95 and not first.low_confidence
    second = rig.call("test.summary", MESSAGE)
    assert second.output["confidence"] == 0.5 and second.low_confidence
    with pytest.raises(GatewayError) as error:
        rig.call("test.summary", MESSAGE)
    assert "wrong shape at confidence" in str(error.value)


@pytest.mark.spec("LLM-017.e")
def test_thinking_in_the_settings(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    rig.call("test.summary", MESSAGE)
    rig.set("ai.thinking", True)
    rig.call("test.summary", MESSAGE)
    assert [r.thinking for r in local.received] == [False, True]
    assert any("ai.thinking" in e for e in events(rig))


# ── RED-001, RED-002, RED-009 to RED-011 ───────────────────────────────────
@pytest.mark.spec("RED-001.a")
def test_identifiers_are_replaced_in_what_is_sent(rig: Rig) -> None:
    rig.model("online", summary())
    rig.add("online", "cloud")
    rig.call("test.summary", {"subject": "Synthetic", "body": IDENTIFIERS})
    text = sent(rig, "online")
    for value in VALUES:
        assert value not in text
    for placeholder in ("[IBAN_1]", "[BSN_1]", "[CARD_1]", "[DOCUMENT_1]", "[PHONE_1]"):
        assert placeholder in text


@pytest.mark.spec("RED-001.d")
def test_every_string_field_is_covered(rig: Rig) -> None:
    rig.llm.registry.register(NESTED)
    rig.model("online", {"ok": True, "confidence": 0.9})
    rig.add("online", "cloud")
    rig.call("test.nested", {"items": [["x", {"iban": "NL91ABNA0417164300"}]]})
    assert "NL91ABNA0417164300" not in sent(rig, "online")


@pytest.mark.spec("RED-002.a")
def test_same_value_same_placeholder_restored(rig: Rig) -> None:
    rig.model("online", summary("pay [IBAN_2]"))
    rig.add("online", "cloud")
    body = "NL91ABNA0417164300 and NL91ABNA0417164300 then NL02ABNA0123456789"
    outcome = rig.call("test.summary", {"subject": "S", "body": body})
    received = json.loads(rig.factory.models["online"].received[0].input_json)["body"]
    assert received == "[IBAN_1] and [IBAN_1] then [IBAN_2]"
    assert outcome.output["summary"] == "pay NL02ABNA0123456789"


@pytest.mark.spec("RED-009.a")
def test_names_and_addresses_are_replaced(rig: Rig) -> None:
    rig.model("online", summary("[NAME_1] owes [AMOUNT_1]"))
    rig.add("online", "cloud")
    rig.hide("Jan Jansen")
    rig.hide("Voorbeeldstraat 1, 1234 AB Voorbeeld", "address")
    rig.hide("jan@example.com", "email")
    rig.hide("EUR 12,50", "amount")
    body = (
        "Jan Jansen woont op Voorbeeldstraat 1, 1234 AB Voorbeeld en mailt jan@example.com "
        "over EUR 12,50"
    )
    outcome = rig.call("test.summary", {"subject": "S", "body": body})
    text = sent(rig, "online")
    for placeholder in ("[NAME_1]", "[ADDRESS_1]", "[EMAIL_1]", "[AMOUNT_1]"):
        assert placeholder in text
    for value in ("Jan Jansen", "Voorbeeldstraat 1", "jan@example.com", "EUR 12,50"):
        assert value not in text
    assert outcome.output["summary"] == "Jan Jansen owes EUR 12,50"


@pytest.mark.spec("RED-009.b")
def test_english_text(rig: Rig) -> None:
    rig.model("online", summary())
    rig.add("online", "cloud")
    rig.hide("John Smith")
    rig.hide("1 Example Road, London", "address")
    rig.hide("40.00 GBP", "amount")
    body = "Please ask John Smith at 1 Example Road, London about the 40.00 GBP refund"
    rig.call("test.summary", {"subject": "S", "body": body})
    text = sent(rig, "online")
    for value in ("John Smith", "1 Example Road", "40.00 GBP"):
        assert value not in text


@pytest.mark.spec("RED-013.d")
def test_instructions_stay_as_they_are(rig: Rig) -> None:
    instructions = "Name the brand, like `Bosch`."
    rig.llm.registry.register(replace(NESTED, name="test.brand", instructions=instructions))
    online = rig.model("online", {"ok": True, "confidence": 0.9})
    rig.add("online", "cloud")
    rig.hide("Bosch")
    rig.call("test.brand", {"items": ["Bosch"]})
    [request] = online.received
    assert request.instructions == instructions
    assert json.loads(request.input_json) == {"items": ["[NAME_1]"]}


@pytest.mark.spec("RED-013.a")
def test_found_names_are_whole_words_in_what_is_sent(rig: Rig) -> None:
    online = rig.model("online", summary())
    rig.add("online", "cloud")
    rig.hide("Sanne")
    body = "Sanne belt. Sannes fiets staat in Sannehof, zie Brief_Sanne_2026.pdf"
    rig.call("test.summary", {"subject": "S", "body": body})
    assert json.loads(online.received[0].input_json)["body"] == (
        "[NAME_1] belt. [NAME_1]s fiets staat in Sannehof, zie Brief_[NAME_1]_2026.pdf"
    )


@pytest.mark.spec("RED-010.b")
def test_a_model_on_this_computer_does_not_need_the_name_finder(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    rig.names.fail = True
    assert isinstance(rig.call("test.summary", MESSAGE), Answered)
    assert json.loads(local.received[0].input_json) == MESSAGE


@pytest.mark.spec("RED-011.a")
def test_off_sends_names_never_identifiers(rig: Rig) -> None:
    rig.model("online", summary())
    rig.add("online", "cloud")
    rig.hide("Alex Jansen")
    rig.llm.set_hide_names("alex", False)
    rig.call(
        "test.summary", {"subject": "S", "body": "Dear Alex Jansen, pay to NL91ABNA0417164300"}
    )
    text = sent(rig, "online")
    assert "Alex Jansen" in text and "NL91ABNA0417164300" not in text
    [entry] = rig.attempts(egress_only=True)
    assert entry.names_hidden is False


@pytest.mark.spec("RED-011.b")
def test_off_does_not_need_the_name_finder(rig: Rig) -> None:
    rig.model("online", summary())
    rig.add("online", "cloud")
    rig.names.fail = True
    rig.llm.set_hide_names("alex", False)
    assert isinstance(rig.call("test.summary", MESSAGE), Answered)
