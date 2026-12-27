"""The Calendar's endpoints and the events on Today and in the feed (tasks/events).

EVT-004.c (the week), EVT-006.a/b/c, EVT-010.b, EVT-011.a, BRF-020.a/c, BRF-013.c, CAL-004.a,
EVT-013.a/b/c/d, EVT-014.a/b. Synthetic only.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from icalendar import Calendar

from autodo.adapters.web.api.contracts.calendar import Changed, Week
from autodo.adapters.web.api.contracts.today import Today
from autodo.settings.region import TIME_ZONE_SETTING
from autodo.today import Everywhere
from tests.fixtures.site import ORIGIN, Site
from tests.fixtures.vat import vat_instance
from tests.integration.web_api.conftest import app_client, log_in

WED = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)


def home(site: Site) -> int:
    return next(s.id for s in site.instance.scopes.scopes() if s.name == "Household")


def business(site: Site) -> int:
    return site.instance.scopes.add_scope("alex", "Business").id


@pytest.fixture
def s(site: Site) -> Site:
    """Wednesday 9 December 2026, in Amsterdam."""
    site.clock.now = WED
    return site


@pytest.fixture
def app(s: Site, built: Path) -> Iterator[TestClient]:
    """``alex`` logged in on that day, which unlocks the instance."""
    client = log_in(s, app_client(s, built))
    s.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
    yield client


def post(client: Any, path: str, body: object = None) -> Any:
    return client.post(path, json=body, headers={"Origin": ORIGIN})


def maybe(site: Site, title: str, day: str, start: str, end: str) -> int:
    done = site.instance.assistant.request(
        "event.create",
        home(site),
        {"title": title, "day": day, "start": start, "end": end, "state": "proposed"},
        "a shop named a delivery window",
    )
    assert done.result is not None
    return int(done.result["event_id"])


def titles(week: Week, day: str) -> list[str]:
    (found,) = [d for d in week.days if d.day.isoformat() == day]
    return [e.title for e in found.events]


@pytest.mark.spec("EVT-006.a")
def test_a_week(s: Site, app: Any) -> None:
    events, area = s.instance.events, home(s)
    events.add("alex", area, "Parents' evening", "2026-12-09", "16:00", "16:30")
    events.add("alex", area, "Museum trip", "2026-12-17")
    s.instance.todos.add("alex", area, "Sign the daycare renewal", "2026-12-11")
    week = Week.model_validate(app.get("/api/calendar?week=2026-W50").json())
    assert (week.first, week.last, week.number) == (date(2026, 12, 7), date(2026, 12, 13), 50)
    assert titles(week, "2026-12-09") == ["Parents' evening"]
    (friday,) = [d for d in week.days if d.day == date(2026, 12, 11)]
    assert [(d.title, d.kind) for d in friday.due] == [("Sign the daycare renewal", "todo")]
    assert friday.due[0].card is not None and friday.due[0].card.startswith("todo:")
    assert all(e.title != "Museum trip" for d in week.days for e in d.events)
    (evening,) = [e for d in week.days for e in d.events]
    assert (evening.start, evening.end, evening.all_day) == ("16:00", "16:30", False)


@pytest.mark.spec("EVT-006.b")
def test_only_the_area_in_view(s: Site, app: Any) -> None:
    bv = business(s)
    s.instance.events.add("alex", home(s), "Swimming", "2026-12-12", "10:00", "11:00")
    s.instance.events.add("alex", bv, "Call with Studio Vos", "2026-12-10", "10:00", "11:00")
    week = Week.model_validate(app.get(f"/api/calendar?area={bv}").json())
    assert [e.title for d in week.days for e in d.events] == ["Call with Studio Vos"]


@pytest.mark.spec("EVT-006.c", "EVT-004.c")
def test_dismissed_events_stay_out(s: Site, app: Any) -> None:
    item_id = maybe(s, "Washing machine delivery", "2026-12-09", "13:00", "17:00")
    week = Week.model_validate(app.get("/api/calendar").json())
    (line,) = [e for d in week.days for e in d.events]
    assert line.state == "proposed"
    changed = Changed.model_validate(post(app, f"/api/calendar/events/{item_id}/not-right").json())
    assert [e for d in changed.week.days for e in d.events] == []
    assert changed.action is not None


def test_add_change_cancel_and_undo(s: Site, app: Any) -> None:
    added = Changed.model_validate(
        post(
            app,
            "/api/calendar/events",
            {"title": "Dentist check-up", "day": "2026-12-22", "start": "08:45", "end": "09:15"},
        ).json()
    )
    assert added.week.number == 52 and added.event is not None
    assert titles(added.week, "2026-12-22") == ["Dentist check-up"]
    with s.instance.store.session() as session:
        (action,) = session.actions(tool="event.create", limit=5)
    assert action.actor == "user:alex"
    path = f"/api/calendar/events/{added.event}"
    moved = Changed.model_validate(post(app, f"{path}?week=2026-W52", {"start": "10:00"}).json())
    (line,) = [e for d in moved.week.days for e in d.events]
    assert (line.start, line.end) == ("10:00", "10:30")
    cancelled = Changed.model_validate(post(app, f"{path}/cancel?week=2026-W52").json())
    assert [e.state for d in cancelled.week.days for e in d.events] == ["cancelled"]
    back = Changed.model_validate(
        post(app, f"/api/calendar/undo/{cancelled.action}?week=2026-W52").json()
    )
    assert [e.state for d in back.week.days for e in d.events] == ["planned"]
    bad = post(app, "/api/calendar/events", {"title": "", "day": "2026-12-22"})
    assert bad.status_code == 422 and bad.json()["error"]["fields"] == {"title": "missing"}


@pytest.mark.spec("EVT-011.a")
def test_what_is_due_in_the_week(tmp_path: Path) -> None:
    with vat_instance(tmp_path) as v:
        v.rec.claimed.clock.now = WED
        todos, area = v.instance.todos, v.rec.bv
        todos.add("alex", area, "Sign the daycare renewal", "2026-12-11")
        done = todos.add("alex", area, "Call the bank", "2026-12-10")
        from autodo.ports.todos import TodoState

        todos.set_state("alex", done, TodoState.DONE)
        first = v.instance.events.week(Everywhere(), date(2026, 12, 7))
        due = [(c.day.isoformat(), c.title) for d in first for c in d.due]
        assert due == [("2026-12-11", "Sign the daycare renewal")]
        last = v.instance.events.week(Everywhere(), date(2026, 12, 28))
        (vat,) = [c for d in last for c in d.due]
        assert (vat.kind, vat.day, vat.title) == ("vat", date(2026, 12, 31), "Example BV")


@pytest.mark.spec("BRF-020.a")
def test_todays_events(s: Site, app: Any) -> None:
    events, area = s.instance.events, home(s)
    events.add("alex", area, "Parents' evening", "2026-12-09", "16:00", "16:30")
    maybe(s, "Washing machine delivery", "2026-12-09", "13:00", "17:00")
    events.add("alex", area, "Call with Studio Vos", "2026-12-10", "10:00", "11:00")
    today = Today.model_validate(app.get("/api/today").json())
    assert [(e.title, e.state) for e in today.events] == [
        ("Washing machine delivery", "proposed"),
        ("Parents' evening", "planned"),
    ]


@pytest.mark.spec("BRF-020.c")
def test_no_events_today(s: Site, app: Any) -> None:
    s.instance.events.add("alex", home(s), "Call with Studio Vos", "2026-12-10", "10:00", "11:00")
    assert Today.model_validate(app.get("/api/today").json()).events == []


@pytest.mark.spec("BRF-013.c")
def test_events_in_the_outlook(s: Site, app: Any) -> None:
    events, area = s.instance.events, home(s)
    events.add("alex", area, "Museum trip", "2026-12-17")
    maybe(s, "Christmas dinner at school", "2026-12-17", "17:00", "19:00")
    events.add("alex", area, "Parents' evening", "2026-12-09", "16:00", "16:30")
    today = Today.model_validate(app.get("/api/today").json())
    assert [(c.title, c.day, c.kind) for c in today.outlook] == [
        ("Museum trip", date(2026, 12, 17), "event")
    ]
    assert today.outlook[0].event is not None


@pytest.mark.spec("CAL-004.a")
def test_events_in_the_feed(s: Site, app: Any) -> None:
    events, area = s.instance.events, home(s)
    events.add("alex", area, "Parents' evening", "2026-12-09", "16:00", "16:30", "De Regenboog")
    events.add("alex", area, "Museum trip", "2026-12-17")
    maybe(s, "Washing machine delivery", "2026-12-09", "13:00", "17:00")
    token = s.instance.calendar.new_url("alex")
    answer = s.client().get(f"/calendar/{token}.ics")
    calendar = cast(Any, Calendar.from_ical(answer.content))
    found = {str(e["SUMMARY"]): e for e in calendar.walk("VEVENT")}
    assert set(found) == {"Parents' evening", "Museum trip"}
    evening = found["Parents' evening"]
    start, end = evening["DTSTART"].dt, evening["DTEND"].dt
    assert (start.hour, start.minute, end.minute) == (16, 0, 30)
    assert str(start.tzinfo) == "Europe/Amsterdam" or evening["DTSTART"].params["TZID"] == (
        "Europe/Amsterdam"
    )
    assert str(evening["LOCATION"]) == "De Regenboog"
    assert found["Museum trip"]["DTSTART"].dt == date(2026, 12, 17)
    assert [str(z["TZID"]) for z in calendar.walk("VTIMEZONE")] == ["Europe/Amsterdam"]


# ── stays over several days (EVT-013) and what to have at hand (EVT-014) ────
def stay(site: Site, title: str, day: str, last: str) -> int:
    return site.instance.events.add("alex", home(site), title, day, last_day=last)


@pytest.mark.spec("EVT-013.a")
def test_a_stay_over_several_days(s: Site, app: Any) -> None:
    stay(s, "Casa Example, Lisbon", "2026-12-19", "2026-12-26")
    w51 = Week.model_validate(app.get("/api/calendar?week=2026-W51").json())
    w52 = Week.model_validate(app.get("/api/calendar?week=2026-W52").json())
    assert titles(w51, "2026-12-18") == []
    for day in ("2026-12-19", "2026-12-20"):
        (line,) = [e for d in w51.days if d.day.isoformat() == day for e in d.events]
        assert (line.title, line.day, line.last_day) == (
            "Casa Example, Lisbon",
            date(2026, 12, 19),
            date(2026, 12, 26),
        )
    held = [d.day.isoformat() for d in w52.days if d.events]
    assert held == [f"2026-12-{n}" for n in range(21, 27)]


@pytest.mark.spec("EVT-013.b")
def test_wrong_last_days_are_refused(s: Site, app: Any) -> None:
    area = home(s)
    for body in (
        {"title": "Backwards", "day": "2026-12-19", "last_day": "2026-12-18", "area": area},
        {"title": "Too long", "day": "2026-12-01", "last_day": "2027-01-01", "area": area},
        {
            "title": "Timed",
            "day": "2026-12-19",
            "last_day": "2026-12-20",
            "start": "10:00",
            "end": "11:00",
            "area": area,
        },
    ):
        answer = post(app, "/api/calendar/events", body)
        assert answer.status_code == 422, body
        assert list(answer.json()["error"]["fields"]) == ["last_day"]
    assert s.instance.events.events() == []


@pytest.mark.spec("EVT-013.c")
def test_one_event_in_the_feed(s: Site, app: Any) -> None:
    stay(s, "Casa Example, Lisbon", "2026-12-19", "2026-12-26")
    token = s.instance.calendar.new_url("alex")
    calendar = cast(Any, Calendar.from_ical(s.client().get(f"/calendar/{token}.ics").content))
    (found,) = list(calendar.walk("VEVENT"))
    assert str(found["SUMMARY"]) == "Casa Example, Lisbon"
    assert (found["DTSTART"].dt, found["DTEND"].dt) == (date(2026, 12, 19), date(2026, 12, 27))


@pytest.mark.spec("EVT-013.d")
def test_a_stay_on_today(s: Site, app: Any) -> None:
    stay(s, "Hotel De Zwaan, Utrecht", "2026-12-08", "2026-12-10")
    today = Today.model_validate(app.get("/api/today").json())
    (line,) = today.events
    assert (line.title, line.day, line.last_day) == (
        "Hotel De Zwaan, Utrecht",
        date(2026, 12, 8),
        date(2026, 12, 10),
    )
    # Under way, so it is not coming up in the outlook as well.
    assert all(o.title != "Hotel De Zwaan, Utrecht" for o in today.outlook)


FLIGHT = {
    "title": "Flight EX 1693 to Lisbon",
    "day": "2026-12-19",
    "start": "07:05",
    "end": "10:20",
    "note": "Lands at 09:20 Lisbon time.",
    "copy": [
        {"label": "Booking reference", "value": "K7QX2M"},
        {"label": "Seats", "value": "14A to 14D"},
    ],
    "link": "https://airline.example.com/check-in",
    "link_label": "Check in",
}


def flight(site: Site) -> int:
    done = site.instance.assistant.request(
        "event.create", home(site), FLIGHT, "the airline sent the booking"
    )
    assert done.result is not None
    return int(done.result["event_id"])


@pytest.mark.spec("EVT-014.a")
def test_details_kept_and_shown_in_the_api(s: Site, app: Any) -> None:
    event_id = flight(s)
    opened = app.get(f"/api/calendar/events/{event_id}").json()
    assert opened["at_hand"] == {
        "note": "Lands at 09:20 Lisbon time.",
        "copy_values": FLIGHT["copy"],
        "link": "https://airline.example.com/check-in",
        "link_label": "Check in",
    }


@pytest.mark.spec("EVT-014.b")
def test_a_link_that_is_not_a_web_address_is_refused(s: Site, app: Any) -> None:
    from autodo.core.assistant.tools import InvalidInput

    with pytest.raises(InvalidInput, match="link"):
        s.instance.assistant.request(
            "event.create", home(s), FLIGHT | {"link": "javascript:alert(1)"}, "a bad link"
        )
    assert s.instance.events.events() == []


@pytest.mark.spec("EVT-010.b")
def test_shown_in_the_time_zone_set_now(s: Site, app: Any) -> None:
    s.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/London")
    item = s.instance.events.add("alex", home(s), "Night train", "2026-12-09", "23:30", "23:50")
    s.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
    week = Week.model_validate(app.get("/api/calendar?week=2026-W50").json())
    assert titles(week, "2026-12-09") == []
    (shown,) = next(d for d in week.days if d.day == date(2026, 12, 10)).events
    assert (shown.start, shown.end) == ("00:30", "00:50")
    opened = app.get(f"/api/calendar/events/{item}").json()
    assert (opened["event"]["day"], opened["event"]["start"]) == ("2026-12-10", "00:30")
    assert opened["time_zone"] == "Europe/Amsterdam"
    s.clock.now = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
    assert [e.title for e in s.instance.today.events_today()] == ["Night train"]
