"""Events from the calendar file of a mail (MTR-059..061, EVT-017, EVT-018)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from autodo.core.jobs import JobStatus
from autodo.ports.events import Event, EventState
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.synthetic.ics import AMSTERDAM, invitation
from tests.fixtures.triage import Triaged, triaged

EXTRACT = "mail.extract_actions"
YEAR_END = "Year end with the accountant"
UID = "year-end-1@example.com"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
        made.add(tidy=False)
        yield made


def _deliver(
    t: Triaged, subject: str, *files: bytes, category: str = "fyi", sure: float = 0.9, **kw: Any
) -> None:
    t.decisions[subject] = (category, sure, "synthetic")
    named = tuple((f"invite{n}.ics", "text/calendar", f) for n, f in enumerate(files))
    t.deliver(subject, attachments=named, **kw)


def _sweep(t: Triaged) -> None:
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text


def _events(t: Triaged) -> list[Event]:
    return t.instance.events.events()


def _one(t: Triaged) -> Event:
    (found,) = _events(t)
    return found


def _times(event: Event) -> tuple[str, str]:
    assert event.when.starts_at is not None and event.when.ends_at is not None
    return (
        event.when.starts_at.isoformat(timespec="minutes"),
        event.when.ends_at.isoformat(timespec="minutes"),
    )


def _told(title: str, day: str, start: str = "", **more: Any) -> dict[str, Any]:
    event = {"title": title, "day": day, "start": start, "end": "", "change": "new"}
    return event | {"confidence": 0.9} | more


def _year_end(start: str, end: str, title: str = YEAR_END, **more: Any) -> bytes:
    return invitation(
        title, f"DTSTART{AMSTERDAM}:{start}", f"DTEND{AMSTERDAM}:{end}", uid=UID, **more
    )


FIRST = _year_end("20261215T093000", "20261215T103000")
MOVED = _year_end("20261216T130000", "20261216T140000", "Updated: year end", sequence=1)


def _first(t: Triaged) -> Event:
    _deliver(t, "Invitation", FIRST)
    _sweep(t)
    return _one(t)


# ── the file on its own (MTR-059) ───────────────────────────────────────────
@pytest.mark.spec("MTR-059.a")
def test_without_the_model(t: Triaged, monkeypatch: pytest.MonkeyPatch) -> None:
    real = Triaged.answer

    def answer(self: Triaged, request: Any) -> dict[str, Any]:
        found = real(self, request)
        return {"confidence": 0.9} if request.workload == EXTRACT else found

    monkeypatch.setattr(Triaged, "answer", answer)
    t.rig.model("local-a", t.answer)
    _deliver(t, "Invitation", FIRST, category="action")
    _sweep(t)
    found = _one(t)
    assert found.state is EventState.PLANNED
    assert _times(found) == ("2026-12-15T09:30+01:00", "2026-12-15T10:30+01:00")
    assert t.instance.events.sources(found.item_id) == [t.mail("Invitation").item_id]
    (action,) = t.by_tool("Invitation", "event.create")
    assert action.reason == "The calendar file in “Invitation” says so."


@pytest.mark.spec("MTR-059.b")
def test_noise_and_a_mail_that_could_not_be_sorted(t: Triaged) -> None:
    spam = invitation("Claim your prize", f"DTSTART{AMSTERDAM}:20261220T090000", uid="spam")
    _deliver(t, "Prize", spam, category="noise")
    _deliver(t, "Unclear", FIRST, sure=0.2)
    _sweep(t)
    found = _one(t)
    assert (found.title, found.state) == (YEAR_END, EventState.PROPOSED)


@pytest.mark.spec("MTR-059.c")
def test_an_answer_and_a_damaged_file(t: Triaged) -> None:
    accepted = _year_end("20261215T093000", "20261215T103000", method="REPLY")
    _deliver(t, "Accepted", accepted)
    _deliver(t, "Damaged", b"BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nDTSTART:what\r\n")
    _sweep(t)
    assert _events(t) == []


@pytest.mark.spec("MTR-059.d")
def test_all_day_over_several_days(t: Triaged) -> None:
    fair = invitation(
        "Book fair", "DTSTART;VALUE=DATE:20270201", "DTEND;VALUE=DATE:20270204", uid="fair"
    )
    _deliver(t, "Book fair", fair)
    _sweep(t)
    when = _one(t).when
    assert when.all_day
    assert (when.day.isoformat(), when.last_day.isoformat()) == ("2027-02-01", "2027-02-03")


# ── a repeating appointment (MTR-060) ───────────────────────────────────────
def _choir(t: Triaged) -> Event:
    choir = invitation(
        "Choir",
        f"DTSTART{AMSTERDAM}:20270104T200000",
        f"DTEND{AMSTERDAM}:20270104T220000",
        "RRULE:FREQ=WEEKLY",
        f"EXDATE{AMSTERDAM}:20270118T200000",
        uid="choir",
    )
    _deliver(t, "Choir dates", choir, date=datetime(2027, 1, 12, 9, 0, tzinfo=UTC))
    _sweep(t)
    return _one(t)


@pytest.mark.spec("MTR-060.a")
def test_the_next_date(t: Triaged) -> None:
    found = _choir(t)
    assert _times(found) == ("2027-01-25T20:00+01:00", "2027-01-25T22:00+01:00")
    assert found.at_hand.note == "Repeats every week. Invited by Anna Example."


@pytest.mark.spec("MTR-060.b")
def test_one_date_moved(t: Triaged) -> None:
    first = _choir(t)
    moved = invitation(
        "Choir",
        f"RECURRENCE-ID{AMSTERDAM}:20270125T200000",
        f"DTSTART{AMSTERDAM}:20270126T190000",
        f"DTEND{AMSTERDAM}:20270126T210000",
        uid="choir",
        sequence=1,
    )
    _deliver(t, "Choir on Tuesday", moved, date=datetime(2027, 1, 20, 9, 0, tzinfo=UTC))
    _sweep(t)
    found = _one(t)
    assert found.item_id == first.item_id
    assert _times(found)[0] == "2027-01-26T19:00+01:00"


# ── what the model adds (MTR-061) ───────────────────────────────────────────
@pytest.mark.spec("MTR-061.a")
def test_the_files_times_win(t: Triaged) -> None:
    t.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/London")
    plan = invitation(
        "Garden plan",
        f"DTSTART{AMSTERDAM}:20270104T171500",
        f"DTEND{AMSTERDAM}:20270104T174500",
        uid="garden",
    )
    subject = "Appointment booked"
    t.todos[subject] = ([("Bring the map", "")], 0.9)
    code = {"label": "Booking reference", "value": "K7QX2M"}
    t.events[subject] = [_told("Garden plan", "2027-01-04", "17:15", copy=[code], todo=0)]
    _deliver(t, subject, plan, category="action")
    _sweep(t)
    found = _one(t)
    assert _times(found) == ("2027-01-04T16:15+00:00", "2027-01-04T16:45+00:00")
    assert found.at_hand.note == "17:15 Amsterdam · Invited by Anna Example."
    assert found.at_hand.copy == (("Booking reference", "K7QX2M"),)
    (todo,) = t.instance.todos.following(t.mail(subject).item_id)
    assert found.todo_id == todo.item_id


@pytest.mark.spec("MTR-061.b")
def test_another_event_in_the_words(t: Triaged) -> None:
    flight = invitation(
        "Flight to Lisbon", "DTSTART:20270201T060500Z", "DTEND:20270201T090000Z", uid="flight"
    )
    t.gists["Your trip"] = "A flight on 1 February and a dinner on 3 February"
    t.events["Your trip"] = [
        _told("Flight EX 1693 to Lisbon", "2027-02-01", "06:05"),
        _told("Dinner at Casa Example", "2027-02-03", "20:00"),
    ]
    _deliver(t, "Your trip", flight)
    _sweep(t)
    assert [(e.title, _times(e)[0]) for e in _events(t)] == [
        ("Flight to Lisbon", "2027-02-01T07:05+01:00"),
        ("Dinner at Casa Example", "2027-02-03T20:00+01:00"),
    ]


# ── known by its id (EVT-017) ───────────────────────────────────────────────
@pytest.mark.spec("EVT-017.a")
def test_moved_under_another_title(t: Triaged) -> None:
    first = _first(t)
    _deliver(t, "New time", MOVED)
    _sweep(t)
    found = _one(t)
    assert (found.item_id, found.title) == (first.item_id, YEAR_END)
    assert _times(found)[0] == "2026-12-16T13:00+01:00"
    mails = [t.mail("Invitation").item_id, t.mail("New time").item_id]
    assert t.instance.events.sources(found.item_id) == mails
    (change,) = t.by_tool("New time", "event.change")
    t.instance.assistant.undo("alex", change.id)
    back = _one(t)
    assert _times(back) == _times(first)
    assert back.file == first.file


@pytest.mark.spec("EVT-017.b")
def test_cancelled_and_planned_again(t: Triaged) -> None:
    _first(t)
    off = _year_end("20261215T093000", "20261215T103000", sequence=1, method="CANCEL")
    _deliver(t, "Cancelled", off)
    _sweep(t)
    assert _one(t).state is EventState.CANCELLED
    _deliver(t, "Reminder", FIRST)
    _sweep(t)
    assert _one(t).state is EventState.CANCELLED
    again = _year_end("20261217T093000", "20261217T103000", sequence=2)
    _deliver(t, "On again", again)
    _sweep(t)
    found = _one(t)
    assert found.state is EventState.PLANNED
    assert _times(found)[0] == "2026-12-17T09:30+01:00"


def test_an_event_from_words_takes_the_id(t: Triaged) -> None:
    t.gists["Booked"] = "The meeting is on 15 December"
    t.events["Booked"] = [_told(YEAR_END, "2026-12-15", "09:30")]
    _deliver(t, "Booked")
    _sweep(t)
    first = _one(t)
    _deliver(t, "Invitation", FIRST)
    _deliver(t, "New time", MOVED)
    _sweep(t)
    found = _one(t)
    assert found.item_id == first.item_id
    assert _times(found)[0] == "2026-12-16T13:00+01:00"


def test_lessons_with_one_title_stay_apart(t: Triaged) -> None:
    for n, day in enumerate(("20261208", "20261215")):
        lesson = invitation(
            "Piano lesson", f"DTSTART{AMSTERDAM}:{day}T160000", uid=f"lesson-{n}", sequence=1
        )
        _deliver(t, f"Lesson {n}", lesson)
    _sweep(t)
    assert len(_events(t)) == 2


# ── a file that changes nothing (EVT-018) ───────────────────────────────────
@pytest.mark.spec("EVT-018.a")
def test_the_same_file_again(t: Triaged) -> None:
    first = _first(t)
    t.instance.events.change("alex", first.item_id, start="11:00", end="12:00")
    _deliver(t, "Reminder", FIRST)
    _sweep(t)
    found = _one(t)
    assert _times(found)[0] == "2026-12-15T11:00+01:00"
    mails = [t.mail("Invitation").item_id, t.mail("Reminder").item_id]
    assert t.instance.events.sources(found.item_id) == mails


def test_an_older_file_changes_nothing(t: Triaged) -> None:
    _deliver(t, "New time", MOVED)
    _sweep(t)
    _deliver(t, "Late", FIRST)
    _sweep(t)
    assert _times(_one(t))[0] == "2026-12-16T13:00+01:00"


@pytest.mark.spec("EVT-018.b")
def test_dismissed_and_removed_stay_so(t: Triaged) -> None:
    first = _first(t)
    t.instance.events.not_right("alex", first.item_id)
    _deliver(t, "New time", MOVED)
    _sweep(t)
    assert _one(t).state is EventState.DISMISSED
    t.instance.events.remove("alex", first.item_id)
    _deliver(t, "Again", MOVED)
    _sweep(t)
    assert _events(t) == []
