"""Events from mail and papers: extraction, one per happening, Maybe, later changes.

MTR-031.a/b/c, MTR-032.a/b, MTR-055.a/b, ARC-031.a/b, EVT-003.a, EVT-004.a,
EVT-005.a/b, EVT-015.a/b/c.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from autodo.core.events.extract import found_events
from autodo.core.jobs import JobStatus
from autodo.core.llm.evals import packaged_eval_set
from autodo.events import Source
from autodo.ports.events import Event, EventState
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.followups import invoice_pdf
from tests.fixtures.triage import Triaged, triaged

PDF = "application/pdf"
EVENINGS = "Parents' evenings"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
        made.add(tidy=False)
        yield made


def _event(title: str, day: str, start: str = "", end: str = "", **more: Any) -> dict[str, Any]:
    return {
        "title": title,
        "day": day,
        "start": start,
        "end": end,
        "change": "new",
        "confidence": 0.9,
    } | more


def _info(t: Triaged, subject: str, gist: str, *events: dict[str, Any], **kw: Any) -> None:
    t.decisions[subject] = ("fyi", 0.9, "worth knowing")
    t.gists[subject] = gist
    t.events[subject] = list(events)
    t.deliver(subject, **kw)


def _sweep(t: Triaged) -> None:
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text


def _events(t: Triaged) -> list[Event]:
    return t.instance.events.events()


def _accountant(t: Triaged) -> Event:
    _info(
        t,
        "Year end",
        "The year-end meeting is on 15 December",
        _event("Year end with the accountant", "2026-12-15", "09:30", "10:30"),
    )
    _sweep(t)
    (found,) = _events(t)
    return found


# ── from mail (MTR-031) ─────────────────────────────────────────────────────
@pytest.mark.spec("MTR-031.a")
def test_an_event_from_an_info_mail(t: Triaged) -> None:
    t.extract_reason = "the school names the evening"
    _info(
        t,
        EVENINGS,
        "Parents' evenings on 9 December",
        _event("Parents' evening", "2026-12-09", "16:00", "16:30", place="De Regenboog"),
    )
    _sweep(t)
    (found,) = _events(t)
    mail_id = t.mail(EVENINGS).item_id
    assert (found.title, found.state, found.scope_id) == (
        "Parents' evening",
        EventState.PLANNED,
        t.household,
    )
    assert t.instance.events.sources(found.item_id) == [mail_id]
    (action,) = t.by_tool(EVENINGS, "event.create")
    assert action.reason == "the school names the evening"


@pytest.mark.spec("MTR-031.b")
def test_a_relative_date(t: Triaged) -> None:
    _info(
        t,
        "Swimming",
        "The diploma swim is next Tuesday",
        _event("Swimming diploma A", "2026-12-08", "10:00", "11:00"),
        date=datetime(2026, 12, 3, 9, 0, tzinfo=UTC),
    )
    _sweep(t)
    (request,) = t.extract_requests
    assert request["mail"]["date"].startswith("2026-12-03")
    (found,) = _events(t)
    assert found.when.day.isoformat() == "2026-12-08"


@pytest.mark.spec("MTR-031.c")
def test_an_event_and_its_todo(t: Triaged) -> None:
    subject = "Museum trip"
    t.decisions[subject] = ("action", 0.9, "a form to return")
    t.todos[subject] = ([("Return the trip form", "2026-12-15")], 0.9)
    t.events[subject] = [_event("Museum trip", "2026-12-17", todo=0)]
    t.deliver(subject)
    _sweep(t)
    (todo,) = t.instance.todos.following(t.mail(subject).item_id)
    (found,) = _events(t)
    assert found.todo_id == todo.item_id
    with t.instance.store.session() as session:
        links = [(link.from_item, link.to_item) for link in session.links_of(todo.item_id)]
    assert (found.item_id, todo.item_id) in links


# ── the time zone a mail names (MTR-055) ────────────────────────────────────
def _garden_plan(t: Triaged, zone: str, **more: Any) -> Event:
    event = _event("Garden plan", "2027-01-04", "17:15", "17:45", time_zone=zone, **more)
    _info(t, "Appointment booked", "Your appointment is on 4 January", event)
    _sweep(t)
    (found,) = _events(t)
    return found


@pytest.mark.spec("MTR-055.a")
def test_another_time_zone_than_the_instances(t: Triaged) -> None:
    t.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/London")
    found = _garden_plan(t, "Europe/Amsterdam")
    assert found.when.starts_at is not None and found.when.ends_at is not None
    assert found.when.starts_at.isoformat() == "2027-01-04T16:15:00+00:00"
    assert found.when.ends_at.isoformat() == "2027-01-04T16:45:00+00:00"
    assert found.at_hand.note == "17:15 Amsterdam"


def test_the_time_as_written_leads_the_note(t: Triaged) -> None:
    found = _garden_plan(t, "America/New_York", note="Bring the map. " * 10)
    assert found.when.starts_at is not None
    assert found.when.starts_at.isoformat() == "2027-01-04T23:15:00+01:00"
    assert found.at_hand.note is not None
    assert found.at_hand.note.startswith("17:15 New York · Bring the map.")


def test_a_time_zone_with_the_same_clock_adds_no_note(t: Triaged) -> None:
    found = _garden_plan(t, "Europe/Paris")
    assert found.when.zone == "Europe/Amsterdam"
    assert found.at_hand.note is None


def test_a_reminder_in_another_time_zone_adds_no_second_event(t: Triaged) -> None:
    found = _garden_plan(t, "")
    again = _event("Garden plan", "2027-01-04", "16:15", time_zone="Europe/London")
    _info(t, "Reminder", "Your appointment is on 4 January", again)
    _sweep(t)
    (only,) = _events(t)
    assert only.item_id == found.item_id
    assert len(t.instance.events.sources(only.item_id)) == 2


@pytest.mark.spec("MTR-055.b")
def test_no_such_time_zone(t: Triaged) -> None:
    found = _garden_plan(t, "Mars/Base")
    assert found.when.starts_at is not None
    assert found.when.starts_at.isoformat() == "2027-01-04T17:15:00+01:00"
    assert found.at_hand.note is None


# ── info mail with a date, and the eval set (MTR-032) ───────────────────────
@pytest.mark.spec("MTR-032.a")
def test_an_info_mail_without_a_date(t: Triaged) -> None:
    _info(t, "Newsletter", "Our news of the season")
    _sweep(t)
    assert t.extract_requests == []


@pytest.mark.spec("MTR-032.b")
def test_the_eval_set_covers_events(t: Triaged) -> None:
    cases = [c for c in packaged_eval_set("mail.extract_actions") or [] if "events" in c.expect]
    assert len(cases) >= 10
    changes = [e.get("change") for c in cases for e in c.expect["events"]]
    assert any(c.expect["events"] == [] for c in cases)
    assert "cancelled" in changes and "moved" in changes
    assert {c.language for c in cases} >= {"en", "nl"}


# ── from papers (ARC-031) ───────────────────────────────────────────────────
def _paper(t: Triaged, subject: str, name: str, fields: dict[str, Any]) -> None:
    t.decisions[subject] = ("document", 0.9, "a paper to keep")
    t.fields[name] = fields
    t.deliver(subject, attachments=((name, PDF, invoice_pdf()),))
    _sweep(t)


@pytest.mark.spec("ARC-031.a")
def test_an_appointment_letter(t: Triaged) -> None:
    notary = _event("Signing at the notary", "2026-12-11", "14:30", "15:30")
    _paper(
        t, "Notary", "letter.pdf", {"type": "letter", "title": "Appointment", "events": [notary]}
    )
    (paper,) = t.instance.archive.documents_from(t.mail("Notary").item_id)
    (found,) = _events(t)
    assert (found.title, found.state) == ("Signing at the notary", EventState.PLANNED)
    assert t.instance.events.sources(found.item_id) == [paper.item_id]


@pytest.mark.spec("ARC-031.b")
def test_a_paper_with_no_event(t: Triaged) -> None:
    _paper(t, "Invoice", "invoice.pdf", {"type": "invoice", "title": "Invoice", "events": []})
    with t.instance.store.session() as session:
        tools = [a.tool for a in session.actions(limit=100)]
    assert "event.create" not in tools and _events(t) == []
    assert any(
        e for e in packaged_eval_set("document.extract_fields") or [] if "events" in e.expect
    )


# ── one event per happening (EVT-003) ───────────────────────────────────────
@pytest.mark.spec("EVT-003.a")
def test_the_same_mail_twice(t: Triaged) -> None:
    evening = _event("Parents' evening", "2026-12-09", "16:00", "16:30")
    _info(t, EVENINGS, "Parents' evenings on 9 December", evening)
    _sweep(t)
    _sweep(t)
    mail_id = t.mail(EVENINGS).item_id
    again = Source(t.household, mail_id, "mail.extract_actions", "again", (), 700)
    assert t.instance.events.from_source(again, found_events({"events": [evening]}, 900)) == []
    assert [e.title for e in _events(t)] == ["Parents' evening"]


# ── Maybe (EVT-004) ─────────────────────────────────────────────────────────
@pytest.mark.spec("EVT-004.a")
def test_an_unsure_event_is_a_maybe(t: Triaged) -> None:
    delivery = _event("Washing machine delivery", "2026-12-09", "13:00", "17:00", confidence=0.4)
    _info(t, "Your order", "Delivery on Wednesday 9 December", delivery)
    _sweep(t)
    (found,) = _events(t)
    assert found.state is EventState.PROPOSED


# ── a later source (EVT-005) ────────────────────────────────────────────────
@pytest.mark.spec("EVT-005.a")
def test_moved(t: Triaged) -> None:
    first = _accountant(t)
    moved = _event("Year end with the accountant", "2026-12-16", "13:00", "14:00", change="moved")
    _info(t, "New time", "Can we meet on 16 December instead", moved)
    _sweep(t)
    (found,) = _events(t)
    assert found.item_id == first.item_id
    assert found.when.starts_at is not None
    assert found.when.starts_at.isoformat() == "2026-12-16T13:00:00+01:00"
    mails = {t.mail("Year end").item_id, t.mail("New time").item_id}
    assert set(t.instance.events.sources(found.item_id)) == mails


@pytest.mark.spec("EVT-005.b")
def test_cancelled(t: Triaged) -> None:
    first = _accountant(t)
    off = _event("Year end with the accountant", "2026-12-15", change="cancelled")
    _info(t, "Cancelled", "The meeting of 15 December is off", off)
    _sweep(t)
    (found,) = _events(t)
    assert (found.item_id, found.state) == (first.item_id, EventState.CANCELLED)


# ── a reminder of an event already there (EVT-015) ──────────────────────────
def _dentist(t: Triaged) -> Event:
    booked = _event("Dentist appointment Example Dental", "2026-12-18", "14:05", "15:05")
    _info(
        t,
        "Booked",
        "Your appointment on 18 December at 14:05",
        booked | {"place": "Example Dental, Zeist"},
    )
    _sweep(t)
    (found,) = _events(t)
    return found


@pytest.mark.spec("EVT-015.a")
def test_a_reminder_makes_no_second_event(t: Triaged) -> None:
    first = _dentist(t)
    reminder = _event("Appointment at the dental practice", "2026-12-18", "14:05", "15:05")
    _info(t, "Reminder", "A reminder of your appointment tomorrow", reminder)
    _sweep(t)
    (found,) = _events(t)
    assert found.item_id == first.item_id
    assert found.title == "Dentist appointment Example Dental"
    mails = [t.mail("Booked").item_id, t.mail("Reminder").item_id]
    assert t.instance.events.sources(found.item_id) == mails


@pytest.mark.spec("EVT-015.b")
def test_another_thing_at_the_same_time(t: Triaged) -> None:
    _dentist(t)
    training = _event("Football training", "2026-12-18", "14:05", "15:00", place="Sports park")
    _info(t, "Training", "Training moves to Friday afternoon", training)
    _sweep(t)
    assert sorted(e.title for e in _events(t)) == [
        "Dentist appointment Example Dental",
        "Football training",
    ]


@pytest.mark.spec("EVT-015.c")
def test_a_reminder_of_a_dismissed_event(t: Triaged) -> None:
    first = _dentist(t)
    t.instance.events.not_right("alex", first.item_id)
    reminder = _event("Appointment at the dental practice", "2026-12-18", "14:05", "15:05")
    _info(t, "Reminder", "A reminder of your appointment tomorrow", reminder)
    _sweep(t)
    (found,) = _events(t)
    assert (found.item_id, found.state) == (first.item_id, EventState.DISMISSED)
    assert t.instance.events.sources(found.item_id) == [t.mail("Booked").item_id]
