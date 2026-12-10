"""The search.find tool and sensitive facts (SRH-006, SRH-019)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.search import Searching, searching
from tests.fixtures.site import Site, make_site


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Searching]:
    with searching(tmp_path) as found:
        yield found


def site(s: Searching) -> Site:
    return make_site(s.instance, s.rig.claimed.clock)


def answer(reply: str = "", *calls: tuple[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": 0.9,
    }


def find(s: Searching, scope_id: int, **inputs: Any) -> dict[str, Any]:
    done = s.instance.assistant.request("search.find", scope_id, inputs, "a test")
    assert done.result is not None
    return dict(done.result)


# ── SRH-006 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-006.a")
def test_chat_finds_a_document_filed_in_an_earlier_conversation(s: Searching) -> None:
    home = s.scope()
    doc = s.document(home.id, "Example Plumbing invoice", "Repair of the kitchen tap")
    chat = s.instance.chat
    earlier = chat.start("alex", home.id, "Filing")
    del earlier
    model = s.rig.model(
        "local-a", answer("", ("search.find", {"text": "plumbing"})), answer("Found it")
    )
    s.rig.add("local-a", "local")
    conversation = chat.send("alex", home.id, None, "Where is the plumbing invoice?")
    events = list(chat.respond("alex", conversation))
    second = json.loads(model.received[-1].input_json)
    shown = json.dumps(second)
    assert f'"id": {doc}' in shown
    assert "Example Plumbing invoice" in shown
    assert "Household" in shown
    assert [e.data.get("text") for e in events if e.kind == "reply"] == ["Found it"]


@pytest.mark.spec("SRH-006.b")
def test_results_are_short_and_ordered_by_area(s: Searching) -> None:
    home = s.scope()
    office = s.scope("Example BV")
    s.document(office.id, "Permit for the office")
    s.todo(home.id, "Garden permit")
    long_line = "permit " + "x" * 90
    s.document(home.id, "Household papers", *([long_line] * 60))
    result = find(s, home.id, text="permit")
    scopes = [r["scope"] for r in result["results"]]
    assert scopes.index("Example BV") == len(scopes) - 1
    assert set(scopes[:-1]) == {"Household"}
    assert all(len(r["text"]) <= 200 for r in result["results"])
    assert len(result["results"]) <= 20


# ── SRH-019 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-019.a", "AUT-002.a")
def test_sensitive_facts_stay_out_of_the_tool(s: Searching) -> None:
    home = s.scope()
    s.fact(home.id, "Alarm code is 4321", sensitive=True)
    s.fact(home.id, "Alarm serviced in May")
    result = find(s, home.id, text="alarm")
    assert [r["title"] for r in result["results"]] == ["Alarm serviced in May"]
    assert "4321" not in json.dumps(result)
    assert result["counts"] == {"fact": 1}


@pytest.mark.spec("SRH-019.b")
def test_a_users_search_marks_sensitive_facts(s: Searching) -> None:
    home = s.scope()
    secret = s.fact(home.id, "Alarm code is 4321", sensitive=True)
    s.fact(home.id, "Alarm serviced in May")
    found = s.search("alarm", actor="user:alex", user="alex")
    marked = {h.title: h.sensitive for h in found.hits}
    assert marked == {"Alarm code is 4321": True, "Alarm serviced in May": False}
    assert secret in [h.item_id for h in found.hits]
