"""An appointment in a mail is not lost when an answer has a wrong part or can't be read.

MTR-053.a/b/c, MTR-049.a/b, MTR-050.a/b, MTR-051.a, MTR-052.a, EVT-016.a.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.jobs import JobStatus
from autodo.core.llm.evals import packaged_eval_set
from autodo.core.mail import triage as tr
from autodo.ports.llm import ModelRequest
from autodo.ports.todos import TodoState
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web_api.conftest import app_client, fake_build, log_in

REMINDER = "Reminder: your appointment on Monday 8 March"
BRING = "Bring the intake form"
EXTRACT = tr.MAIL_EXTRACT_ACTIONS.name


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
        made.add(tidy=False)
        yield made


def _appointment(**more: Any) -> dict[str, Any]:
    return {
        "title": "Appointment at Example Physio",
        "day": "2027-03-08",
        "start": "10:00",
        "end": "",
        "change": "new",
        "confidence": 0.9,
    } | more


def _reminder(t: Triaged, *events: dict[str, Any], todo: bool = True) -> None:
    t.decisions[REMINDER] = ("action", 0.9, "an appointment to prepare for")
    t.todos[REMINDER] = ([(BRING, "2027-03-08")] if todo else [], 0.9)
    t.events[REMINDER] = list(events)
    t.deliver(REMINDER, sender="Example Physio <desk@example.com>")


def _sweep(t: Triaged) -> None:
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text


def _id(t: Triaged) -> int:
    return t.mail(REMINDER).item_id


def _titles(t: Triaged) -> list[str]:
    return [x.title for x in t.instance.todos.following(_id(t))]


def _starts(t: Triaged) -> list[str]:
    found = [e.when.starts_at for e in t.instance.events.events()]
    return [s.isoformat(timespec="minutes") for s in found if s is not None]


def _garbles(t: Triaged, monkeypatch: pytest.MonkeyPatch, times: int) -> list[str]:
    """The first ``times`` answers about todos hold no todos at all; the calls that were made."""
    calls: list[str] = []
    real = Triaged.answer

    def answer(self: Triaged, request: ModelRequest) -> dict[str, Any]:
        found = real(self, request)
        if request.workload == EXTRACT:
            calls.append(json.loads(request.input_json)["mail"]["subject"])
            if len(calls) <= times:
                return {"confidence": 0.9}
        return found

    monkeypatch.setattr(Triaged, "answer", answer)
    t.rig.model("local-a", t.answer)
    return calls


@pytest.fixture
def client(t: Triaged, tmp_path: Path) -> Iterator[TestClient]:
    site = make_site(t.instance, t.rig.claimed.clock)
    yield log_in(site, app_client(site, fake_build(tmp_path / "built")))


# ── a wrong part is left out on its own (MTR-049, EVT-016) ──────────────────
@pytest.mark.spec("MTR-049.a")
@pytest.mark.parametrize("wrong", [{"end": None}, {"todo": None}, {"last_day": None}])
def test_a_wrong_part_costs_only_itself(t: Triaged, wrong: dict[str, Any]) -> None:
    t.details[REMINDER] = {"done_words": "I have packed everything that I need to bring along"}
    _reminder(t, _appointment(**wrong))
    _sweep(t)
    (todo,) = t.instance.todos.following(_id(t))
    assert todo.title == BRING
    assert todo.details.done_words is None and todo.details.steps
    assert _starts(t) == ["2027-03-08T10:00+01:00"]


@pytest.mark.spec("MTR-049.b")
def test_room_for_a_long_answer(t: Triaged) -> None:
    _reminder(t, _appointment())
    _sweep(t)
    asked = [r for r in t.rig.factory.models["local-a"].received if r.workload == EXTRACT]
    assert [r.max_output_tokens for r in asked] == [2048]
    assert "events" in asked[0].output_schema["required"]


@pytest.mark.spec("EVT-016.a")
@pytest.mark.parametrize("end", ["10:00", "09:00", "around noon"])
def test_an_end_that_does_not_fit_is_left_out(t: Triaged, end: str) -> None:
    _reminder(t, _appointment(end=end))
    _sweep(t)
    (event,) = t.instance.events.events()
    assert event.when.starts_at is not None and event.when.ends_at is not None
    assert _starts(t) == ["2027-03-08T10:00+01:00"]
    assert (event.when.ends_at - event.when.starts_at).total_seconds() == 3600


# ── a reading that fails (MTR-053) ──────────────────────────────────────────
@pytest.mark.spec("MTR-053.a")
def test_an_unusable_answer_is_asked_again(t: Triaged, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _garbles(t, monkeypatch, 1)
    _reminder(t, _appointment())
    _sweep(t)
    assert calls == [REMINDER, REMINDER]
    assert _titles(t) == [BRING] and _starts(t) == ["2027-03-08T10:00+01:00"]


@pytest.mark.spec("MTR-053.b")
def test_a_mail_that_could_not_be_read_says_so(
    t: Triaged, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _garbles(t, monkeypatch, 2)
    _reminder(t, _appointment())
    _sweep(t)
    _sweep(t)
    assert len(calls) == 2 and _titles(t) == []
    found = client.get(f"/api/mail/{_id(t)}").json()
    assert (found["folder"], found["no_todo"], found["can_make_todo"]) == (
        "for_reading",
        "unread",
        True,
    )


# ── an action mail without a todo (MTR-051, MTR-053) ────────────────────────
@pytest.mark.spec("MTR-051.a", "MTR-053.c")
def test_an_action_mail_without_a_todo_is_for_reading(t: Triaged, client: TestClient) -> None:
    _reminder(t, todo=False)
    _sweep(t)
    mail = _id(t)
    found = client.get(f"/api/mail/{mail}").json()
    assert (found["folder"], found["no_todo"]) == ("for_reading", "not_found")
    done = client.post(f"/api/mail/{mail}/put-away", headers={"Origin": ORIGIN})
    assert done.status_code == 200
    assert client.get(f"/api/mail/{mail}").json()["folder"] == "put_away"


@pytest.mark.spec("MTR-053.c")
def test_todos_that_are_off_are_named(t: Triaged, client: TestClient) -> None:
    t.instance.tuning.set_option("alex", t.household, EXTRACT, tr.TODO_MODE, tr.NEVER)
    _reminder(t)
    _sweep(t)
    assert client.get(f"/api/mail/{_id(t)}").json()["no_todo"] == "off"


# ── make a todo from this, with its event (MTR-052) ─────────────────────────
@pytest.mark.spec("MTR-052.a")
def test_a_todo_made_from_a_mail_brings_its_event(t: Triaged, client: TestClient) -> None:
    _reminder(t, todo=False)
    _sweep(t)
    mail = _id(t)
    assert t.instance.events.events() == []
    t.todos[REMINDER] = ([(BRING, "2027-03-08")], 0.9)
    t.events[REMINDER] = [_appointment(todo=0)]
    made = client.post(f"/api/mail/{mail}/todo", headers={"Origin": ORIGIN})
    assert made.status_code == 200, made.text
    (todo,) = t.instance.todos.following(mail)
    (event,) = t.instance.events.following(mail)
    assert event.todo_id == todo.item_id and _starts(t) == ["2027-03-08T10:00+01:00"]
    undone = client.post(
        f"/api/mail/{mail}/todo/undo", json=made.json(), headers={"Origin": ORIGIN}
    )
    assert undone.status_code == 200, undone.text
    assert t.instance.events.following(mail) == []
    assert [x for x in t.instance.todos.following(mail) if x.state is TodoState.OPEN] == []


# ── reminders in the instructions and the eval set (MTR-050) ────────────────
@pytest.mark.spec("MTR-050.a")
def test_the_eval_set_covers_reminders_with_something_to_bring() -> None:
    cases = packaged_eval_set(EXTRACT) or []
    both = [
        c
        for c in cases
        if "bring" in c.input["mail"]["text"].lower() or "neem" in c.input["mail"]["text"].lower()
        if c.expect["todos"] and c.expect.get("events")
    ]
    assert {c.language for c in both} == {"en", "nl"}
    assert "only reminds" in tr.MAIL_EXTRACT_ACTIONS.instructions


@pytest.mark.spec("MTR-062.a")
def test_the_eval_set_covers_what_is_only_asked_in_case() -> None:
    cases = packaged_eval_set(EXTRACT) or []
    in_case = [
        c
        for c in cases
        if "can't come?" in c.input["mail"]["text"].lower()
        or "verhinderd? meld u dan" in c.input["mail"]["text"].lower()
    ]
    assert {c.language for c in in_case} == {"en", "nl"}
    assert all(c.expect["todos"] == [] and c.expect["events"] for c in in_case)
    clear = next(o.sentence for c in tr.TODO_CHOICES for o in c.options if o.value == tr.CLEAR)
    assert clear is not None
    assert "in case something happens" in clear[0] and "als er iets gebeurt" in clear[1]


@pytest.mark.spec("MTR-050.b")
def test_a_reminder_asks_for_nothing_twice(t: Triaged) -> None:
    booked = "Booked"
    t.decisions[booked] = ("action", 0.9, "an appointment to prepare for")
    t.todos[booked] = ([(BRING, "2027-03-08")], 0.9)
    t.events[booked] = [_appointment(todo=0)]
    t.deliver(booked, sender="Example Physio <desk@example.com>")
    _sweep(t)
    _reminder(t, _appointment(todo=0, title="Your physio appointment"))
    _sweep(t)
    (event,) = t.instance.events.events()
    first = t.mail(booked).item_id
    assert t.instance.events.sources(event.item_id) == [first, _id(t)]
    assert len(t.instance.todos.following(first)) == 1 and _titles(t) == []
