"""Chat: conversations, the tool loop, waiting, questions and the events of an answer.

CHT-001.a/b, CHT-002.b, CHT-003.a/b/c, CHT-006.a/b,
CHT-026.a/b. Find's live steps, thinking, Stop and follow-ups
(CHT-021 to CHT-025) are tested through its API in tests/integration/search/test_find.py.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from autodo.chat import ChatService, Event
from autodo.core.assistant.chat import STOPPED
from autodo.ports.assistant import State
from autodo.ports.scopes import Outcome
from tests.fixtures.assistant import actions, item, level, scope
from tests.fixtures.llm import Rig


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


@pytest.mark.spec("CHT-003.a")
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
    [proposal] = actions(rig, states=[State.PROPOSED])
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


@pytest.mark.spec("CHT-026.a")
def test_only_the_offered_tools_can_be_named(rig: Rig) -> None:
    household = scope(rig)
    level(rig, household.id, "example.tag", "off")
    local = rig.model("local-a", answer("Hello"))
    rig.add("local-a", "local")
    say(rig, household.id, "Hello")
    calls = local.received[0].output_schema["properties"]["tool_calls"]
    allowed = calls["items"]["properties"]["tool"]["enum"]
    assert sorted(allowed) == sorted(t["name"] for t in sent(local)["tools"])
    assert "example.search" in allowed and "example.tag" not in allowed


@pytest.mark.spec("CHT-026.b")
def test_an_invented_tool_is_corrected_and_not_shown(rig: Rig) -> None:
    household = scope(rig)
    invented = ("mail.search", {"text": "GitHub"})
    local = rig.model("local-a", answer("", invented), answer("", SEARCH), answer("Found 2 items"))
    rig.add("local-a", "local")
    conversation, events = say(rig, household.id, "Any warnings from GitHub?")
    [result] = sent(local, 1)["tool_results"]
    assert result["tool"] == "mail.search" and "example.search" in result["error"]
    assert next(e for e in events if e.kind == "reply").data["text"] == "Found 2 items"
    assert [e.data["tool"] for e in events if e.kind == "tool"] == ["example.search"]
    kept = chat(rig).view(conversation).messages[-1].tool_events
    assert [e["tool"] for e in kept] == ["example.search"]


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


def test_the_waiting_reason_explains_itself(rig: Rig) -> None:
    household = scope(rig)
    cloud = rig.model("small-a", answer("Hi"))
    rig.add("small-a", "cloud")
    rig.names.fail = True
    conversation, events = say(rig, household.id, "Hello?")
    assert [e.kind for e in events][-2:] == ["waiting", "end"]
    assert cloud.received == []
    (waiting,) = [m for m in chat(rig).view(conversation).messages if m.state == "waiting"]
    assert waiting.waiting_reason == "names could not be hidden"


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


# ── the events of an answer ─────────────────────────────────────────────────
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
    assert (reply.data["text"], reply.data["stopped"]) == ("Stopped.", True)


def test_events_name_the_working_model(rig: Rig) -> None:
    household = scope(rig)
    rig.model("cloud-small", answer("Surely", confidence=0.9))
    rig.add("cloud-small", "cloud")
    conversation, events = say(rig, household.id, "Hello")
    assert [e.data["name"] for e in events if e.kind == "model"] == ["cloud-small"]
    reply = next(e for e in events if e.kind == "reply")
    assert reply.data["model"] == "cloud-small"
    assert chat(rig).view(conversation).messages[-1].model_name == "cloud-small"


def test_events_say_names_are_being_hidden(rig: Rig) -> None:
    household = scope(rig)
    rig.model("cloud-small", answer("Done", confidence=0.9))
    rig.add("cloud-small", "cloud")
    rig.hide("Jan Jansen")
    _conversation, events = say(rig, household.id, "Hello Jan Jansen")
    kinds = [(e.kind, e.data.get("name")) for e in events if e.kind in ("hiding_names", "model")]
    assert kinds == [("hiding_names", None), ("model", "cloud-small")]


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
