"""Chat: conversations, the tool loop, waiting, onboarding, questions and votes.

CHT-001.a/b, CHT-002.b, CHT-003.a/b/c, CHT-004.a/b (events), CHT-005.a, CHT-006.a/b, CHT-007.a,
CHT-010.b, CHT-011.a/b, CHT-012.a/b/c, CHT-013.b, LLM-007.d.
The SSE endpoint, the panel and the workloads page are in tests/integration/web.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from autodo.chat import ChatService, Event
from autodo.core.assistant.chat import STOPPED
from autodo.core.scopes.workloads import INTERVIEW
from autodo.ports.assistant import State
from autodo.ports.llm import ModelAnswer
from autodo.ports.scopes import Outcome
from autodo.scopes import ActionRefused
from tests.fixtures.assistant import item, level, scope, svc
from tests.fixtures.llm import Rig, entities


def chat(rig: Rig) -> ChatService:
    return rig.instance.chat


def answer(
    reply: str = "", *calls: tuple[str, dict[str, Any]], confidence: float = 0.9
) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": confidence,
    }


SEARCH = ("example.search", {"text": "invoice"})


def say(
    rig: Rig, scope_id: int | None, text: str, conversation: int | None = None
) -> tuple[int, list[Event]]:
    conversation = chat(rig).send("alex", scope_id, conversation, text)
    return conversation, list(chat(rig).respond("alex", conversation))


def sent(model: Any, index: int = -1) -> dict[str, Any]:
    return json.loads(model.received[index].input_json)


@pytest.mark.spec("CHT-001.a")
def test_the_conversation_follows_the_scope(rig: Rig) -> None:
    scope(rig)
    bv = scope(rig, "Example BV")
    rig.instance.scopes.set_charter("alex", bv.id, "A one-person BV")
    local = rig.model("local-a", answer("Hello"))
    rig.add("local-a", "local")
    conversation, _ = say(rig, bv.id, "What is this scope?")
    assert chat(rig).conversation(conversation).scope_id == bv.id
    assert sent(local)["context"] == rig.instance.scopes.context(bv.id, 4000).text
    assert "A one-person BV" in sent(local)["context"]


@pytest.mark.spec("SCP-011.c")
def test_things_without_an_area_go_to_the_default_area(rig: Rig) -> None:
    household = scope(rig)
    scope(rig, "Example BV")
    local = rig.model("local-a", answer("Hello"))
    rig.add("local-a", "local")
    conversation, _ = say(rig, None, "Hello")
    assert chat(rig).conversation(conversation).scope_id == household.id
    assert f"Scope {household.id}: Household" in sent(local)["context"]


@pytest.mark.spec("CHT-001.b")
def test_conversations_are_kept(rig: Rig) -> None:
    household = scope(rig)
    local = rig.model("local-a", answer("Tuesday"), answer("Yes, every week"))
    rig.add("local-a", "local")
    conversation, _ = say(rig, household.id, "When is bin day?")
    [view] = chat(rig).conversations("alex")
    assert [m.text for m in view.messages] == ["When is bin day?", "Tuesday"]
    say(rig, None, "Every week?", conversation)
    assert sent(local)["messages"] == [
        {"role": "user", "text": "When is bin day?"},
        {"role": "assistant", "text": "Tuesday"},
        {"role": "user", "text": "Every week?"},
    ]


@pytest.mark.spec("CHT-002.b")
def test_tools_that_are_off_are_not_offered(rig: Rig) -> None:
    household = scope(rig)
    level(rig, household.id, "example.tag", "off")
    local = rig.model("local-a", answer("Hello"))
    rig.add("local-a", "local")
    say(rig, household.id, "Hello")
    names = [t["name"] for t in sent(local)["tools"]]
    assert "example.search" in names and "example.tag" not in names


@pytest.mark.spec("CHT-003.a", "CHT-004.a")
def test_a_read_tools_result_goes_back(rig: Rig) -> None:
    household = scope(rig)
    local = rig.model("local-a", answer("", SEARCH), answer("Found 2 items"))
    rig.add("local-a", "local")
    _conversation, events = say(rig, household.id, "Any invoices?")
    assert [e.kind for e in events] == ["model", "tool", "model", "reply", "end"]
    assert events[1].data["tool"] == "example.search"
    assert events[3].data["text"] == "Found 2 items"
    [result] = sent(local, 1)["tool_results"]
    assert result["result"]["results"] == ["Synthetic invoice 1", "Synthetic invoice 2"]


@pytest.mark.spec("CHT-003.b")
def test_acting_tools_follow_autonomy(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    rig.model(
        "local-a",
        answer("I proposed a tag", ("example.tag", {"item_id": letter, "tag": "urgent"})),
        answer("I proposed a tag"),
    )
    rig.add("local-a", "local")
    _conversation, events = say(rig, household.id, "Tag the letter")
    [proposal], _ = svc(rig).list_actions(states=[State.PROPOSED])
    assert proposal.action.reason == "I proposed a tag"
    assert proposal.action.call_ids
    reply = next(e for e in events if e.kind == "reply")
    assert reply.data["actions"] == [proposal.action.id]
    assert reply.data["text"] == "I proposed a tag"
    step = next(e for e in events if e.kind == "tool")
    assert step.data["state"] == "proposed" and step.data["action_id"] == proposal.action.id
    with rig.instance.store.session() as session:
        assert session.get_setting(f"example.tag:{letter}") is None


@pytest.mark.spec("CHT-003.c")
def test_the_request_limit(rig: Rig) -> None:
    household = scope(rig)
    local = rig.model("local-a", answer("Still looking", SEARCH))
    rig.add("local-a", "local")
    _conversation, events = say(rig, household.id, "Find everything")
    assert len(local.received) == 4
    reply = next(e for e in events if e.kind == "reply")
    assert reply.data["text"] == f"Still looking\n{STOPPED}"


@pytest.mark.spec("CHT-004.b")
def test_a_waiting_answer(rig: Rig) -> None:
    household = scope(rig)
    conversation, events = say(rig, household.id, "Hello?")
    assert [e.kind for e in events] == ["waiting", "end"]
    assert events[0].data["reason"]
    view = chat(rig).view(conversation)
    assert view.retry is not None and view.retry.text == "Hello?"
    rig.model("local-a", answer("Hi"))
    rig.add("local-a", "local")
    chat(rig).retry("alex", conversation)
    assert [e.kind for e in chat(rig).respond("alex", conversation)] == ["model", "reply", "end"]
    assert chat(rig).view(conversation).retry is None


@pytest.mark.spec("LLM-007.d")
def test_the_waiting_reason_explains_itself(rig: Rig) -> None:
    household = scope(rig)
    rig.model("laptop", ModelAnswer('{"entities": [{"kind": "na', 40, 1024, 5, b"", truncated=True))
    cloud = rig.model("small-a", answer("Hi"))
    rig.add("laptop", "local")
    rig.add("small-a", "cloud_small")
    rig.policy("chat.respond", "cloud_only", "cloud_small", without="wait", hide="on")
    conversation, events = say(rig, household.id, "Hello?")
    assert [e.kind for e in events][-2:] == ["waiting", "end"]
    assert cloud.received == []
    (waiting,) = [m for m in chat(rig).view(conversation).messages if m.state == "waiting"]
    reason = waiting.waiting_reason or ""
    assert "Names couldn't be hidden on this computer" in reason
    assert "laptop: cut off at the output limit" in reason
    assert "Nothing was sent to the cloud" in reason and "Send anyway" in reason


@pytest.mark.spec("CHT-005.a")
def test_onboarding_in_chat(rig: Rig) -> None:
    bv = scope(rig, "Example BV")
    rig.model("local-a", {"charter": "A one-person BV for consulting.", "confidence": 0.9})
    rig.add("local-a", "local")
    conversation = chat(rig).start_onboarding("alex", bv.id)
    asked = [chat(rig).view(conversation).messages[-1].text]
    for answer_text in ("Consulting", "A Dutch BV", "Alex, director", "Example Accountants"):
        events = list(
            chat(rig).respond("alex", chat(rig).send("alex", None, conversation, answer_text))
        )
        asked.append(events[0].data["text"])
    assert asked[:4] == [q for _key, q in INTERVIEW]
    assert "A one-person BV for consulting." in asked[4]
    [proposal], _ = svc(rig).list_actions(tool="scope.set_charter", states=[State.PROPOSED])
    assert proposal.action.inputs["text"] == "A one-person BV for consulting."
    assert rig.instance.scopes.charter(bv.id) == ""
    svc(rig).approve("alex", proposal.action.id)
    assert rig.instance.scopes.charter(bv.id) == "A one-person BV for consulting."


@pytest.mark.spec("CHT-006.a")
def test_answering_a_question(rig: Rig) -> None:
    bv = scope(rig, "Example BV")
    question = chat(rig).raise_question(bv.id, "Is Example Supplies a supplier of Example BV?")
    conversation = chat(rig).answer("alex", question, "Yes")
    view = chat(rig).view(conversation)
    assert view.conversation.scope_id == bv.id
    assert [m.text for m in view.messages] == [
        "Is Example Supplies a supplier of Example BV?",
        "Yes",
    ]
    assert chat(rig).questions() == []


@pytest.mark.spec("CHT-006.b")
def test_dismissing_a_question(rig: Rig) -> None:
    bv = scope(rig, "Example BV")
    question = chat(rig).raise_question(bv.id, "Is Example Supplies a supplier?")
    chat(rig).dismiss("alex", question)
    assert chat(rig).questions() == []
    latest = rig.instance.scopes.memory(bv.id).episodes[0]
    assert latest.outcome is Outcome.IGNORED and f"question {question}" in latest.what


@pytest.mark.spec("CHT-007.a")
def test_a_thumbs_down(rig: Rig) -> None:
    household = scope(rig)
    rig.model("local-a", answer("Tuesday"))
    rig.add("local-a", "local")
    _conversation, events = say(rig, household.id, "When is bin day?")
    reply = next(e for e in events if e.kind == "reply")
    chat(rig).vote("alex", reply.data["message_id"], "up")
    chat(rig).vote("alex", reply.data["message_id"], "down")
    [row] = [r for r in rig.llm.score_rows() if r.workload == "chat.respond"]
    assert (row.agreements, row.outcomes) == (0, 1)


# ── chat-side-panel ────────────────────────────────────────────────────────
@pytest.mark.spec("CHT-010.b")
def test_stop_ends_the_answer_after_the_current_step(rig: Rig) -> None:
    household = scope(rig)
    local = rig.model("local-a", answer("Still looking", SEARCH))
    rig.add("local-a", "local")
    conversation = chat(rig).send("alex", household.id, None, "Find everything")
    events: list[Event] = []

    def emit(event: Event) -> None:
        events.append(event)
        if event.kind == "tool":
            chat(rig).stop("alex", conversation)

    chat(rig).work("alex", conversation, emit)
    assert len(local.received) in (1, 2)
    reply = next(e for e in events if e.kind == "reply")
    assert reply.data["text"].endswith("Stopped by you.")


@pytest.mark.spec("CHT-011.a")
def test_events_name_the_working_model(rig: Rig) -> None:
    household = scope(rig)
    rig.model("local-test", answer("Maybe", confidence=0.3))
    rig.model("cloud-small", answer("Surely", confidence=0.9))
    rig.add("local-test", "local")
    rig.add("cloud-small", "cloud_small")
    rig.policy("chat.respond", "local_first", threshold="0.6", without="send")
    _conversation, events = say(rig, household.id, "Hello")
    models = [e.data for e in events if e.kind == "model"]
    assert [(m["name"], m["local"], m["escalated"]) for m in models] == [
        ("local-test", True, False),
        ("cloud-small", False, True),
    ]
    reply = next(e for e in events if e.kind == "reply")
    assert reply.data["model"] == {"name": "cloud-small", "class": "cloud_small"}
    last = chat(rig).view(_conversation).messages[-1]
    assert (last.model_name, last.model_class) == ("cloud-small", "cloud_small")


@pytest.mark.spec("CHT-011.d")
def test_events_say_names_are_being_hidden(rig: Rig) -> None:
    household = scope(rig)
    rig.model("local-test", entities(("name", "Jan Jansen")))
    rig.model("cloud-small", answer("Done", confidence=0.9))
    rig.add("local-test", "local")
    rig.add("cloud-small", "cloud_small")
    rig.policy("chat.respond", "cloud_only", "cloud_small", hide="on")
    _conversation, events = say(rig, household.id, "Hello Jan Jansen")
    kinds = [(e.kind, e.data.get("name")) for e in events if e.kind in ("redacting", "model")]
    assert kinds == [("redacting", "local-test"), ("model", "cloud-small")]


@pytest.mark.spec("CHT-011.b")
def test_tool_events_carry_a_summary_not_the_result(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    level(rig, household.id, "example.tag", "suggest")
    search = ("example.search", {"text": "three"})
    tag = ("example.tag", {"item_id": letter, "tag": "urgent"})
    rig.model("local-a", answer("", search, tag), answer("Done"))
    rig.add("local-a", "local")
    _conversation, events = say(rig, household.id, "Tag the invoices")
    steps = [e.data for e in events if e.kind == "tool"]
    assert [s["summary"] for s in steps] == ["2 found", "proposed"]
    assert steps[1]["action_id"]
    assert all("result" not in s for s in steps)


@pytest.mark.spec("CON-007.c")
def test_a_model_that_is_off_is_not_offered(rig: Rig) -> None:
    rig.add("local-test", "local")
    small = rig.add("cloud-small", "cloud_small")
    rig.policy("chat.respond", "local_first")
    rig.llm.set_connection_enabled("alex", small.id, False)
    assert [c.name for c in chat(rig).models()] == ["local-test"]


@pytest.mark.spec("CHT-012.a")
def test_only_allowed_models_are_offered(rig: Rig) -> None:
    rig.add("local-test", "local")
    rig.add("cloud-small", "cloud_small")
    rig.policy("chat.respond", "local_only")
    assert [c.name for c in chat(rig).models()] == ["local-test"]
    household = scope(rig)
    conversation = chat(rig).start("alex", household.id, "Hello")
    cloud = next(c for c in rig.llm.gateway.usable() if c.name == "cloud-small")
    with pytest.raises(ActionRefused):
        chat(rig).set_model("alex", conversation, cloud.id)


@pytest.mark.spec("CHT-012.b")
def test_a_chosen_model_answers(rig: Rig) -> None:
    household = scope(rig)
    rig.model("local-test", answer("Local answer", confidence=0.3))
    cloud = rig.model("cloud-small", answer("Cloud answer"))
    local = rig.add("local-test", "local")
    rig.add("cloud-small", "cloud_small")
    rig.policy("chat.respond", "local_first", threshold="0.6", without="send")
    conversation = chat(rig).start("alex", household.id, "Hello")
    chat(rig).set_model("alex", conversation, local.id)
    _conversation, events = say(rig, None, "Hello", conversation)
    assert next(e for e in events if e.kind == "reply").data["text"] == "Local answer"
    assert cloud.received == []
    with rig.instance.store.session() as session:
        summaries = [e.summary for e in session.list_events(0, 100)]
    assert any("model local-test" in s for s in summaries)


@pytest.mark.spec("CHT-012.c")
def test_an_unreachable_chosen_model_waits_until_auto(rig: Rig) -> None:
    household = scope(rig)
    rig.model("cloud-small", answer("Cloud answer"))
    down = rig.add("local-test", "local")  # no fake answers: unreachable
    rig.add("cloud-small", "cloud_small")
    rig.policy("chat.respond", "local_first", without="send")
    conversation = chat(rig).start("alex", household.id, "Hello")
    chat(rig).set_model("alex", conversation, down.id)
    _conversation, events = say(rig, None, "Hello", conversation)
    waiting = next(e for e in events if e.kind == "waiting")
    assert waiting.data["pinned"] is True
    chat(rig).set_model("alex", conversation, None)
    chat(rig).retry("alex", conversation)
    events = list(chat(rig).respond("alex", conversation))
    assert next(e for e in events if e.kind == "reply").data["text"] == "Cloud answer"


@pytest.mark.spec("CHT-013.b")
def test_another_scope_starts_a_new_conversation(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    rig.model("local-a", answer("Hi"))
    rig.add("local-a", "local")
    first, _ = say(rig, household.id, "Hello")
    second, _ = say(rig, bv.id, "Hello")
    assert second != first
    assert chat(rig).conversation(second).scope_id == bv.id
    assert len(chat(rig).view(first).messages) == 2
