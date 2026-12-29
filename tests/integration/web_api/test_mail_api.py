"""The Mail screen's API (redesign-mail): the gist, three folders, a mail opened, put away.

MTR-020.a/b, MTR-021.a/b/c, MTR-022.a/b, MTR-023.a/b, MTR-026.a/b/c, MTR-030.a/b,
MTR-033.a/b/c, MTR-042.a, MTR-045.a/b, BRF-019.a.
Synthetic only: example.com senders.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.assistant.links import CONFIRMED
from autodo.core.todos.rules import FOLLOWS_UP
from autodo.ports.todos import TodoState
from tests.fixtures.followups import invoice_pdf
from tests.fixtures.sheet_events import follow_up
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web_api.conftest import app_client, fake_build, log_in

LETTER = "Weekly letter, group 5"
GIST = "The museum trip is on 17 December, and Friday is a short day."
RENEWAL = "Renewal 2027"
PDF = "application/pdf"


@dataclass
class Mail:
    t: Triaged
    client: TestClient

    def list(self, folder: str, area: int | None = None) -> dict[str, Any]:
        query = f"?folder={folder}" + ("" if area is None else f"&area={area}")
        answer = self.client.get(f"/api/mail{query}")
        assert answer.status_code == 200, answer.text
        return answer.json()

    def subjects(self, folder: str, area: int | None = None) -> list[str]:
        return [self.subject(r["id"]) for r in self.list(folder, area)["rows"]]

    def subject(self, mail_id: str) -> str:
        return self.t.instance.mail.shelved(int(mail_id)).mail.subject

    def id(self, subject: str) -> str:
        return str(self.t.mail(subject).item_id)

    def post(self, path: str) -> Any:
        return self.client.post(path, headers={"Origin": ORIGIN})


@pytest.fixture
def m(tmp_path: Path) -> Iterator[Mail]:
    with triaged(tmp_path) as t:
        site = make_site(t.instance, t.rig.claimed.clock)
        client = log_in(site, app_client(site, fake_build(tmp_path / "built")))
        t.add(tidy=False)
        yield Mail(t, client)


def _now(m: Mail):
    return m.t.instance.clock()


# ── MTR-020 a mail in one line ─────────────────────────────────────────────
@pytest.mark.spec("MTR-020.a")
def test_the_gist_is_kept(m: Mail) -> None:
    m.t.gists[LETTER] = GIST
    m.t.deliver(LETTER)
    m.t.sweep()
    found = m.t.instance.mail.view(m.t.mail(LETTER).item_id).triage
    assert found is not None and found.gist == GIST
    (row,) = m.list("for_reading")["rows"]
    assert row["summary"] == GIST


@pytest.mark.spec("MTR-020.b")
def test_no_gist_the_subject(m: Mail) -> None:
    m.t.deliver("Your bill for November")
    m.t.sweep()
    (row,) = m.list("for_reading")["rows"]
    assert row["summary"] == "Your bill for November"


# ── MTR-021 three folders ──────────────────────────────────────────────────
@pytest.mark.spec("MTR-021.a")
def test_each_mail_in_its_folder(m: Mail) -> None:
    t = m.t
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign")
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    t.decisions["Contract"] = ("document", 0.9, "a contract")
    t.decisions["Call back"] = ("action", 0.9, "asks for a call")
    t.todos["Call back"] = ([("Call the garage", "")], 0.9)
    t.decisions["Sale"] = ("noise", 0.9, "a promotion")
    for subject in (RENEWAL, LETTER, "Contract", "Call back"):
        t.deliver(subject)
    t.deliver("Sale", internal_date=_now(m))
    t.sweep()
    assert m.post(f"/api/mail/{m.id('Contract')}/put-away").status_code == 200
    (todo,) = t.instance.todos.following(t.mail("Call back").item_id)
    t.instance.todos.set_state("alex", todo.item_id, TodoState.DONE)
    assert m.subjects("needs_you") == [RENEWAL]
    assert m.subjects("for_reading") == [LETTER]
    assert sorted(m.subjects("put_away")) == ["Call back", "Contract"]
    listed = m.list("needs_you")
    assert listed["counts"] == {"needs_you": 1, "for_reading": 1, "waiting": 0, "put_away": 2}
    assert listed["noise"] == 1
    assert listed["rows"][0]["on_today"] is True


def _todo_for(m: Mail, subject: str, title: str) -> int:
    instance, mail = m.t.instance, m.t.mail(subject)
    todo = instance.todos.add("alex", mail.scope_id, title)
    with instance.store.session() as session:
        at = instance.attribution("alex")
        session.add_link(todo, mail.item_id, FOLLOWS_UP, 1000, CONFIRMED, at)
    return todo


@pytest.mark.spec("MTR-021.c")
def test_put_away_once_its_todos_are_done(m: Mail) -> None:
    t, todos = m.t, m.t.instance.todos
    for subject in (LETTER, "Contract"):
        t.deliver(subject)
    t.sweep()
    first = _todo_for(m, LETTER, "Sign the form")
    second = _todo_for(m, LETTER, "Pack a lunch")
    unwanted = _todo_for(m, "Contract", "Read the contract")
    assert sorted(m.subjects("needs_you")) == ["Contract", LETTER]
    before = len(t.server.commands)

    todos.set_state("alex", first, TodoState.DONE)
    assert LETTER in m.subjects("needs_you")
    todos.set_state("alex", second, TodoState.DONE)
    assert m.subjects("put_away") == [LETTER]
    todos.set_state("alex", second, TodoState.OPEN)
    assert LETTER in m.subjects("needs_you")

    todos.set_state("alex", unwanted, TodoState.DISMISSED)
    assert m.subjects("for_reading") == ["Contract"]
    assert len(t.server.commands) == before


@pytest.mark.spec("MTR-021.b")
def test_narrowed_to_an_area(m: Mail) -> None:
    t = m.t
    t.places["For the business"] = t.bv
    t.deliver("For the household")
    t.deliver("For the business")
    t.sweep()
    assert m.subjects("for_reading", t.bv) == ["For the business"]
    listed = m.list("for_reading", t.bv)
    assert listed["counts"] == {"needs_you": 0, "for_reading": 1, "waiting": 0, "put_away": 0}
    assert listed["rows"][0]["area"] == t.bv


# ── MTR-022 a mail, opened ─────────────────────────────────────────────────
@pytest.mark.spec("MTR-022.a", "MIN-008.a")
def test_opened_with_a_card_and_a_paper(m: Mail) -> None:
    t = m.t
    t.level("archive.file", "act_with_undo")
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign the renewal")
    t.gists[RENEWAL] = "The daycare contract for 2027 is ready to sign."
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    t.fields["Renewal-2027.pdf"] = {"type": "contract", "title": "Renewal 2027"}
    t.deliver(
        RENEWAL,
        sender="De Kleine Beer <info@example.com>",
        text="Please sign the contract before 11 December.\n",
        html="<p>Please <b>sign</b></p>",
        attachments=(("Renewal-2027.pdf", PDF, invoice_pdf()),),
    )
    t.sweep()
    answer = m.client.get(f"/api/mail/{m.id(RENEWAL)}")
    assert answer.status_code == 200, answer.text
    found = answer.json()
    assert found["in_short"] == "The daycare contract for 2027 is ready to sign."
    (todo,) = t.instance.todos.following(t.mail(RENEWAL).item_id)
    assert [(c["id"], c["title"]) for c in found["todos"]] == [
        (f"todo:{todo.item_id}", "Sign the daycare renewal")
    ]
    assert found["asks_kind"] is False
    assert found["folder"] == "needs_you" and found["can_put_away"] is False
    assert found["body"] == [
        {"kind": "paragraph", "runs": [{"text": "Please sign", "href": None}], "label": ""}
    ]
    (attachment,) = found["attachments"]
    (paper,) = t.instance.archive.documents_from(t.mail(RENEWAL).item_id)
    assert attachment == {"name": "Renewal-2027.pdf", "paper": str(paper.item_id)}
    assert found["where"]["where"].startswith("Household")
    assert found["where"]["why"] == "asks to sign the renewal"
    assert (found["address"], found["subject"]) == ("info@example.com", "Re: Renewal 2027")
    assert found["row"]["sender"] == "De Kleine Beer"


# ── BRF-019 the mail inside its todo, MTR-030 a mail's todos and question ────
THREE = "Dear parents,\n\nThe contract for 2027 is ready.\n\nPlease sign it before 11 December.\n"


@pytest.mark.spec("BRF-019.a")
def test_a_todo_shows_the_mail_it_came_from(m: Mail) -> None:
    t = m.t
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign the renewal")
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    t.deliver(RENEWAL, sender="De Kleine Beer <info@example.com>", text=THREE)
    t.sweep()
    (todo,) = t.instance.todos.following(t.mail(RENEWAL).item_id)
    answer = m.client.get(f"/api/today/cards/todo:{todo.item_id}")
    assert answer.status_code == 200, answer.text
    found = answer.json()
    mail = found["mail"]
    assert (mail["id"], mail["sender"], mail["address"], mail["subject"]) == (
        m.id(RENEWAL),
        "De Kleine Beer",
        "info@example.com",
        RENEWAL,
    )
    assert [b["runs"][0]["text"] for b in mail["body"]] == [
        "Dear parents,",
        "The contract for 2027 is ready.",
        "Please sign it before 11 December.",
    ]
    assert all(s["place"] != "mail" for s in found["sources"])


@pytest.mark.spec("MTR-030.a")
def test_a_mails_todos_done_on_the_mail(m: Mail) -> None:
    t = m.t
    subject = "Question about invoice 2026-031"
    t.decisions[subject] = ("action", 0.9, "asks two things")
    t.todos[subject] = ([("Split the November hours", ""), ("Answer Studio Vos", "")], 0.9)
    t.deliver(subject, sender="Studio Vos <sam@example.com>")
    t.sweep()
    found = m.client.get(f"/api/mail/{m.id(subject)}").json()
    assert sorted(c["title"] for c in found["todos"]) == [
        "Answer Studio Vos",
        "Split the November hours",
    ]
    for card in found["todos"]:
        assert m.post(f"/api/today/cards/{card['id']}/done").status_code == 200
    todos = t.instance.todos.following(t.mail(subject).item_id)
    assert {x.state for x in todos} == {TodoState.DONE}
    assert m.client.get(f"/api/mail/{m.id(subject)}").json()["todos"] == []


# ── MTR-045 a todo that is not on Today yet ──────────────────────────────────
TYRES = "Your tyres are stored with us"


def _later_todo(m: Mail, due: str = "") -> tuple[str, dict[str, Any]]:
    t = m.t
    t.decisions[TYRES] = ("action", 0.9, "asks to book the swap")
    t.todos[TYRES] = ([("Book the swap to summer tyres", due)], 0.9)
    t.deliver(TYRES, sender="Bandenservice Oost <info@example.com>")
    t.sweep()
    (todo,) = t.instance.todos.following(t.mail(TYRES).item_id)
    return f"todo:{todo.item_id}", {"id": todo.item_id, "title": todo.title}


@pytest.mark.spec("MTR-045.a")
def test_a_todo_that_comes_up_later(m: Mail) -> None:
    today = _now(m).date()
    card, todo = _later_todo(m, (today + timedelta(days=37)).isoformat())
    m.t.instance.todos.edit(
        "alex", todo["id"], todo["title"], (today + timedelta(days=37)).isoformat(), lead=7
    )
    comes = (today + timedelta(days=30)).isoformat()
    (row,) = [r for r in m.list("needs_you")["rows"] if r["id"] == m.id(TYRES)]
    assert (row["on_today"], row["on_today_from"]) == (False, comes)
    assert card not in [c["id"] for c in m.client.get("/api/today").json()["cards"]]
    found = m.client.get(f"/api/mail/{m.id(TYRES)}").json()
    assert [(c["id"], c["later"]) for c in found["todos"]] == [(card, comes)]
    assert m.post(f"/api/today/cards/{card}/done").status_code == 200
    (done,) = m.t.instance.todos.following(m.t.mail(TYRES).item_id)
    assert done.state is TodoState.DONE


@pytest.mark.spec("MTR-045.b")
def test_a_todo_put_off(m: Mail) -> None:
    card, _ = _later_todo(m)
    (row,) = [r for r in m.list("needs_you")["rows"] if r["id"] == m.id(TYRES)]
    assert (row["on_today"], row["on_today_from"]) == (True, None)
    answer = m.client.post(
        f"/api/today/cards/{card}/later", json={"until": "tomorrow"}, headers={"Origin": ORIGIN}
    )
    assert answer.status_code == 200, answer.text
    tomorrow = (_now(m).date() + timedelta(days=1)).isoformat()
    (row,) = [r for r in m.list("needs_you")["rows"] if r["id"] == m.id(TYRES)]
    assert (row["on_today"], row["on_today_from"]) == (False, tomorrow)
    found = m.client.get(f"/api/mail/{m.id(TYRES)}").json()
    assert [(c["id"], c["later"]) for c in found["todos"]] == [(card, tomorrow)]


@pytest.mark.spec("MTR-043.a")
def test_a_mails_events_on_the_mail(m: Mail) -> None:
    t = m.t
    subject = "December news"
    t.decisions[subject] = ("fyi", 0.9, "school news")
    t.deliver(subject, sender="De Regenboog <info@example.com>")
    t.sweep()
    mail = t.instance.mail.shelved(int(m.id(subject))).mail
    made = follow_up(t.instance, mail.item_id, mail.scope_id)
    found = m.client.get(f"/api/mail/{mail.item_id}").json()
    assert [(e["id"], e["title"], e["state"]) for e in found["events"]] == [
        (str(made["museum"]), "Museum trip", "planned"),
        (str(made["dinner"]), "Christmas dinner at school", "proposed"),
    ]
    assert (found["events"][0]["all_day"], found["events"][0]["place"]) == (True, "Rijksmuseum")
    assert (found["events"][1]["start"], found["events"][1]["end"]) == ("17:30", "19:00")


@pytest.mark.spec("MTR-030.b")
def test_which_kind_of_mail_answered_on_the_mail(m: Mail) -> None:
    t = m.t
    t.decisions["Your bike is ready"] = ("noise", 0.5, "maybe a notice")
    t.deliver("Your bike is ready")
    t.sweep()
    mail = m.id("Your bike is ready")
    assert f"mail:{mail}" in [c["id"] for c in m.client.get("/api/today").json()["cards"]]
    found = m.client.get(f"/api/mail/{mail}").json()
    assert (found["asks_kind"], found["todos"]) == (True, [])
    answer = m.client.put(
        f"/api/mail/{mail}/kind", json={"kind": "fyi"}, headers={"Origin": ORIGIN}
    )
    assert answer.status_code == 200, answer.text
    triage = t.instance.mail.view(int(mail)).triage
    assert triage is not None and (triage.category, triage.review) == ("fyi", None)
    assert f"mail:{mail}" not in [c["id"] for c in m.client.get("/api/today").json()["cards"]]
    assert m.client.get(f"/api/mail/{mail}").json()["folder"] == "for_reading"
    again = m.client.put(f"/api/mail/{mail}/kind", json={"kind": "fyi"}, headers={"Origin": ORIGIN})
    assert again.status_code == 409


@pytest.mark.spec("MTR-047.a")
def test_a_mail_answered_nothing_and_undone(m: Mail) -> None:
    t = m.t
    t.decisions["Your bike is ready"] = ("noise", 0.5, "maybe a notice")
    t.deliver("Your bike is ready")
    t.sweep()
    mail = m.id("Your bike is ready")
    origin = {"Origin": ORIGIN}
    answer = m.client.put(f"/api/mail/{mail}/kind", json={"kind": "noise"}, headers=origin)
    assert answer.status_code == 200, answer.text
    assert m.client.get(f"/api/mail/{mail}").status_code == 404
    assert f"mail:{mail}" not in [c["id"] for c in m.client.get("/api/today").json()["cards"]]
    undo = m.client.post(
        f"/api/mail/{mail}/always-away/undo", json=answer.json()["undo"], headers=origin
    )
    assert undo.json() == {"ok": True}
    found = m.client.get(f"/api/mail/{mail}").json()
    assert (found["folder"], found["asks_kind"]) == ("needs_you", True)
    assert f"mail:{mail}" in [c["id"] for c in m.client.get("/api/today").json()["cards"]]


# ── MTR-033 make a todo from a mail ──────────────────────────────────────────
SLOTS = "Free slots in January"
EXTRACT = "mail.extract_actions"


def _for_reading(m: Mail) -> str:
    t = m.t
    t.decisions[SLOTS] = ("fyi", 0.9, "a notice of free slots")
    t.deliver(SLOTS, sender="Garage Smit <garage@example.com>")
    t.sweep()
    t.instance.tuning.set_option("alex", t.household, EXTRACT, "todos", "never")
    t.todos[SLOTS] = ([("Book the car inspection", "")], 0.9)
    return m.id(SLOTS)


def _make(m: Mail, mail: str) -> dict[str, Any]:
    answer = m.post(f"/api/mail/{mail}/todo")
    assert answer.status_code == 200, answer.text
    return answer.json()


@pytest.mark.spec("MTR-033.a")
def test_a_todo_from_a_mail_for_reading(m: Mail) -> None:
    t = m.t
    mail = _for_reading(m)
    found = m.client.get(f"/api/mail/{mail}").json()
    assert (found["folder"], found["todos"], found["can_make_todo"]) == ("for_reading", [], True)
    made = _make(m, mail)
    assert made["was"] == "fyi"
    assert any("wants a todo" in line for line in t.extract_requests[-1]["guidance"])
    (todo,) = t.instance.todos.following(int(mail))
    assert (todo.title, todo.state, todo.source) == (
        "Book the car inspection",
        TodoState.OPEN,
        EXTRACT,
    )
    assert t.instance.assistant.action(made["action"]).actor == "user:alex"
    triage = t.instance.mail.view(int(mail)).triage
    assert triage is not None and triage.category == "action"
    found = m.client.get(f"/api/mail/{mail}").json()
    assert (found["folder"], found["can_make_todo"]) == ("needs_you", False)
    assert [c["title"] for c in found["todos"]] == ["Book the car inspection"]
    example = t.instance.tuning.example_of(EXTRACT, int(mail))
    assert example is not None
    assert (example.sender, example.fields["subject"], example.value) == (
        "garage@example.com",
        SLOTS,
        "Book the car inspection",
    )
    t.sweep()
    assert len(t.instance.todos.following(int(mail))) == 1


@pytest.mark.spec("MTR-033.b")
def test_undo_a_todo_made_from_a_mail(m: Mail) -> None:
    t = m.t
    mail = _for_reading(m)
    made = _make(m, mail)
    answer = m.client.post(f"/api/mail/{mail}/todo/undo", json=made, headers={"Origin": ORIGIN})
    assert answer.status_code == 200, answer.text
    assert [x for x in t.instance.todos.following(int(mail)) if x.state is TodoState.OPEN] == []
    triage = t.instance.mail.view(int(mail)).triage
    assert triage is not None and triage.category == "fyi"
    example = t.instance.tuning.example_of(EXTRACT, int(mail))
    assert example is not None and example.value == "None"
    found = m.client.get(f"/api/mail/{mail}").json()
    assert (found["folder"], found["can_make_todo"]) == ("for_reading", True)


@pytest.mark.spec("MTR-033.c")
def test_no_todo_made_from_a_mail_with_an_open_todo(m: Mail) -> None:
    t = m.t
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign the renewal")
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    t.deliver(RENEWAL, sender="De Kleine Beer <info@example.com>")
    t.sweep()
    mail = m.id(RENEWAL)
    assert m.client.get(f"/api/mail/{mail}").json()["can_make_todo"] is False
    assert m.post(f"/api/mail/{mail}/todo").status_code == 409
    assert len(t.instance.todos.following(int(mail))) == 1


@pytest.mark.spec("MTR-033.e", "MTR-033.f")
@pytest.mark.parametrize(("press", "offered"), [("done", False), ("not-for-me", True)])
def test_a_todo_from_a_mail_whose_todo_is_closed(m: Mail, press: str, offered: bool) -> None:
    t = m.t
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign the renewal")
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    t.deliver(RENEWAL, sender="De Kleine Beer <info@example.com>")
    t.sweep()
    mail = m.id(RENEWAL)
    (todo,) = t.instance.todos.following(int(mail))
    assert m.post(f"/api/today/cards/todo:{todo.item_id}/{press}").status_code == 200
    assert m.client.get(f"/api/mail/{mail}").json()["can_make_todo"] is offered
    if not offered:
        assert m.post(f"/api/mail/{mail}/todo").status_code == 409
        assert len(t.instance.todos.following(int(mail))) == 1


@pytest.mark.spec("MTR-022.b")
def test_no_gist_no_gist_line(m: Mail) -> None:
    m.t.deliver("Your bill for November")
    m.t.sweep()
    found = m.client.get(f"/api/mail/{m.id('Your bill for November')}").json()
    assert found["in_short"] is None


# ── MTR-026 opening a mail at its web mail ─────────────────────────────────
def _webmail(m: Mail, webmail: str) -> None:
    """The mailbox again, as its preset adds it with this web mail (CON-022)."""
    (c,) = m.t.instance.mail.connections()
    m.t.instance.mail.remove_connection("alex", c.id)
    m.t.add(tidy=False, name="imap-web", webmail=webmail)


@pytest.mark.spec("MTR-026.a")
def test_opened_in_proton_mail(m: Mail) -> None:
    _webmail(m, "proton")
    m.t.deliver("Proton", internal_date=datetime(2026, 12, 9, 7, 30, 15, tzinfo=UTC))
    m.t.sweep()
    found = m.client.get(f"/api/mail/{m.id('Proton')}").json()
    assert found["webmail"] == {
        "name": "Proton Mail",
        "url": "https://mail.proton.me/u/0/all-mail#begin=1796801414&end=1796801416",
    }


@pytest.mark.spec("MTR-026.b")
def test_opened_in_gmail(m: Mail) -> None:
    _webmail(m, "gmail")
    m.t.deliver("Gmail", message_id="<m1@example.com>")
    m.t.sweep()
    found = m.client.get(f"/api/mail/{m.id('Gmail')}").json()
    (c,) = m.t.instance.mail.connections()
    user = c.user.replace("@", "%40")
    assert found["webmail"] == {
        "name": "Gmail",
        "url": f"https://mail.google.com/mail/?authuser={user}"
        "#search/rfc822msgid%3Am1%40example.com",
    }


@pytest.mark.spec("MTR-026.c")
def test_no_web_mail_no_address(m: Mail) -> None:
    m.t.deliver("Plain")
    m.t.sweep()
    assert m.client.get(f"/api/mail/{m.id('Plain')}").json()["webmail"] is None
    _webmail(m, "gmail")
    m.t.deliver("No Message-ID", message_id=None)
    m.t.sweep()
    assert m.client.get(f"/api/mail/{m.id('No Message-ID')}").json()["webmail"] is None


def test_labels_and_folder_are_in_where(m: Mail) -> None:
    t = m.t
    (c,) = t.instance.mail.connections()
    t.instance.mail.set_tidy(
        "alex",
        c.id,
        True,
        c.label_mode,
        c.label_prefix,
        c.completed_folder,
    )
    t.levels("act_with_undo")
    t.deliver("Tidied note")
    t.sweep()
    assert m.post(f"/api/mail/{m.id('Tidied note')}/put-away").json() == {"ok": True}
    found = m.client.get(f"/api/mail/{m.id('Tidied note')}").json()
    where = found["where"]
    assert where["labels"]
    assert where["moved_to"] == "Archive"  # the mailbox's own folder, never the tool's "completed"
    assert "labelled" not in where["where"] and "moved to" not in where["where"]


def test_noise_and_unknown_mail_are_not_found(m: Mail) -> None:
    m.t.decisions["Sale"] = ("noise", 0.9, "a promotion")
    m.t.deliver("Sale")
    m.t.sweep()
    assert m.client.get(f"/api/mail/{m.id('Sale')}").status_code == 404
    assert m.client.get("/api/mail/999999").status_code == 404
    assert m.client.get("/api/mail/abc").status_code == 404


# ── MTR-023 read it, put it away ───────────────────────────────────────────
@pytest.mark.spec("MTR-023.a")
def test_put_away_and_back(m: Mail) -> None:
    t = m.t
    (c,) = t.instance.mail.connections()
    t.instance.mail.set_tidy("alex", c.id, True, "off", "", c.completed_folder)
    t.deliver(LETTER)
    t.sweep()
    mail = m.id(LETTER)
    assert m.post(f"/api/mail/{mail}/put-away").json() == {"ok": True}
    assert m.subjects("put_away") == [LETTER]
    assert m.subjects("for_reading") == []
    assert t.server.message("INBOX", LETTER) is None
    assert "\\Seen" in t.flags("Archive", LETTER)
    assert {(a.tool, a.actor, a.state.value) for a in t.actions(LETTER)} == {
        ("mail.mark_read", "user:alex", "applied"),
        ("mail.move", "user:alex", "applied"),
    }
    assert m.post(f"/api/mail/{mail}/undo").json() == {"ok": True}
    assert m.subjects("for_reading") == [LETTER]
    assert t.server.message("Archive", LETTER) is None
    assert "\\Seen" not in t.flags("INBOX", LETTER)
    with t.instance.store.session() as session:
        kinds = [(e.actor, e.kind) for e in session.list_events(0, 500) if e.subject == mail]
    assert ("user:alex", "mail-put-away") in kinds
    assert ("user:alex", "mail-taken-back") in kinds


@pytest.mark.spec("MTR-044.a")
def test_always_put_away_and_back(m: Mail) -> None:
    t = m.t
    t.deliver(LETTER)
    t.sweep()
    mail = m.id(LETTER)
    undo = m.post(f"/api/mail/{mail}/always-away")
    assert undo.status_code == 200, undo.text
    assert undo.json()["was"] == "fyi" and undo.json()["had_example"] is False
    assert m.subjects("for_reading") == [] and m.subjects("put_away") == []
    [example] = t.instance.tuning.examples(t.household, "mail.triage")
    assert example.value == "noise"
    back = m.client.post(
        f"/api/mail/{mail}/always-away/undo", json=undo.json(), headers={"Origin": ORIGIN}
    )
    assert back.json() == {"ok": True}
    assert m.subjects("for_reading") == [LETTER]
    assert t.instance.tuning.examples(t.household, "mail.triage") == []
    m.post(f"/api/mail/{mail}/put-away")
    refused = m.post(f"/api/mail/{mail}/always-away")
    assert refused.status_code == 409
    assert refused.json() == {"error": {"code": "not_for_reading"}}


@pytest.mark.spec("MTR-023.b")
def test_a_mail_with_a_card_stays(m: Mail) -> None:
    t = m.t
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign")
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    t.deliver(RENEWAL)
    t.sweep()
    refused = m.post(f"/api/mail/{m.id(RENEWAL)}/put-away")
    assert refused.status_code == 409
    assert refused.json() == {"error": {"code": "has_card"}}
    assert m.subjects("needs_you") == [RENEWAL]


# ── MTR-042 put all away ───────────────────────────────────────────────────
@pytest.mark.spec("MTR-042.a")
def test_put_all_away_and_back(m: Mail) -> None:
    t = m.t
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign")
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    parcel = "Your parcel is on its way"
    for subject in (LETTER, parcel, RENEWAL):
        t.deliver(subject)
    t.sweep()
    before = len(t.server.commands)
    mails = [m.id(LETTER), m.id(parcel), m.id(RENEWAL)]
    answer = m.client.post("/api/mail/put-away", json={"mails": mails}, headers={"Origin": ORIGIN})
    assert answer.status_code == 200, answer.text
    assert sorted(answer.json()["put_away"]) == sorted(mails[:2])
    assert sorted(m.subjects("put_away")) == sorted([LETTER, parcel])
    assert m.subjects("for_reading") == []
    assert m.subjects("needs_you") == [RENEWAL]
    assert len(t.server.commands) == before
    back = m.client.post(
        "/api/mail/take-back", json={"mails": mails[:2]}, headers={"Origin": ORIGIN}
    )
    assert back.json() == {"ok": True}
    assert sorted(m.subjects("for_reading")) == sorted([LETTER, parcel])
    with t.instance.store.session() as session:
        kinds = [(e.subject, e.kind) for e in session.list_events(0, 500) if e.actor == "user:alex"]
    for mail in mails[:2]:
        assert (mail, "mail-put-away") in kinds
        assert (mail, "mail-taken-back") in kinds


# ── MIN-008 a mail's text ──────────────────────────────────────────────────
@pytest.mark.spec("MIN-008.b")
def test_html_is_given_as_text(m: Mail) -> None:
    t = m.t
    t.decisions["Parcel"] = ("info", 0.9, "a delivery update")
    html = (
        "<html><head><style>p{color:red}</style></head><body><p>Your parcel is on its way.</p>"
        "<script>alert('x')</script><img src='https://tracker.example.com/p.gif'>"
        "<a href='https://example.com/track'>Track it</a></body></html>"
    )
    t.deliver("Parcel", text=None, html=html)
    t.sweep()
    body = t.instance.mail.view(t.mail("Parcel").item_id).body
    assert "Your parcel is on its way." in body
    assert "Track it (https://example.com/track)" in body
    for left_out in ("tracker.example.com", "alert(", "<script", "<img", "color:red"):
        assert left_out not in body, left_out
    answer = m.client.get(f"/api/mail/{m.id('Parcel')}")
    for left_out in ("tracker.example.com", "alert(", "<script", "<img", "color:red"):
        assert left_out not in answer.text, left_out


@pytest.mark.spec("MIN-008.c")
def test_header_text_is_given_literally(m: Mail) -> None:
    t = m.t
    t.decisions["<b>Hello</b>"] = ("action", 0.9, "a synthetic request")
    t.deliver("<b>Hello</b>")
    t.sweep()
    found = m.client.get(f"/api/mail/{m.id('<b>Hello</b>')}").json()
    assert found["subject"] == "Re: <b>Hello</b>"


# ── MTR-028 moving a mail to another area ──────────────────────────────────
def test_the_api_moves_a_mail_with_its_card_and_paper(m: Mail) -> None:
    t = m.t
    t.level("archive.file", "act_with_undo")
    t.decisions[RENEWAL] = ("action", 0.9, "asks to sign the renewal")
    t.todos[RENEWAL] = ([("Sign the daycare renewal", "")], 0.9)
    t.fields["Renewal-2027.pdf"] = {"type": "contract", "title": "Renewal 2027"}
    t.deliver(RENEWAL, attachments=(("Renewal-2027.pdf", PDF, invoice_pdf()),))
    t.sweep()
    mail = t.mail(RENEWAL).item_id
    (todo,) = t.instance.todos.following(mail)
    (paper,) = t.instance.archive.documents_from(mail)
    url = f"/api/mail/{mail}/area"
    moved = m.client.put(url, json={"area": t.bv}, headers={"Origin": ORIGIN})
    assert moved.status_code == 200, moved.text
    assert moved.json() == {"came_from_area": t.household}
    scope = t.instance.scopes.item
    assert [scope(i).scope_id for i in (mail, todo.item_id, paper.item_id)] == [t.bv] * 3
    assert m.client.get(f"/api/mail/{mail}").json()["row"]["area"] == t.bv
    back = m.client.put(url, json={"area": t.household, "back": True}, headers={"Origin": ORIGIN})
    assert back.status_code == 200, back.text
    assert [scope(i).scope_id for i in (mail, todo.item_id, paper.item_id)] == [t.household] * 3
    unknown = m.client.put(url, json={"area": 9999}, headers={"Origin": ORIGIN})
    assert unknown.status_code == 422
