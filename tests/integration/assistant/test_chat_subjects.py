"""Chat finds subjects by name and adds and removes facts (issue #40).

CHT-015.a, CHT-016.a, SBJ-010.a/b/c, MEM-009.a, MEM-010.a/b, MEM-011.a/b/c, MEM-012.a, MSC-008.a.
Bare placeholders (RED-007) are unit-tested in tests/unit/test_llm_redaction.py.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from autodo.core.assistant.chat import CHAT_RESPOND
from autodo.core.llm.evals import EvalCase, packaged_eval_set
from autodo.core.llm.redaction import KnownValue
from autodo.ports.assistant import ASSISTANT, State
from autodo.ports.jobs import JobStatus
from autodo.ports.scopes import SUBJECT_ANCHOR
from autodo.scopes import ActionRefused
from tests.fixtures.assistant import level, scope, svc
from tests.fixtures.llm import Rig


def answer(reply: str = "", *calls: tuple[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": 0.9,
    }


def subject(rig: Rig, scope_id: int, name: str, kind: str) -> int:
    made = rig.instance.subjects.create("user:alex", scope_id, name, kind, [])
    assert made is not None
    return made


def fact(rig: Rig, subject_id: int, text: str) -> int:
    return rig.instance.subjects.add_fact("alex", subject_id, text)


def say(rig: Rig, scope_id: int, text: str) -> list[Any]:
    conversation = rig.instance.chat.send("alex", scope_id, None, text)
    return list(rig.instance.chat.respond("alex", conversation))


def sent(model: Any, index: int = -1) -> dict[str, Any]:
    return json.loads(model.received[index].input_json)


def cloud(rig: Rig, *answers: Any) -> Any:
    """A cloud model for chat that only the pattern rules and known values hide from."""
    model = rig.model("small-a", *answers)
    rig.add("small-a", "cloud_small", key="sk-synthetic")
    rig.policy("chat.respond", "cloud_only", "cloud_small", hide="off")
    return model


def local(rig: Rig, *answers: Any) -> Any:
    model = rig.model("local-a", *answers)
    rig.add("local-a", "local")
    return model


def find(rig: Rig, scope_id: int, **inputs: Any) -> list[dict[str, Any]]:
    return svc(rig).read("subject.find", scope_id, inputs, ASSISTANT)["results"]


def fact_row(rig: Rig, item_id: int) -> Any:
    with rig.instance.store.session() as session:
        return session.get_fact(item_id)


def make_iban() -> str:
    """A valid Dutch-format IBAN with the fictional bank code, built at runtime."""
    body = "FAKE" + "0" * 4 + "123456"
    digits = "".join(str(int(ch, 36)) for ch in body + "NL00")
    return f"NL{98 - int(digits) % 97:02d}{body}"


# ── the chat context and instructions (CHT-015, CHT-016) ────────────────────
@pytest.mark.spec("CHT-016.a")
def test_subjects_in_the_chat_context(rig: Rig) -> None:
    household = scope(rig)
    garden = scope(rig, "Garden", household.id)
    bv = scope(rig, "Example BV")
    car = subject(rig, household.id, "my car", "car")
    shed = subject(rig, garden.id, "Old shed", "building")
    van = subject(rig, bv.id, "Office van", "car")
    model = cloud(rig, answer("Hello"))
    say(rig, household.id, "Hello")
    context = sent(model)["context"]
    for name in ("my car", "Old shed", "Office van"):
        assert name not in context
    lines = [line for line in context.splitlines() if line.startswith("- [")]
    assert lines == [
        f"- [CAR_1] (car, Household, subject {car})",
        f"- [CAR_2] (car, Example BV, subject {van})",
        f"- [BUILDING_1] (building, Garden, subject {shed})",
    ]


@pytest.mark.spec("CHT-015.a")
def test_the_instructions_ask_for_plain_replies() -> None:
    text = CHAT_RESPOND.instructions
    assert "plain, everyday language" in text
    assert "never mention tool names, ids or placeholders" in text
    cases = packaged_eval_set(CHAT_RESPOND.name) or []
    known = [c for c in cases if c.known]
    tools = {call["tool"] for c in known for call in c.expect["tool_calls"]}
    assert tools >= {"subject.find", "subject.read", "memory.search", "fact.add", "fact.remove"}
    for case in known:
        message = case.input["messages"][-1]["text"].casefold()
        assert any(k.text.casefold() in message for k in case.known)


# ── finding subjects (SBJ-010) ──────────────────────────────────────────────
@pytest.mark.spec("SBJ-010.a")
def test_finding_a_subject_by_name_or_alias(rig: Rig) -> None:
    household = scope(rig)
    family = subject(rig, household.id, "Family car", "car")
    alias = subject(rig, household.id, "my car", "car")
    rig.instance.subjects.merge("alex", alias, family)
    policy = subject(rig, household.id, "Car insurance", "policy")
    found = find(rig, household.id, text="CAR")
    assert {(r["id"], r["kind"], r["scope"]) for r in found} == {
        (family, "car", "Household"),
        (policy, "policy", "Household"),
    }
    assert [r["id"] for r in find(rig, household.id, text="my car", kind="Car")] == [family]


@pytest.mark.spec("SBJ-010.b")
def test_a_placeholder_finds_the_subject_it_hides(rig: Rig) -> None:
    household = scope(rig)
    car = subject(rig, household.id, "my car", "car")
    model = cloud(
        rig,
        answer("", ("subject.find", {"text": "[CAR_1]"})),
        answer("", ("subject.find", {"text": "CAR_1"})),
        answer("Found it"),
    )
    say(rig, household.id, "remove the test fact from my car")
    assert "my car" not in model.received_text()
    for index in (1, 2):
        [result] = sent(model, index)["tool_results"]
        assert [r["id"] for r in result["result"]["results"]] == [car]


@pytest.mark.spec("SBJ-010.c")
def test_subjects_in_other_scopes_are_found_too(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    van = subject(rig, bv.id, "Office van", "car")
    insurance = subject(rig, household.id, "Van insurance", "policy")
    found = find(rig, household.id, text="van")
    assert [(r["id"], r["scope"]) for r in found] == [
        (insurance, "Household"),
        (van, "Example BV"),
    ]


# ── memory search (MEM-009) ─────────────────────────────────────────────────
@pytest.mark.spec("MEM-009.a")
def test_search_results_name_their_subject(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    rule = rig.instance.scopes.add_rule("alex", household.id, "Pay bills on Fridays")
    car = subject(rig, household.id, "Family car", "car")
    test = fact(rig, car, "test")
    tyres = fact(rig, car, "Winter tyres in the shed")
    rig.instance.scopes.add_fact("alex", household.id, "Alarm code test 4321", sensitive=True)
    office = rig.instance.scopes.add_fact("alex", bv.id, "Office test day")
    found = svc(rig).read("memory.search", household.id, {"text": "s"}, ASSISTANT)["results"]
    owner = {"id": car, "name": "Family car"}
    assert {"type": "rule", "id": rule, "text": "Pay bills on Fridays", "scope": "Household"} in (
        found
    )
    for item_id, text in ((test, "test"), (tyres, "Winter tyres in the shed")):
        entry = {"type": "fact", "id": item_id, "text": text, "scope": "Household"}
        assert {**entry, "subject": owner} in found
    assert found[-1] == {
        "type": "fact",
        "id": office,
        "text": "Office test day",
        "scope": "Example BV",
    }
    assert "Alarm code" not in str(found)


# ── adding and removing facts (MEM-010, MEM-011, MEM-012) ───────────────────
@pytest.mark.spec("MEM-010.a")
def test_adding_a_fact_from_chat(rig: Rig) -> None:
    household = scope(rig)
    car = subject(rig, household.id, "Family car", "car")
    add = ("fact.add", {"text": "Winter tyres in the shed", "subject_id": car})
    local(rig, answer("I noted it", add), answer("I noted it"))
    events = say(rig, household.id, "Note that the winter tyres are in the shed")
    [step] = [e for e in events if e.kind == "tool"]
    assert step.data["state"] == State.APPLIED.value
    action = svc(rig).action(step.data["action_id"])
    assert action.item_id is not None
    added = fact_row(rig, action.item_id)
    assert (added.anchor_kind, added.anchor_id, added.text) == (
        SUBJECT_ANCHOR,
        car,
        "Winter tyres in the shed",
    )
    assert added.source == "assistant" and not added.sensitive
    assert (action.tool, action.reason) == ("fact.add", "I noted it")


@pytest.mark.spec("MEM-010.b")
def test_sensitive_text_is_refused(rig: Rig) -> None:
    household = scope(rig)
    text = f"Pay to {make_iban()}"
    local(rig, answer("", ("fact.add", {"text": text})), answer("I could not"))
    events = say(rig, household.id, "Remember the account")
    [step] = [e for e in events if e.kind == "tool"]
    assert "sensitive" in step.data["error"]
    with rig.instance.store.session() as session:
        assert session.facts([household.id], include_sensitive=True) == []
    assert svc(rig).list_actions()[0] == []


@pytest.mark.spec("MEM-011.a")
def test_removing_a_fact_from_chat_and_undoing_it(rig: Rig) -> None:
    household = scope(rig)
    car = subject(rig, household.id, "Family car", "car")
    test = fact(rig, car, "test")
    rig.instance.scopes.set_pinned("alex", test, True)
    local(rig, answer("I removed it", ("fact.remove", {"fact_id": test})), answer("I removed it"))
    events = say(rig, household.id, "remove the test fact from my car")
    [step] = [e for e in events if e.kind == "tool"]
    action = svc(rig).action(step.data["action_id"])
    assert (action.state, action.level) == (State.APPLIED, "act_with_undo")
    assert fact_row(rig, test) is None
    assert "test" not in [f.text for f in rig.instance.subjects.subject_page(car).facts]
    svc(rig).undo("alex", action.id)
    back = fact_row(rig, test)
    assert back is not None and back.pinned
    assert (back.anchor_kind, back.anchor_id) == (SUBJECT_ANCHOR, car)


@pytest.mark.spec("MEM-011.b")
def test_sensitive_facts_and_rules_are_refused_other_scopes_are_not(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    secret = rig.instance.scopes.add_fact("alex", household.id, "Alarm code 4321", sensitive=True)
    rule = rig.instance.scopes.add_rule("alex", household.id, "Pay bills on Fridays")
    parking = rig.instance.scopes.add_fact("alex", bv.id, "Parking at the back")
    for refused in (secret, rule):
        with pytest.raises(ActionRefused):
            svc(rig).request("fact.remove", household.id, {"fact_id": refused}, "Asked in chat")
    assert fact_row(rig, secret) is not None
    with rig.instance.store.session() as session:
        assert session.get_rule(rule) is not None
    done = svc(rig).request("fact.remove", household.id, {"fact_id": parking}, "Asked in chat")
    assert done.state == State.APPLIED.value
    assert fact_row(rig, parking) is None


@pytest.mark.spec("MEM-011.c")
def test_removing_follows_autonomy(rig: Rig) -> None:
    household = scope(rig)
    bins = rig.instance.scopes.add_fact("alex", household.id, "Bin day is Tuesday")
    level(rig, household.id, "fact.remove", "suggest")
    local(rig, answer("I proposed it", ("fact.remove", {"fact_id": bins})), answer("I proposed it"))
    events = say(rig, household.id, "Forget bin day")
    [step] = [e for e in events if e.kind == "tool"]
    assert step.data["state"] == State.PROPOSED.value
    assert fact_row(rig, bins) is not None
    svc(rig).approve("alex", step.data["action_id"])
    assert fact_row(rig, bins) is None


@pytest.mark.spec("MEM-012.a")
def test_the_facts_scope_decides(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    level(rig, household.id, "fact.remove", "act_with_undo")
    level(rig, bv.id, "fact.remove", "suggest")
    parking = rig.instance.scopes.add_fact("alex", bv.id, "Parking at the back")
    local(rig, answer("I proposed it", ("fact.remove", {"fact_id": parking})), answer("Done"))
    events = say(rig, household.id, "Forget the parking")
    [step] = [e for e in events if e.kind == "tool"]
    action = svc(rig).action(step.data["action_id"])
    assert (action.state, action.scope_id) == (State.PROPOSED, bv.id)
    assert fact_row(rig, parking) is not None


# ── evals with known values (MSC-008) ───────────────────────────────────────
@pytest.mark.spec("MSC-008.a")
def test_a_case_with_known_values_runs_with_and_without_them(rig: Rig) -> None:
    def pick(request: Any) -> dict[str, Any]:
        if "my car" in request.input_json:
            return answer("", ("subject.find", {"text": "my car"}))
        return answer("Which car?")

    model = cloud(rig, pick)
    small = next(c for c in rig.llm.connections() if c.name == "small-a")
    rig.sets["chat.respond"] = [
        EvalCase(
            {
                "context": "",
                "messages": [{"role": "user", "text": "What do you know about my car?"}],
                "tools": [],
                "tool_results": [],
            },
            {"tool_calls": [{"tool": "subject.find"}]},
            (KnownValue("CAR", "my car"),),
        )
    ]
    outcome = rig.llm.run_evals("alex", small.id)
    assert outcome.status is JobStatus.SUCCEEDED
    inputs = [r.input_json for r in model.received if r.workload == "chat.respond"]
    assert len(inputs) == 2
    assert any("[CAR_1]" in i and "my car" not in i for i in inputs)
    assert any("my car" in i for i in inputs)
    assert "chat.respond 0.00 over 1 cases" in outcome.message
