"""Find or ask (change redesign-find-or-ask): SRH-013 to SRH-016 and CHT-017 to CHT-020, through
the Find service and its API. Synthetic data only (constitution P2)."""

from __future__ import annotations

import warnings
from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web.app import create_web_app
from autodo.core.llm.evals import packaged_eval_set
from tests.fixtures.search import Searching, searching
from tests.fixtures.site import ORIGIN, PASSWORD
from tests.fixtures.synthetic.camt import EXAMPLE_HOUSEHOLD, Entry, Statement, camt053
from tests.integration.search.test_search_page_and_tool import site

_serial = count(1)


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Searching]:
    with searching(tmp_path) as found:
        yield found


def api(s: Searching, user: str = "alex") -> TestClient:
    """A client of the new app's API, logged in as ``user``."""
    found = site(s)
    client = TestClient(
        create_web_app(found.context()),
        base_url=ORIGIN,
        client=("127.0.0.1", 50000),
        follow_redirects=False,
        headers={"Origin": ORIGIN},
    )
    assert found.login(client, user).status_code == 200  # type: ignore[attr-defined]
    return client


def payments(s: Searching, scope_id: int, *entries: tuple[str, str, str]) -> list[int]:
    """Import ``(amount, counterparty, description)`` payments; their item ids."""
    n = next(_serial)
    stated = Statement(
        iban=EXAMPLE_HOUSEHOLD,
        id=f"S-{n}",
        start="2026-01-01",
        end="2026-12-31",
        entries=[
            Entry(a, "2026-12-08", c, description=d, ref=f"R-{n}-{i}")
            for i, (a, c, d) in enumerate(entries)
        ],
    )
    done = s.instance.ledger.upload("alex", scope_id, f"s{n}.xml", camt053(stated))
    assert done.action_id is not None
    result = s.instance.assistant.action(done.action_id).result or {}
    return [int(i) for i in result.get("added") or []]


def eneco(s: Searching) -> dict[str, Any]:
    """The subject Eneco, 4 mails, 3 papers and 2 payments in Household (SRH-013.a)."""
    home = s.scope()
    subject = s.subject(home.id, "Eneco", "supplier")
    mails = [
        s.mail(home.id, f"Eneco: your bill {m}", sender="Eneco <bills@example.com>") for m in "ABCD"
    ]
    papers = [
        s.document(home.id, f"Eneco, bill {m}", on="2026-12-01", amount_minor=14210, currency="EUR")
        for m in ("November", "October", "September")
    ]
    paid = payments(
        s,
        home.id,
        ("-142.10", "Eneco", "Direct debit November"),
        ("-139.80", "Eneco", "Direct debit October"),
    )
    return {"home": home, "subject": subject, "mails": mails, "papers": papers, "payments": paid}


def answer(reply: str = "", *calls: tuple[str, dict[str, Any]], **more: Any) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": 0.9,
        **more,
    }


# ── SRH-013, SRH-014 ───────────────────────────────────────────────────────
@pytest.mark.spec("SRH-013.a")
def test_a_word_finds_in_every_group(s: Searching) -> None:
    world = eneco(s)
    found = api(s).get("/api/find", params={"q": "eneco"}).json()
    assert list(found) == ["subjects", "mail", "papers", "money", "can_ask"]
    assert [m["title"] for m in found["subjects"]["matches"]] == ["Eneco"]
    assert (len(found["mail"]["matches"]), found["mail"]["more"]) == (3, 1)
    assert (len(found["papers"]["matches"]), found["papers"]["more"]) == (3, 0)
    assert (len(found["money"]["matches"]), found["money"]["more"]) == (2, 0)
    assert found["can_ask"] is False
    money = found["money"]["matches"][0]
    assert money["kind"] == "money"
    assert money["amount"]["minor"] in (-14210, -13980)
    assert {m["id"] for m in found["money"]["matches"]} == {str(i) for i in world["payments"]}
    assert all(
        m["area"] == world["home"].id for g in ("mail", "papers") for m in found[g]["matches"]
    )


@pytest.mark.spec("SRH-013.b")
def test_every_area_by_default(s: Searching) -> None:
    home = s.scope()
    business = s.scope("Business")
    s.document(business.id, "Invoice to Studio Vos")
    s.mail(home.id, "Question from Studio Vos")
    found = api(s).get("/api/find", params={"q": "vos"}).json()
    assert [(m["title"], m["area"]) for m in found["papers"]["matches"]] == [
        ("Invoice to Studio Vos", business.id)
    ]
    assert [(m["title"], m["area"]) for m in found["mail"]["matches"]] == [
        ("Question from Studio Vos", home.id)
    ]
    narrowed = api(s).get("/api/find", params={"q": "vos", "area": business.id}).json()
    assert narrowed["mail"]["matches"] == []


@pytest.mark.spec("SRH-014.a")
def test_only_mail(s: Searching) -> None:
    world = eneco(s)
    found = api(s).get("/api/find", params={"q": "eneco", "place": "mail"}).json()
    assert {m["id"] for m in found["mail"]["matches"]} == {str(i) for i in world["mails"]}
    assert found["mail"]["more"] == 0
    assert (
        found["subjects"]["matches"]
        == found["papers"]["matches"]
        == found["money"]["matches"]
        == []
    )
    two_words = api(s).get("/api/find", params={"q": "eneco bill", "place": "mail"}).json()
    assert two_words["can_ask"] is True


# ── SRH-015 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-015.a")
def test_what_i_know(s: Searching) -> None:
    world = eneco(s)
    subject = world["subject"]
    s.subject_fact(subject, "Customer number 55 20 183")
    s.subject_fact(subject, "Portal password hint: the cat", sensitive=True)
    for item in world["papers"][:2] + world["mails"][:3]:
        s.about(item, subject)
    known = api(s).get(f"/api/find/subjects/{subject}").json()
    assert (known["name"], known["kind"], known["area"]) == ("Eneco", "supplier", world["home"].id)
    texts = {k["text"]: k["sensitive"] for k in known["knows"]}
    assert texts["Customer number 55 20 183"] is False
    assert texts["Portal password hint: the cat"] is True
    assert (known["papers"], known["mail"], known["money"]) == (2, 3, 0)
    assert api(s).get("/api/find/subjects/99999").status_code == 404


# ── SRH-016 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-016.a")
def test_opened_in_place(s: Searching) -> None:
    world = eneco(s)
    paper = world["papers"][0]
    opened = api(s).get(f"/api/find/items/{paper}").json()
    facts = {f["word"]: (f["value"], f["day"]) for f in opened["facts"]}
    assert facts == {
        "amount": ("€ 142,10", None),
        "date": ("2026-12-01", "2026-12-01"),
        "folder": ("Unsorted", None),
    }
    assert opened["link"] == {"place": "papers", "id": str(paper), "title": "Eneco, bill November"}
    paid = api(s).get(f"/api/find/items/{world['payments'][0]}").json()
    assert paid["place"] == "money"
    assert {f["key"] for f in paid["facts"]} >= {"Amount", "Date", "Paper"}
    mail = api(s).get(f"/api/find/items/{world['mails'][0]}").json()
    assert mail["place"] == "mail" and mail["short"]
    assert api(s).get(f"/api/find/items/{world['subject']}").status_code == 404


# ── CHT-017, CHT-018 ───────────────────────────────────────────────────────
@pytest.mark.spec("CHT-017.a")
def test_a_question_answered(s: Searching) -> None:
    home = s.scope()
    s.scope("Business")
    model = s.rig.model(
        "local-a",
        answer("", ("search.find", {"text": "eneco"})),
        answer("You spent € 1.612,40 on energy so far this year."),
    )
    s.rig.add("local-a", "local")
    asked = api(s).post(
        "/api/find/ask", json={"question": "How much did I spend on energy this year?"}
    )
    assert asked.status_code == 200, asked.text
    got = asked.json()
    assert got["text"] == "You spent € 1.612,40 on energy so far this year."
    assert (got["state"], got["known"], got["area"]) == ("answered", True, home.id)
    conversation = s.instance.chat.view(int(got["id"]))
    assert conversation.conversation.user == "alex"
    assert conversation.scope == "Household"
    assert [m.role for m in conversation.messages] == ["user", "assistant"]
    assert conversation.messages[0].text == "How much did I spend on energy this year?"
    assert len(model.received) == 2


@pytest.mark.spec("CHT-018.a")
def test_sources_are_links(s: Searching) -> None:
    world = eneco(s)
    paper = world["papers"][0]
    s.rig.model(
        "local-a",
        answer("", ("search.find", {"text": "eneco november"})),
        answer("The November bill was € 142,10.", sources=[paper, 987654]),
    )
    s.rig.add("local-a", "local")
    got = (
        api(s).post("/api/find/ask", json={"question": "What was the November energy bill?"}).json()
    )
    assert got["sources"] == [
        {"place": "papers", "id": str(paper), "title": "Eneco, bill November"}
    ]
    again = api(s).get(f"/api/find/answers/{got['id']}").json()
    assert again["sources"] == got["sources"]


def test_an_answer_that_names_nothing_shows_nothing(s: Searching) -> None:
    eneco(s)
    s.rig.model("local-a", answer("I can't answer that from what I have.", known=False))
    s.rig.add("local-a", "local")
    got = (
        api(s).post("/api/find/ask", json={"question": "What is the water company called?"}).json()
    )
    assert (got["sources"], got["known"]) == ([], False)


# ── CHT-019 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("CHT-019.a")
def test_only_my_own(s: Searching) -> None:
    s.scope()
    s.rig.model("local-a", *(answer(f"Reply {n}") for n in range(3)))
    s.rig.add("local-a", "local")
    s.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    alex, sam = api(s), api(s, "sam")
    for client, question in (
        (alex, "first question here"),
        (sam, "sam asks this"),
        (alex, "second question here"),
    ):
        s.rig.claimed.clock.advance(minutes=1)  # type: ignore[attr-defined]
        assert client.post("/api/find/ask", json={"question": question}).status_code == 200
    asked = alex.get("/api/find/asked").json()
    assert [a["question"] for a in asked["asked"]] == [
        "second question here",
        "first question here",
    ]
    other = asked["asked"][0]["id"]
    assert sam.get(f"/api/find/answers/{other}").status_code == 404


# ── CHT-020 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("CHT-020.a")
def test_not_known_cases() -> None:
    cases = packaged_eval_set("chat.respond") or []
    unknown = [c for c in cases if c.expect.get("known") is False]
    assert len(unknown) >= 3
    from autodo.core.assistant.chat import CHAT_RESPOND

    assert "say so plainly" in CHAT_RESPOND.instructions
    assert CHAT_RESPOND.output_schema["properties"]["known"] == {"type": "boolean"}


@pytest.mark.spec("CHT-021.a")
def test_an_answer_outlives_the_request(s: Searching) -> None:
    eneco(s)
    local = s.rig.model(
        "local-a",
        answer("", ("search.find", {"text": "eneco"})),
        answer("Found 2 items"),
    )
    s.rig.add("local-a", "local")
    asked = api(s).post("/api/find/ask", json={"question": "What do I have from Eneco?"})
    assert asked.status_code == 200, asked.text
    again = api(s).get(f"/api/find/answers/{asked.json()['id']}").json()
    assert (again["state"], again["text"]) == ("answered", "Found 2 items")
    assert len(local.received) == 2
