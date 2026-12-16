"""Mail you sent that waits for an answer, and its follow-up (mail/triage).

MTR-021.a, MTR-036.a/b/c/d, MTR-037.a/b/c/d, MTR-038.a/b/c, MTR-039.a/b.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from autodo.core.jobs import JobStatus
from autodo.core.llm.evals import packaged_eval_set
from autodo.core.mail import waiting as wt
from autodo.ports.todos import TodoState
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web_api.conftest import app_client, fake_build, log_in

SENT_ON = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
INSURER = "Example Insurance <claims@insurer.example>"
PERMITS = "Gemeente <permits@example.org>"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.server.add_folder("Sent", "\\Sent")
        made.rig.claimed.clock.now = SENT_ON
        made.add(tidy=False, sent=True)
        yield made


def _send(t: Triaged, subject: str, to: str = INSURER, **kwargs: object) -> None:
    kwargs.setdefault("date", SENT_ON)
    t.deliver(subject, "Sent", sender="Alex Example <alex@example.com>", to=to, **kwargs)


def _waiting(t: Triaged, subject: str | int) -> bool:
    item = subject if isinstance(subject, int) else t.mail(subject).item_id
    return t.instance.mail.waiting_for(item) is not None


def _folder(t: Triaged, subject: str) -> str | None:
    return t.instance.mail.shelved(t.mail(subject).item_id).folder


def _days(t: Triaged, days: int) -> None:
    t.rig.claimed.clock.now = datetime(2026, 12, 10 + days, 9, 0, tzinfo=UTC)


def _follow_ups(t: Triaged, subject: str):
    item = t.mail(subject).item_id
    return [x for x in t.instance.todos.following(item) if x.title.startswith("Follow up:")]


def _set(t: Triaged, value: str) -> None:
    with t.instance.store.session() as session:
        session.set_setting(wt.SETTING, value, t.instance.attribution("user:alex"))


# ── reading sent mail (MTR-036) ─────────────────────────────────────────────
@pytest.mark.spec("MTR-036.a")
def test_a_question_waits(t: Triaged) -> None:
    t.asks["Claim for the broken window"] = (True, 0.9, "whether they need the glazier's quote")
    _send(t, "Claim for the broken window")
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    wait = t.instance.mail.waiting_for(t.mail("Claim for the broken window").item_id)
    assert wait is not None
    assert wait.ask == "whether they need the glazier's quote"
    assert wait.sent_at == SENT_ON
    (request,) = t.wait_requests
    assert request["mail"]["subject"] == "Claim for the broken window"
    assert "Family of four" in request["scope_context"]
    assert t.triage_requests == []  # sent mail is placed, never triaged (MTR-005)


@pytest.mark.spec("MTR-036.b")
def test_nothing_asked_or_unsure_does_not_wait(t: Triaged) -> None:
    t.asks["Thanks for the help"] = (False, 0.9, "")
    t.asks["Next week"] = (True, 0.4, "when they come")
    _send(t, "Thanks for the help")
    _send(t, "Next week")
    t.sweep()
    assert len(t.wait_requests) == 2
    assert not _waiting(t, "Thanks for the help")
    assert not _waiting(t, "Next week")


@pytest.mark.spec("MTR-036.c")
def test_off_reads_nothing(t: Triaged) -> None:
    _set(t, "off")
    t.asks["Claim for the broken window"] = (True, 0.9, "whether they need the quote")
    _send(t, "Claim for the broken window")
    t.sweep()
    assert t.wait_requests == []
    assert not _waiting(t, "Claim for the broken window")


@pytest.mark.spec("MTR-036.d")
def test_the_eval_set(t: Triaged) -> None:
    cases = packaged_eval_set("mail.awaits_reply")
    assert cases is not None
    assert len(cases) >= 9
    assert sum(c.expect == {"asks": False} for c in cases) >= 3
    assert "@example" in json.dumps([c.input for c in cases])


# ── an answer ends the wait (MTR-037) ───────────────────────────────────────
@pytest.mark.spec("MTR-037.a")
def test_an_answer_in_the_thread(t: Triaged) -> None:
    t.asks["Claim for the broken window"] = (True, 0.9, "whether they need the quote")
    _send(t, "Claim for the broken window", message_id="<claim-1@example.com>")
    t.sweep()
    _days(t, 1)
    t.deliver(
        "About your claim",
        sender=INSURER,
        message_id="<answer-1@insurer.example>",
        date=datetime(2026, 12, 11, 8, 0, tzinfo=UTC),
        headers={"In-Reply-To": "<claim-1@example.com>"},
    )
    t.sweep()
    item = t.mail("Claim for the broken window").item_id
    with t.instance.store.session() as session:
        wait = session.reply_wait(item)
    assert wait is not None and wait.state == wt.ANSWERED
    assert wait.answer_item_id == t.mail("About your claim").item_id


@pytest.mark.spec("MTR-037.b")
def test_an_answer_by_subject_and_sender(t: Triaged) -> None:
    t.asks["Parking permit"] = (True, 0.9, "whether the permit can move")
    _send(t, "Parking permit", to=PERMITS, message_id="<permit-1@example.com>")
    t.sweep()
    item = t.mail("Parking permit").item_id
    later = datetime(2026, 12, 11, 8, 0, tzinfo=UTC)
    news = "News <news@example.org>"
    t.deliver("Parking permit", sender=news, message_id="<n@x.example>", date=later)
    t.sweep()
    assert _waiting(t, item)
    t.deliver("RE: Parking permit", sender=PERMITS, message_id="<p@example.org>", date=later)
    t.sweep()
    with t.instance.store.session() as session:
        wait = session.reply_wait(item)
    assert wait is not None and wait.state == wt.ANSWERED
    assert wait.answer_item_id == t.mail("RE: Parking permit").item_id


@pytest.mark.spec("MTR-037.c")
def test_an_answer_closes_the_follow_up(t: Triaged) -> None:
    t.asks["Claim for the broken window"] = (True, 0.9, "whether they need the quote")
    _send(t, "Claim for the broken window", message_id="<claim-1@example.com>")
    t.sweep()
    _days(t, 5)
    t.sweep()
    (todo,) = _follow_ups(t, "Claim for the broken window")
    assert todo.state is TodoState.OPEN
    t.deliver(
        "About your claim",
        sender=INSURER,
        message_id="<answer-1@insurer.example>",
        date=datetime(2026, 12, 15, 10, 0, tzinfo=UTC),
        headers={"References": "<claim-1@example.com>"},
    )
    t.sweep()
    assert t.instance.todos.todo(todo.item_id).state is TodoState.DONE
    (done,) = t.by_tool("Claim for the broken window", "todo.done")
    assert done.reason.startswith("An answer came to “")
    t.instance.assistant.undo("alex", done.id)
    assert t.instance.todos.todo(todo.item_id).state is TodoState.OPEN


@pytest.mark.spec("MTR-037.d")
def test_mail_from_before_does_not_count(t: Triaged) -> None:
    t.asks["Parking permit"] = (True, 0.9, "whether the permit can move")
    _send(t, "Parking permit", to=PERMITS)
    t.sweep()
    item = t.mail("Parking permit").item_id
    earlier = datetime(2026, 12, 9, 8, 0, tzinfo=UTC)
    t.deliver("Re: Parking permit", sender=PERMITS, message_id="<old@example.org>", date=earlier)
    t.sweep()
    assert _waiting(t, item)


# ── no answer, a follow-up (MTR-038) ────────────────────────────────────────
@pytest.mark.spec("MTR-038.a")
def test_five_days_without_an_answer(t: Triaged) -> None:
    t.asks["Claim for the broken window"] = (True, 0.9, "whether they need the quote")
    _send(t, "Claim for the broken window")
    t.sweep()
    _days(t, 5)
    t.sweep()
    t.sweep()
    (todo,) = _follow_ups(t, "Claim for the broken window")
    assert todo.title == "Follow up: Claim for the broken window"
    assert todo.state is TodoState.OPEN
    assert todo.due is not None and todo.due.isoformat() == "2026-12-15"
    assert _folder(t, "Claim for the broken window") == "needs_you"


@pytest.mark.spec("MTR-038.b")
def test_not_yet(t: Triaged) -> None:
    t.asks["Claim for the broken window"] = (True, 0.9, "whether they need the quote")
    _send(t, "Claim for the broken window")
    t.sweep()
    _days(t, 4)
    t.sweep()
    assert _follow_ups(t, "Claim for the broken window") == []
    assert _folder(t, "Claim for the broken window") == "waiting"


@pytest.mark.spec("MTR-038.c")
def test_the_setting_decides_when(t: Triaged) -> None:
    _set(t, "3")
    t.asks["Claim for the broken window"] = (True, 0.9, "whether they need the quote")
    _send(t, "Claim for the broken window")
    t.sweep()
    _days(t, 3)
    t.sweep()
    (todo,) = _follow_ups(t, "Claim for the broken window")
    assert todo.state is TodoState.OPEN


# ── they answered, or no answer needed (MTR-039) ────────────────────────────
@pytest.mark.spec("MTR-039.a")
def test_they_answered_and_undo(t: Triaged) -> None:
    t.asks["Parking permit"] = (True, 0.9, "whether the permit can move")
    _send(t, "Parking permit", to=PERMITS)
    t.sweep()
    item = t.mail("Parking permit").item_id
    t.instance.mail.end_wait("alex", item, wt.ANSWERED)
    assert _folder(t, "Parking permit") == "put_away"
    with t.instance.store.session() as session:
        events = [e for e in session.list_events(0, 50) if e.code == "mail.wait_answered"]
    assert events and events[-1].actor == "user:alex"
    t.instance.mail.take_back_wait("alex", item)
    assert _folder(t, "Parking permit") == "waiting"


@pytest.mark.spec("MTR-039.b")
def test_no_answer_needed(t: Triaged) -> None:
    t.places["Quote for the spring campaign"] = t.bv
    t.asks["Quote for the spring campaign"] = (True, 0.9, "to sign the quote")
    _send(t, "Quote for the spring campaign")
    t.sweep()
    item = t.mail("Quote for the spring campaign").item_id
    t.instance.mail.end_wait("alex", item, wt.NOT_NEEDED)
    assert _folder(t, "Quote for the spring campaign") == "put_away"
    with t.instance.store.session() as session:
        episodes = session.episodes([t.bv], 0, 50)
    assert any(e.item_id == item for e in episodes)
    _days(t, 6)
    t.sweep()
    assert _follow_ups(t, "Quote for the spring campaign") == []


# ── the folders (MTR-021) ───────────────────────────────────────────────────
@pytest.mark.spec("MTR-021.a")
def test_each_mail_in_its_folder(t: Triaged) -> None:
    t.decisions["Todo"] = ("action", 0.9, "asks")
    t.todos["Todo"] = ([("Do it", "")], 0.9)
    t.decisions["Read"] = ("fyi", 0.9, "worth knowing")
    t.decisions["Kept"] = ("document", 0.9, "a record")
    t.decisions["Finished"] = ("action", 0.9, "asks")
    t.todos["Finished"] = ([("Finish it", "")], 0.9)
    t.decisions["Spam"] = ("noise", 0.9, "a newsletter")
    t.asks["Asked"] = (True, 0.9, "whether it fits")
    for subject in ("Todo", "Read", "Kept", "Finished", "Spam"):
        t.deliver(subject, date=SENT_ON)
    _send(t, "Asked")
    t.sweep()
    mail = t.instance.mail
    mail.put_away("alex", t.mail("Kept").item_id)
    (finished,) = t.instance.todos.following(t.mail("Finished").item_id)
    t.instance.todos.set_state("alex", finished.item_id, TodoState.DONE)
    rows = mail.shelf()
    folders = {r.mail.subject: r.folder for r in rows}
    assert folders == {
        "Todo": "needs_you",
        "Read": "for_reading",
        "Kept": "put_away",
        "Finished": "put_away",
        "Spam": None,
        "Asked": "waiting",
    }


@pytest.mark.spec("MTR-039.a", "MTR-024.a")
def test_waiting_mail_over_the_api(t: Triaged, tmp_path: Path) -> None:
    site = make_site(t.instance, t.rig.claimed.clock)
    client = log_in(site, app_client(site, fake_build(tmp_path / "built")))
    t.asks["Parking permit"] = (True, 0.9, "whether the permit can move")
    _send(t, "Parking permit", to=PERMITS)
    t.sweep()
    mail = t.mail("Parking permit").item_id
    listed = client.get("/api/mail?folder=waiting").json()
    assert listed["counts"]["waiting"] == 1
    (row,) = listed["rows"]
    assert (row["sent"], row["sender"]) == (True, "Gemeente")
    opened = client.get(f"/api/mail/{mail}").json()
    assert opened["waits"]["ask"] == "whether the permit can move"
    assert opened["waits"]["follow_up_days"] == 5
    assert opened["can_make_todo"] is False
    ended = client.put(
        f"/api/mail/{mail}/wait", json={"ended": "answered"}, headers={"Origin": ORIGIN}
    )
    assert ended.status_code == 200, ended.text
    assert client.get("/api/mail?folder=waiting").json()["counts"]["waiting"] == 0
    again = client.put(
        f"/api/mail/{mail}/wait", json={"ended": "answered"}, headers={"Origin": ORIGIN}
    )
    assert again.status_code == 409
    undone = client.post(f"/api/mail/{mail}/wait/undo", headers={"Origin": ORIGIN})
    assert undone.status_code == 200, undone.text
    assert client.get("/api/mail?folder=waiting").json()["counts"]["waiting"] == 1
