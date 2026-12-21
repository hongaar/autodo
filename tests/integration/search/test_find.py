"""Find or ask: SRH-013 to SRH-016 and CHT-017 to CHT-025, through the Find service and its API.
Synthetic data only (constitution P2)."""

from __future__ import annotations

import json
import threading
import time
import warnings
from collections.abc import Callable, Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web.app import create_web_app
from autodo.chat import ChatService
from autodo.core.llm.evals import packaged_eval_set
from autodo.ports.llm import ModelAnswer, ModelRequest
from autodo.ports.mail import Triage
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
    """A client of the app's API, logged in as ``user``."""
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


def done(client: TestClient, got: dict[str, Any], wait_s: float = 10.0) -> dict[str, Any]:
    """The conversation once no answer in it runs any more (CHT-021)."""
    end = time.monotonic() + wait_s
    while any(t["state"] == "running" for t in got["turns"]):
        assert time.monotonic() < end, "the answer kept running"
        time.sleep(0.02)
        got = client.get(f"/api/find/answers/{got['id']}").json()
    return got


def ask(client: TestClient, question: str, **more: Any) -> dict[str, Any]:
    """Ask from Find and wait for the answer; the conversation."""
    asked = client.post("/api/find/ask", json={"question": question, **more})
    assert asked.status_code == 200, asked.text
    return done(client, asked.json())


def events(
    client: TestClient, conversation: str, after: int = 0
) -> list[tuple[str, dict[str, Any]]]:
    """The server-sent events of an answer, until its end."""
    found: list[tuple[str, dict[str, Any]]] = []
    url = f"/api/find/answers/{conversation}/events?after={after}"
    with client.stream("GET", url) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        kind = ""
        for line in response.iter_lines():
            if line.startswith("event: "):
                kind = line.removeprefix("event: ")
            elif line.startswith("data: "):
                found.append((kind, json.loads(line.removeprefix("data: "))))
                if kind == "end":
                    break
    return found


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
    mails = world["mails"]
    with s.instance.store.session() as session:
        gist = "Your energy bill for December is ready."
        stored = session.get_mail(mails[0])
        assert stored is not None
        done = Triage(mails[0], stored.connection_id, "done", True, False, False, True, gist=gist)
        session.add_triage(done, stored.imported_at)
        session.save_triage(done)
    mail = api(s).get(f"/api/find/items/{mails[0]}").json()
    assert (mail["place"], mail["short"]) == ("mail", gist)
    assert [f["key"] for f in mail["facts"]] == ["From", "Date"]
    unread = api(s).get(f"/api/find/items/{mails[1]}").json()
    assert unread["short"] is None
    assert api(s).get(f"/api/find/items/{world['subject']}").status_code == 404


@pytest.mark.spec("BRF-025.f")
def test_opened_in_place_with_its_question(s: Searching) -> None:
    payment = eneco(s)["payments"][0]
    scope = s.instance.scopes.item(payment).scope_id
    asked = s.instance.chat.raise_question(scope, "Home or business?", payment)
    card = f"question:{asked}"
    client = api(s)
    path = f"/api/find/items/{payment}"
    assert [c["id"] for c in client.get(path).json()["questions"]] == [card]

    gone = client.post(f"/api/today/cards/{card}/not-for-me", headers={"Origin": ORIGIN})
    assert gone.status_code == 200, gone.text
    assert client.get(path).json()["questions"] == []
    assert card not in [c["id"] for c in client.get("/api/today").json()["cards"]]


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
    got = ask(api(s), "How much did I spend on energy this year?")
    [turn] = got["turns"]
    assert turn["text"] == "You spent € 1.612,40 on energy so far this year."
    assert (turn["state"], turn["known"], got["area"]) == ("answered", True, home.id)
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
    client = api(s)
    got = ask(client, "What was the November energy bill?")
    assert got["turns"][0]["sources"] == [
        {"place": "papers", "id": str(paper), "title": "Eneco, bill November"}
    ]
    again = client.get(f"/api/find/answers/{got['id']}").json()
    assert again["turns"][0]["sources"] == got["turns"][0]["sources"]


def test_an_answer_that_names_nothing_shows_nothing(s: Searching) -> None:
    eneco(s)
    s.rig.model("local-a", answer("I can't answer that from what I have.", known=False))
    s.rig.add("local-a", "local")
    [turn] = ask(api(s), "What is the water company called?")["turns"]
    assert (turn["sources"], turn["known"]) == ([], False)


def test_an_answer_that_lands_while_it_is_read_keeps_what_it_knew(
    s: Searching, monkeypatch: pytest.MonkeyPatch
) -> None:
    eneco(s)
    gate = threading.Event()
    s.rig.model(
        "local-a", gated(answer("I can't answer that from what I have.", known=False), gate)
    )
    s.rig.add("local-a", "local")
    client = api(s)
    asked = client.post("/api/find/ask", json={"question": "What is the water company called?"})
    conversation_id = int(asked.json()["id"])
    reads = count()
    read = ChatService.conversation

    def reply_lands_during_the_second_read(self: ChatService, item_id: int) -> Any:
        found = read(self, item_id)
        if next(reads) == 1:
            gate.set()
            until(lambda: not self.runner.running(conversation_id))
        return found

    monkeypatch.setattr(ChatService, "conversation", reply_lands_during_the_second_read)
    got = client.get(f"/api/find/answers/{conversation_id}").json()
    [turn] = done(client, got)["turns"]
    assert (turn["state"], turn["known"]) == ("answered", False)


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
        ask(client, question)
    asked = alex.get("/api/find/asked").json()
    assert [a["question"] for a in asked["asked"]] == [
        "second question here",
        "first question here",
    ]
    other = asked["asked"][0]["id"]
    assert sam.get(f"/api/find/answers/{other}").status_code == 404


@pytest.mark.spec("CHT-019.b")
def test_show_all(s: Searching) -> None:
    s.scope()
    s.rig.model("local-a", *(answer(f"Reply {n}") for n in range(7)))
    s.rig.add("local-a", "local")
    alex = api(s)
    for n in range(7):
        s.rig.claimed.clock.advance(minutes=1)  # type: ignore[attr-defined]
        ask(alex, f"question number {n}")
    newest = [f"question number {n}" for n in reversed(range(7))]
    recent = alex.get("/api/find/asked").json()
    assert ([a["question"] for a in recent["asked"]], recent["more"]) == (newest[:5], 2)
    every = alex.get("/api/find/asked", params={"all": "true"}).json()
    assert ([a["question"] for a in every["asked"]], every["more"]) == (newest, 0)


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
    client = api(s)
    asked = client.post("/api/find/ask", json={"question": "What do I have from Eneco?"})
    assert asked.status_code == 200, asked.text
    again = done(client, asked.json())
    assert [(t["state"], t["text"]) for t in again["turns"]] == [("answered", "Found 2 items")]
    assert len(local.received) == 2


# ── CHT-021.b, CHT-022 to CHT-025: the answer as a chat ────────────────────
def gated(reply: dict[str, Any], gate: threading.Event) -> Callable[[ModelRequest], dict[str, Any]]:
    """An answer the fake model gives only once ``gate`` is set."""

    def wait(_request: ModelRequest) -> dict[str, Any]:
        assert gate.wait(10), "the test never let the model answer"
        return reply

    return wait


def run_of(s: Searching, conversation: str) -> Any:
    run = s.instance.chat.runner.get(int(conversation))
    assert run is not None
    return run


def until(check: Callable[[], bool], wait_s: float = 10.0) -> None:
    end = time.monotonic() + wait_s
    while not check():
        assert time.monotonic() < end, "it never happened"
        time.sleep(0.02)


@pytest.mark.spec("CHT-022.a", "CHT-022.b")
def test_steps_in_the_order_they_happen(s: Searching) -> None:
    eneco(s)
    s.rig.model("small-1", answer("", ("search.find", {"text": "eneco"})), answer("Found 2 items"))
    s.rig.add("small-1", "cloud")
    s.rig.hide("Noor Jansen")
    client = api(s)
    asked = client.post("/api/find/ask", json={"question": "What do I have from Eneco?"}).json()
    kinds = [
        (k, d) for k, d in events(client, asked["id"]) if k in ("hiding_names", "tool", "reply")
    ]
    assert [k for k, _d in kinds][:3] == ["hiding_names", "tool", "hiding_names"]
    assert kinds[-1][0] == "reply" and kinds[-1][1]["text"] == "Found 2 items"
    tool = kinds[1][1]
    assert (tool["tool"], tool["about"]) == ("search.find", "eneco")
    assert tool["summary"].endswith("found")
    again = client.get(f"/api/find/answers/{asked['id']}").json()
    [step] = again["turns"][0]["steps"]
    assert (step["tool"], step["about"], step["summary"]) == (
        "search.find",
        "eneco",
        tool["summary"],
    )
    assert any(a["id"] == asked["id"] for a in client.get("/api/find/asked").json()["asked"])


@pytest.mark.spec("CHT-021.b")
def test_coming_back_mid_answer(s: Searching) -> None:
    eneco(s)
    gate = threading.Event()
    s.rig.model(
        "local-a",
        answer("", ("search.find", {"text": "eneco"})),
        gated(answer("Found 2 items"), gate),
    )
    s.rig.add("local-a", "local")
    client = api(s)
    asked = client.post("/api/find/ask", json={"question": "What do I have from Eneco?"}).json()
    until(lambda: any(e.kind == "tool" for e in run_of(s, asked["id"]).events))
    assert client.get(f"/api/find/answers/{asked['id']}").json()["turns"][0]["state"] == "running"
    threading.Timer(0.2, gate.set).start()
    kinds = [k for k, _d in events(client, asked["id"])]
    assert kinds.index("tool") < kinds.index("reply") < kinds.index("end")


@pytest.mark.spec("CHT-023.a", "CHT-023.b")
def test_thinking_is_shown_but_not_kept(s: Searching) -> None:
    eneco(s)
    thinking = "The bills are in Papers."
    reply = json.dumps(answer("Found 2 items"))
    s.rig.model("local-a", ModelAnswer(reply, 10, 5, 5, b"", thinking=thinking))
    s.rig.add("local-a", "local")
    client = api(s)
    asked = client.post("/api/find/ask", json={"question": "What do I have from Eneco?"}).json()
    seen = events(client, asked["id"])
    kinds = [k for k, _d in seen]
    assert ("thinking", {"text": thinking}) in seen
    assert kinds.index("thinking") < kinds.index("reply")
    again = done(client, asked)
    assert thinking not in json.dumps(again)
    with s.instance.store.session() as session:
        messages = session.messages(int(asked["id"]))
        kept = session.get_conversation(int(asked["id"]))
    assert all(
        thinking not in m.text and thinking not in json.dumps(m.tool_events) for m in messages
    )
    assert kept is not None and thinking not in json.dumps(kept.answers)


@pytest.mark.spec("CHT-024.a")
def test_stopped_after_a_step(s: Searching, monkeypatch: pytest.MonkeyPatch) -> None:
    eneco(s)
    local = s.rig.model(
        "local-a", answer("", ("search.find", {"text": "eneco"})), answer("Found 2 items")
    )
    s.rig.add("local-a", "local")
    stepped, go_on = threading.Event(), threading.Event()
    run_tool = ChatService._run_tool  # pyright: ignore[reportPrivateUsage]

    def slow_tool(self: ChatService, *args: Any) -> dict[str, Any]:
        event = run_tool(self, *args)
        stepped.set()
        assert go_on.wait(10)
        return event

    monkeypatch.setattr(ChatService, "_run_tool", slow_tool)
    client = api(s)
    asked = client.post("/api/find/ask", json={"question": "What do I have from Eneco?"}).json()
    assert stepped.wait(10)
    assert client.post(f"/api/find/answers/{asked['id']}/stop").status_code == 200
    go_on.set()
    [turn] = done(client, asked)["turns"]
    assert (turn["state"], turn["text"], turn["sources"]) == ("stopped", "Stopped.", [])
    assert [st["tool"] for st in turn["steps"]] == ["search.find"]
    assert len(local.received) == 1


@pytest.mark.spec("CHT-024.b")
def test_not_someone_elses_answer(s: Searching) -> None:
    s.scope()
    gate = threading.Event()
    s.rig.model("local-a", gated(answer("Done"), gate))
    s.rig.add("local-a", "local")
    s.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    alex, sam = api(s), api(s, "sam")
    asked = alex.post("/api/find/ask", json={"question": "What is due this week?"}).json()
    assert sam.post(f"/api/find/answers/{asked['id']}/stop").status_code == 404
    gate.set()
    [turn] = done(alex, asked)["turns"]
    assert (turn["state"], turn["text"]) == ("answered", "Done")


@pytest.mark.spec("CHT-025.a")
def test_a_follow_up_carries_the_earlier_turns(s: Searching) -> None:
    s.scope()
    model = s.rig.model(
        "local-a",
        answer("You spent € 1.612,40 so far this year."),
        answer("In 2025 you spent € 1.648,90."),
    )
    s.rig.add("local-a", "local")
    client = api(s)
    first = ask(client, "How much did I spend on energy this year?")
    on = client.post(f"/api/find/answers/{first['id']}/ask", json={"question": "And last year?"})
    assert on.status_code == 200, on.text
    got = done(client, on.json())
    assert [(t["question"], t["text"]) for t in got["turns"]] == [
        ("How much did I spend on energy this year?", "You spent € 1.612,40 so far this year."),
        ("And last year?", "In 2025 you spent € 1.648,90."),
    ]
    sent = json.loads(model.received[-1].input_json)["messages"]
    assert [m["text"] for m in sent] == [
        "How much did I spend on energy this year?",
        "You spent € 1.612,40 so far this year.",
        "And last year?",
    ]
    asked = client.get("/api/find/asked").json()["asked"]
    assert [a["question"] for a in asked] == ["How much did I spend on energy this year?"]
