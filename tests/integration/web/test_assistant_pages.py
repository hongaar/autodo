"""The assistant's pages: tools, keys, autonomy, proposals, actions, subjects, chat, briefing.

AUT-001.a, AUT-003.a/b/c, SBJ-002.a, ACT-003.a/b/c/d (pages), ACT-004.a, ACT-006.a (page),
LNK-004.a, SBJ-007.a, MEM-006.e, BRF-001.a, CHT-002.a, CHT-004.a/b (stream), LLM-012.a (page),
MSC-004.b, CHT-008.d, CHT-009.b, CHT-010.a, CHT-014.c.
"""

from __future__ import annotations

import html
import json
import re
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text as text_sql

from autodo.adapters.llm.fake import FakeFactory
from autodo.instance import Instance
from autodo.ports.assistant import Graduation, State
from tests.fixtures.html import attr, one, select, text
from tests.fixtures.instance import claim
from tests.fixtures.scopes import assigned
from tests.fixtures.synthetic.assistant import EXAMPLE, REMOVED
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

LOCAL_URL = "http://host.containers.internal:11434/v1"
REASON = "The letter asks for a reply this week."


@pytest.fixture
def fakes() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def site(tmp_path: Path, fakes: FakeFactory) -> Iterator[Site]:
    claimed = claim(tmp_path / "state", llm_factory=fakes, modules=(EXAMPLE,))
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    made = _site(instance, claimed.clock, claimed.recovery_key)
    yield made
    instance.close()


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def local_model(site: Site, fakes: FakeFactory, *answers: Any) -> None:
    fakes.model("local-a", *answers)
    site.instance.llm.add_connection(
        "alex", "local-a", "openai_compatible", LOCAL_URL, "m", "local", "", "", ""
    )


def block(html: str, attr: str, value: str) -> str:
    """The first element with ``data-<attr>="value"``, as HTML."""
    found = select(html, f"[data-{attr}='{value}']")
    assert found, f"no {attr}={value}"
    return str(found[0])


def household(site: Site, name: str = "Household", parent: int | None = None) -> int:
    return site.instance.scopes.add_scope("alex", name, parent).id


def letter(site: Site, scope_id: int, title: str = "A synthetic letter") -> int:
    return site.instance.scopes.add_item("user:alex", scope_id, "document", title, "user")


def propose(site: Site, scope_id: int, item_id: int, tag: str = "urgent", **kw: Any) -> int:
    assistant = site.instance.assistant
    assistant.set_level("alex", scope_id, "example.tag", kw.pop("level", "suggest"))
    done = assistant.request(
        "example.tag", scope_id, {"item_id": item_id, "tag": tag}, REASON, **kw
    )
    assert done.action_id is not None
    return done.action_id


# ── tools and keys ──────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-001.a")
def test_registered_tools_are_listed(site: Site) -> None:
    page = site.logged_in().get("/tools").text
    search = text(block(page, "tool", "example.search"))
    tag = text(block(page, "tool", "example.tag"))
    assert search.startswith("Example search Only looks things up")
    assert "Tool example.search Kind read" in search and "Module example" in search
    assert "Changes only what autodo keeps · normally do it, i can undo · can be undone" in tag
    assert "Tool example.tag Kind act Effect internal Default level act_with_undo" in tag
    assert "Module example" in tag


@pytest.mark.spec("SBJ-002.a")
def test_keys_are_listed(site: Site) -> None:
    page = site.logged_in().get("/keys").text
    expiry = text(block(page, "key", "example.expiry"))
    plate = text(block(page, "key", "example.plate"))
    assert expiry == (
        "example.expiry Example expires a date · private: no · identifies: no"
        " · hidden from cloud AI: no · deadline: 30 days ahead · from Example"
    )
    assert plate == (
        "example.plate a text · private: no · identifies: yes · hidden from cloud AI: yes"
        " · deadline: \N{EN DASH} · from Example"
    )


# ── autonomy on the area's settings (AUT-003) ───────────────────────────────
def level_row(client: TestClient, scope_id: int, tool: str) -> str:
    return text(block(client.get(f"/scopes/{scope_id}/settings").text, "tool", tool))


@pytest.mark.spec("AUT-003.a")
def test_a_child_inherits(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    garden = household(site, "Garden", home)
    post(client, f"/scopes/{home}/autonomy", tool="example.tag", level="suggest")
    row = level_row(client, garden, "example.tag")
    assert "Now: Ask me first Same as Household" in row


@pytest.mark.spec("AUT-003.b")
def test_a_child_overrides_and_clears(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    garden = household(site, "Garden", home)
    post(client, f"/scopes/{home}/autonomy", tool="example.tag", level="suggest")
    response = post(client, f"/scopes/{garden}/autonomy", tool="example.tag", level="off")
    assert response.status_code == 303
    assert "Now: Never Changed here" in level_row(client, garden, "example.tag")
    post(client, f"/scopes/{garden}/autonomy", tool="example.tag", level="")
    assert "Now: Ask me first Same as Household" in level_row(client, garden, "example.tag")
    audit = client.get("/audit").text
    assert "alex set example.tag in Garden from inherited to off" in audit
    assert "alex set example.tag in Garden from off to inherit" in audit


@pytest.mark.spec("AUT-003.c")
def test_irreversible_tools_stay_at_suggest(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    for value in ("act_with_undo", "act"):
        response = post(client, f"/scopes/{home}/autonomy", tool="example.send", level=value)
        assert response.status_code == 400
        assert "this tool needs an approval for each action" in response.text
        assert "Now: Ask me first The default" in level_row(client, home, "example.send")


# ── proposals (ACT-003) ─────────────────────────────────────────────────────
def tag_of(site: Site, item_id: int) -> str | None:
    with site.instance.store.session() as session:
        return session.get_setting(f"example.tag:{item_id}")


@pytest.mark.spec("ACT-003.a")
def test_approving_from_the_queue(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    item_id = letter(site, home)
    action_id = propose(site, home, item_id)
    page = client.get("/proposals").text
    shown = text(block(page, "action", str(action_id)))
    assert "Household" in shown and REASON in shown
    response = post(client, f"/actions/{action_id}/approve", back_to="/proposals")
    assert response.status_code == 303
    assert tag_of(site, item_id) == "urgent"
    found = site.instance.assistant.action(action_id)
    assert (found.state, found.decided_by) == (State.APPLIED, "user:alex")
    assert f'data-action="{action_id}"' not in client.get("/proposals").text


@pytest.mark.spec("ACT-003.b")
def test_editing_before_approving(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    item_id = letter(site, home)
    action_id = propose(site, home, item_id)
    edited = json.dumps({"item_id": item_id, "tag": "later"})
    post(client, f"/actions/{action_id}/approve", inputs=edited)
    assert tag_of(site, item_id) == "later"
    page = text(html.unescape(client.get(f"/actions/{action_id}").text))
    assert "Done changed before approval" in page
    assert '"tag": "later"' in page and '"tag": "urgent"' in page


@pytest.mark.spec("ACT-003.c")
def test_rejecting_with_a_note(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    item_id = letter(site, home)
    action_id = propose(site, home, item_id)
    post(client, f"/actions/{action_id}/reject", note="not this one", back_to="/proposals")
    assert tag_of(site, item_id) is None
    found = site.instance.assistant.action(action_id)
    assert (found.state, found.note) == (State.REJECTED, "not this one")
    assert "not this one" in client.get(f"/actions/{action_id}").text


@pytest.mark.spec("ACT-003.d")
def test_a_stale_proposal_offers_only_rejection(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    item_id = letter(site, home)
    action_id = propose(site, home, item_id)
    REMOVED[item_id] = "its item was removed"
    try:
        response = post(client, f"/actions/{action_id}/approve")
        assert response.status_code == 400
        assert "this proposal is stale: its item was removed" in response.text
        assert f'action="/actions/{action_id}/approve"' not in response.text
        assert f'action="/actions/{action_id}/reject"' in response.text
        queue = block(client.get("/proposals").text, "action", str(action_id))
        assert "/approve" not in queue and "/reject" in queue
        assert site.instance.assistant.action(action_id).state is State.STALE
        assert tag_of(site, item_id) is None
    finally:
        REMOVED.pop(item_id, None)


# ── one action and the log (ACT-004, ACT-006) ───────────────────────────────
@pytest.mark.spec("ACT-004.a")
def test_why_an_action_was_taken(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    home = household(site)
    local_model(site, fakes, assigned(home))
    placed = site.instance.scopes.assign("user:alex", "document", "A letter", "A letter", home)
    assert placed.call_id
    action_id = propose(
        site, home, placed.id, level="act", call_ids=(placed.call_id,), context_items=(placed.id,)
    )
    page = html.unescape(client.get(f"/actions/{action_id}").text)
    assert REASON in page
    assert '"tag": "urgent"' in page
    assert f'href="/items/{placed.id}"' in page
    call = text(block(page, "workload", "scope.assign"))
    assert "scope.assign local-a" in call


@pytest.mark.spec("ACT-006.a")
def test_filtering_the_log(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    bv = household(site, "Example BV")
    assistant = site.instance.assistant
    undone: list[int] = []
    for scope_id in (home, bv):
        item_id = letter(site, scope_id)
        propose(site, scope_id, item_id, "proposed")
        applied = propose(site, scope_id, item_id, "kept", level="act_with_undo")
        gone = propose(site, scope_id, item_id, "gone", level="act_with_undo")
        assistant.undo("alex", gone)
        if scope_id == home:
            undone.append(gone)
        assert applied
    page = client.get(f"/actions?scope={home}&state=undone").text
    rows = [
        (attr(r, "data-action"), attr(r, "data-state"), attr(r, "data-scope"))
        for r in select(page, "[data-action]")
    ]
    assert rows == [(str(undone[0]), "undone", "Household")]
    assert "Household" in text(one(page, "[data-action]"))


# ── items and subjects (LNK-004, SBJ-007, MEM-006.e) ────────────────────────
@pytest.mark.spec("LNK-004.a")
def test_both_directions_are_shown(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    subjects = site.instance.subjects
    jan = subjects.create("user:alex", home, "Jan Jansen", "person")
    assert jan
    fact = site.instance.scopes.add_fact("alex", home, "Jan prefers mail")
    subjects.link("user:alex", fact, jan, "about")
    fact_page = text(client.get(f"/items/{fact}").text)
    assert "About Jan Jansen Household" in fact_page
    subject_page = client.get(f"/subjects/{jan}").text
    incoming = text(block(subject_page, "type", "about"))
    assert "Jan prefers mail" in incoming


@pytest.mark.spec("SBJ-007.a")
def test_a_subjects_page(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    subjects = site.instance.subjects
    car = subjects.create(
        "user:alex", home, "Family car", "car", [{"key": "example.expiry", "value": "2027-03-01"}]
    )
    jan = subjects.create("user:alex", home, "Jan Jansen", "person")
    assert car and jan
    subjects.link("user:alex", jan, car, "owns")
    document = letter(site, home, "Insurance policy")
    subjects.link("user:alex", document, car, "about")
    page = client.get(f"/subjects/{car}").text
    head = text(block(page, "subject", str(car)))
    assert "What is it? car" in head and "Area Household" in head
    assert "2027-03-01" in text(block(page, "key", "example.expiry"))
    assert "Jan Jansen" in text(block(page, "type", "owns"))
    assert "Owns this" in text(page)
    assert "Insurance policy" in text(block(page, "type", "about"))
    listing = client.get("/subjects").text
    assert "car" in text(block(listing, "subject", "Family car"))


@pytest.mark.spec("MEM-006.e")
def test_facts_grouped_by_subject(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    site.instance.scopes.add_fact("alex", home, "Bin day is Tuesday")
    car = site.instance.subjects.create("user:alex", home, "Family car", "car")
    assert car
    site.instance.subjects.add_fact("alex", car, "Winter tyres in the shed")
    page = client.get(f"/scopes/{home}/memory").text
    facts = text(one(page, "[data-testid=scope-facts]"))
    assert "Bin day is Tuesday" in facts and "Winter tyres" not in facts
    group = text(block(page, "subject", "Family car"))
    assert "Winter tyres in the shed" in group


# ── the briefing (BRF-001) ──────────────────────────────────────────────────
@pytest.mark.spec("BRF-001.a")
def test_an_empty_briefing(site: Site) -> None:
    client = site.logged_in()
    page = client.get("/").text
    quiet = one(page, "[data-testid=quiet]")
    assert [attr(s, "data-section") for s in select(quiet, "[data-testid=nothing]")] == [
        "waiting",
        "since",
        "deadlines",
        "behind",
    ]
    four = {"waiting", "since", "deadlines", "behind"}
    shown = [s.name for s in select(page, "[data-section]") if attr(s, "data-section") in four]
    assert shown == ["span"] * 4
    # The links the home page had stay one click away: in the header, the sidebar and Settings.
    assert 'href="/settings"' in page
    settings = client.get("/settings").text
    for link in ("/health", "/users", "/audit"):
        assert f'href="{link}"' in settings


# ── chat (CHT-002.a, CHT-004.a/b) ───────────────────────────────────────────
@pytest.mark.spec("CHT-002.a")
def test_chat_respond_is_declared(site: Site) -> None:
    page = site.logged_in().get("/workloads").text
    section = block(page, "workload", "chat.respond")
    details = text(section)
    assert "Mode local_first" in details
    assert "Redaction profile identifiers_and_entities" in details
    assert "Uses tools yes" in details
    assert one(section, "[name=use_defaults]").has_attr("checked")


def stream(client: TestClient, scope_id: int, message: str) -> list[tuple[str, dict[str, Any]]]:
    sent = client.post(
        "/chat/messages",
        data={"text": message, "scope_id": str(scope_id)},
        headers={"Origin": ORIGIN, "Accept": "application/json"},
    )
    assert sent.status_code == 200, sent.text
    response = client.get(sent.json()["stream"])
    assert response.headers["content-type"].startswith("text/event-stream")
    events = re.findall(r"event: (\w+)\ndata: (.*)\n\n", response.text)
    return [(kind, json.loads(data)) for kind, data in events]


def chat_answer(reply: str, *calls: tuple[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "reply": reply,
        "tool_calls": [{"tool": t, "input": i} for t, i in calls],
        "confidence": 0.9,
    }


@pytest.mark.spec("CHT-004.a")
def test_events_in_order(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    home = household(site)
    local_model(
        site,
        fakes,
        chat_answer("", ("example.search", {"text": "invoice"})),
        chat_answer("Found 2 items"),
    )
    events = stream(client, home, "Any invoices?")
    assert [k for k, _ in events] == ["model", "tool", "model", "reply", "end"]
    assert events[1][1]["tool"] == "example.search"
    assert events[3][1]["text"] == "Found 2 items"
    assert events[3][1]["html"] == "<p>Found 2 items</p>"


@pytest.mark.spec("CHT-004.b")
def test_a_waiting_answer_in_the_stream(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    events = stream(client, home, "Hello?")
    assert [k for k, _ in events] == ["waiting", "end"]
    assert events[0][1]["reason"]
    [view] = site.instance.chat.conversations("alex")
    page = client.get(f"/conversations/{view.conversation.item_id}").text
    assert "Hello?" in page and "Send again" in page


# ── the workloads page and the scoreboard (LLM-012.a, MSC-004.b) ────────────
@pytest.mark.spec("LLM-012.a")
def test_the_pause_is_shown(site: Site) -> None:
    client = site.logged_in()
    with site.instance.store.session() as session:
        session.set_graduation(Graduation("chat.respond", True, 50, 900, True, 920), site.clock())
    page = client.get("/workloads").text
    section = block(page, "workload", "chat.respond")
    assert "paused: the local AI agreed with you 92% of the last 50 times" in text(section)


@pytest.mark.spec("MSC-004.b")
def test_agreement_is_shown(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    home = household(site)
    local_model(site, fakes, assigned(home))
    calls: list[str] = []
    for i in range(4):
        placed = site.instance.scopes.assign("user:alex", "document", f"Letter {i}", "x", home)
        assert placed.call_id
        calls.append(placed.call_id)
    with site.instance.store.session() as session:
        for i, call_id in enumerate(calls):
            session.set_feedback(call_id, "alex", "agree" if i else "disagree", site.clock())
    page = client.get("/scores").text
    row = block(page, "workload", "scope.assign")
    assert text(one(row, "[data-measure=agreement]")) == "75% (4)"


# ── the chat side panel (CHT-008.d, CHT-009.b, CHT-010.a, CHT-014.c) ────────
@pytest.mark.spec("CHT-010.a")
def test_an_answer_outlives_its_stream(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    home = household(site)
    release = threading.Event()

    def later(_request: Any) -> dict[str, Any]:
        assert release.wait(10)
        return chat_answer("Found 2 items")

    local_model(site, fakes, chat_answer("", ("example.search", {"text": "invoice"})), later)
    sent = client.post(
        "/chat/messages",
        data={"text": "Any invoices?", "scope_id": str(home)},
        headers={"Origin": ORIGIN, "Accept": "application/json"},
    ).json()
    last = ""
    with client.stream("GET", sent["stream"]) as first:
        for line in first.iter_lines():
            if line.startswith("id: "):
                last = line[4:]
            if line == "event: tool":
                # The answer goes on only after this stream has closed.
                threading.Timer(0.2, release.set).start()
                break
    second = client.get(sent["stream"], headers={"Last-Event-ID": last})
    kinds = re.findall(r"event: (\w+)", second.text)
    assert "tool" not in kinds
    assert kinds[-2:] == ["reply", "end"]
    assert "Found 2 items" in second.text
    assert len(fakes.models["local-a"].received) == 2


@pytest.mark.spec("CHT-009.b")
def test_history_and_search(site: Site) -> None:
    client = site.logged_in()
    home = household(site)
    chat = site.instance.chat
    old = chat.start("alex", home, "School trip costs")
    chat.start("alex", home, "Insurance renewal")
    chat.start("sam", home, "Example quote")
    with site.instance.store.session() as session:
        session.c.execute(
            text_sql("UPDATE item SET created_at = '2020-01-01T00:00:00+00:00' WHERE id = :i"),
            {"i": old},
        )
    page = client.get("/chat/history").text
    groups = [text(g) for g in select(page, "[data-chat-group]")]
    assert groups == ["Today", "Earlier"]
    titles = [text(a) for a in select(page, "[data-history] a")]
    assert titles == ["Insurance renewal Household", "School trip costs Household"]
    assert "Example quote" not in page
    found = client.get("/chat/history", params={"q": "trip"}).text
    assert [text(a) for a in select(found, "[data-history] a")] == ["School trip costs Household"]


@pytest.mark.spec("CHT-014.c")
def test_suggestions_offer_the_interview(site: Site) -> None:
    client = site.logged_in()
    bv = household(site, "Example BV")
    page = client.get("/chat/panel", params={"scope": str(bv)}).text
    suggested = [text(b) for b in select(page, "[data-chat-suggest]")]
    assert "What needs my attention?" in suggested
    form = one(page, "form[data-chat-open-form]")
    assert attr(form, "action") == f"/scopes/{bv}/onboarding"
    assert text(form) == "Start the onboarding interview"
    started = post(client, f"/scopes/{bv}/onboarding")
    assert started.status_code == 303
    conversation = int(started.headers["location"].rsplit("/", 1)[1])
    assert site.instance.chat.conversation(conversation).scope_id == bv
    site.instance.scopes.set_charter("alex", bv, "A one-person BV")
    later = client.get("/chat/panel", params={"scope": str(bv)}).text
    assert select(later, "form[data-chat-open-form]") == []


@pytest.mark.spec("CHT-008.d")
def test_without_javascript_the_chat_button_leads_to_a_form(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    home = household(site)
    local_model(site, fakes, chat_answer("Hello there"))
    page = client.get("/").text
    button = one(page, "[data-testid=chat-button]")
    target = attr(button, "href")
    assert target.startswith("/conversations")
    form = one(client.get(target.split("#")[0]).text, "[data-testid=new-chat-form]")
    assert one(form, "select[name=scope_id]") and one(form, "textarea[name=text]")
    sent = post(client, "/chat/messages", scope_id=str(home), text="Hello")
    assert sent.status_code == 303
    assert "Hello there" in client.get(sent.headers["location"]).text
