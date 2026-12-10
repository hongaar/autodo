"""Mail, history and conversations in search (SRH-006.c, SRH-010, SRH-011, SRH-020).

Synthetic data only (constitution P2).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.ports.scopes import Outcome
from tests.fixtures.search import Searching, searching
from tests.fixtures.site import PASSWORD
from tests.integration.search.test_search_page_and_tool import answer, find

PLUMBER = "Example Plumbing <plumber@example.com>"


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Searching]:
    with searching(tmp_path) as found:
        yield found


# ── SRH-020 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-020.a")
def test_text_of_a_mail_is_found(s: Searching) -> None:
    home = s.scope()
    mail = s.mail(
        home.id, "Your appointment", "Hello,\n\nWe come for the boiler service.\n", sender=PLUMBER
    )
    for word in ("boiler", "plumber"):
        (hit,) = s.search(word).hits
        assert (hit.item_id, hit.kind.value, hit.title, hit.scope) == (
            mail,
            "mail",
            "Your appointment",
            "Household",
        ), word
        assert hit.on_date is not None


@pytest.mark.spec("SRH-020.b")
def test_an_episode_is_found(s: Searching) -> None:
    office = s.scope("Example BV")
    invoice = s.document(office.id, "Example invoice")
    episode = s.episode(
        office.id,
        "moved the document to Example BV",
        "Office supplies belong to the business",
        Outcome.CORRECTED,
        invoice,
    )
    (hit,) = s.search("office supplies").hits
    assert (hit.kind.value, hit.scope) == ("episode", "Example BV")
    assert hit.on_date is not None
    assert hit.item_id == -episode


@pytest.mark.spec("SRH-020.c")
def test_a_conversation_is_found(s: Searching) -> None:
    home = s.scope()
    lease = s.conversation("alex", home.id, "Lease questions", "The notice period is three months")
    (hit,) = s.search("notice period", user="alex").hits
    assert (hit.item_id, hit.kind.value, hit.title, hit.scope) == (
        lease,
        "conversation",
        "Lease questions",
        "Household",
    )


# ── SRH-006.c ──────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-006.c")
def test_chat_finds_a_mail(s: Searching) -> None:
    home = s.scope()
    body = "We come for the boiler service.\n" + "Details follow. " * 320 + "TAILMARKER\n"
    assert len(body) >= 5000
    mail = s.mail(home.id, "Your appointment", body, sender=PLUMBER)
    model = s.rig.model(
        "local-a", answer("", ("search.find", {"text": "boiler"})), answer("Found it")
    )
    s.rig.add("local-a", "local")
    chat = s.instance.chat
    conversation = chat.send("alex", home.id, None, "When does the plumber come?")
    events = list(chat.respond("alex", conversation))
    shown = json.dumps(json.loads(model.received[-1].input_json))
    assert f'"id": {mail}' in shown
    assert "Your appointment" in shown
    assert "plumber@example.com" in shown
    assert "Household" in shown
    assert "TAILMARKER" not in shown
    assert shown.count("Details follow.") * len("Details follow. ") <= 200
    assert [e.data.get("text") for e in events if e.kind == "reply"] == ["Found it"]


# ── SRH-010 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-010.a")
def test_another_users_conversation_is_not_found(s: Searching) -> None:
    home = s.scope()
    s.instance.add_user("alex", "alice", PASSWORD, PASSWORD)
    s.instance.add_user("alex", "bob", PASSWORD, PASSWORD)
    s.conversation("alice", home.id, "Lease questions")
    s.conversation("bob", home.id, "Lease renewal")
    found = s.search("lease", actor="user:alice", user="alice")
    assert [h.title for h in found.hits] == ["Lease questions"]
    assert found.kinds.get("conversation") == 1
    assert s.titles("lease") == []


@pytest.mark.spec("SRH-010.b")
def test_the_current_conversation_is_left_out(s: Searching) -> None:
    home = s.scope()
    earlier = s.conversation("alex", home.id, "Lease questions")
    model = s.rig.model("local-a", answer("", ("search.find", {"text": "lease"})), answer("Done"))
    s.rig.add("local-a", "local")
    chat = s.instance.chat
    current = chat.send("alex", home.id, None, "What about the lease?")
    list(chat.respond("alex", current))
    request: dict[str, Any] = json.loads(model.received[-1].input_json)
    shown = json.dumps(request)
    assert f'"id": {earlier}' in shown
    assert f'"id": {current}' not in shown
    # a call outside a chat has no user, so it finds no conversation
    assert find(s, home.id, text="lease")["results"] == []


# ── SRH-011 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-011.a")
def test_what_a_mail_puts_in_the_index_and_the_vector(s: Searching) -> None:
    from tests.integration.search.test_search_meaning import embedder, run_embed

    home = s.scope()
    model = embedder(s)
    words = " ".join(f"word{n:04d}" for n in range(560))
    assert len(words) >= 5000
    html = f'<html><body><p>{words}</p><img src="https://tracker.example.com/p.gif"></body></html>'
    mail = s.mail(
        home.id,
        "Your synthetic invoice",
        None,
        sender=PLUMBER,
        html=html,
        attachments=(("invoice-2027-001.pdf", "application/pdf", b"%PDF-1.4 ATTACHMENTWORD"),),
    )
    assert [h.item_id for h in s.search("invoice-2027-001").hits] == [mail]
    assert s.search("ATTACHMENTWORD").hits == ()
    assert s.search("tracker").hits == ()
    run_embed(s)
    (sent,) = [t for t in model.embedded_texts() if "Your synthetic invoice" in t]
    assert "plumber@example.com" in sent
    assert "word0000" in sent
    start = sent.index("word0000")
    assert sent[start:] == words[:2000].strip()
    assert (
        not any(tag in sent for tag in ("<p>", "<img", "</p>", "<html")) and "tracker" not in sent
    )
