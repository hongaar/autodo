"""The search page, the search.find tool and sensitive facts (SRH-005 to SRH-007)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.html import select, text
from tests.fixtures.search import Searching, searching
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Searching]:
    with searching(tmp_path) as found:
        yield found


def site(s: Searching) -> Site:
    return _site(s.instance, s.rig.claimed.clock)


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


# ── SRH-005 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-005.a")
def test_results_on_the_search_page(s: Searching) -> None:
    home = s.scope()
    doc = s.document(home.id, "Example Plumbing invoice", "Yearly boiler service", on="2027-01-20")
    page = site(s).logged_in().get("/search", params={"q": "boiler"})
    assert page.status_code == 200
    (row,) = select(page.text, "[data-result]")
    assert row["data-kind"] == "document"
    assert text(select(str(row), "[data-result-kind]")[0]) == "Document"
    assert text(select(str(row), "[data-result-scope]")[0]) == "Household"
    assert select(str(row), "[data-result-date]")
    assert select(str(row), "a")[0]["href"] == f"/documents/{doc}"
    (snippet,) = select(str(row), "[data-snippet]")
    assert "<mark>boiler</mark>" in str(snippet).lower()
    assert text(select(page.text, "[data-searched-areas]")[0]) == "Searched all areas."


@pytest.mark.spec("SRH-005.b")
def test_nothing_found(s: Searching) -> None:
    home = s.scope()
    s.todo(home.id, "Water the plants")
    client = site(s).logged_in()
    page = client.get("/search", params={"q": "zzzz"})
    nothing = text(select(page.text, "[data-testid=nothing]")[0])
    assert "Nothing found for “zzzz”" in nothing
    assert not select(page.text, "[data-search-everywhere]")
    faceted = client.get("/search", params={"q": "zzzz", "kind": "todo", "scope": str(home.id)})
    (everywhere,) = select(faceted.text, "[data-search-everywhere]")
    assert everywhere["href"] == "/search?q=zzzz"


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
    garden = s.scope("Garden", home.id)
    office = s.scope("Example BV")
    s.document(office.id, "Permit for the office")
    s.todo(garden.id, "Garden permit")
    long_line = "permit " + "x" * 90
    s.document(home.id, "Household papers", *([long_line] * 60))
    result = find(s, home.id, text="permit")
    scopes = [r["scope"] for r in result["results"]]
    assert scopes.index("Example BV") == len(scopes) - 1
    assert set(scopes[:-1]) == {"Household", "Garden"}
    assert all(len(r["text"]) <= 200 for r in result["results"])
    assert len(result["results"]) <= 20


# ── SRH-007 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-007.a", "AUT-002.a")
def test_sensitive_facts_stay_out_of_the_tool(s: Searching) -> None:
    home = s.scope()
    s.fact(home.id, "Alarm code is 4321", sensitive=True)
    s.fact(home.id, "Alarm serviced in May")
    result = find(s, home.id, text="alarm")
    assert [r["title"] for r in result["results"]] == ["Alarm serviced in May"]
    assert "4321" not in json.dumps(result)
    assert result["counts"] == {"fact": 1}


@pytest.mark.spec("SRH-007.b")
def test_the_page_shows_sensitive_facts_marked(s: Searching) -> None:
    home = s.scope()
    secret = s.fact(home.id, "Alarm code is 4321", sensitive=True)
    s.fact(home.id, "Alarm serviced in May")
    page = site(s).logged_in().get("/search", params={"q": "alarm"})
    rows = {r["data-result"]: r for r in select(page.text, "[data-result]")}
    assert len(rows) == 2
    assert select(str(rows[str(secret)]), "[data-sensitive]")
    others = [r for k, r in rows.items() if k != str(secret)]
    assert not select(str(others[0]), "[data-sensitive]")
