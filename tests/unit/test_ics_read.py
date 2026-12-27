"""Calendar files: time zones, links, repeats and files that are wrong (MTR-059, MTR-060)."""

from __future__ import annotations

from datetime import UTC, datetime
from email.message import EmailMessage
from typing import Any

import pytest

from autodo.adapters.calendar.ics_read import EVENTS_MAX, Reading, read
from autodo.core.events.extract import CANCELLED, Found
from autodo.core.mail import parse
from tests.fixtures.synthetic.ics import AMSTERDAM, calendar, event, invitation

READING = Reading("Europe/Amsterdam", datetime(2027, 1, 12, 9, tzinfo=UTC), "The subject")
ZONE = (
    "BEGIN:VTIMEZONE\nTZID:Office\nBEGIN:STANDARD\nDTSTART:19700101T000000\n"
    "TZOFFSETFROM:+0300\nTZOFFSETTO:+0300\nEND:STANDARD\nEND:VTIMEZONE\n"
)


def _one(*lines: str, title: str = "Visit", **more: Any) -> Found:
    (found,) = read([invitation(title, *lines, uid="one", **more)], READING)
    return found


@pytest.mark.parametrize(
    ("line", "start", "zone"),
    [
        ("DTSTART:20270201T080000Z", "2027-02-01T09:00:00+01:00", "Europe/Amsterdam"),
        ("DTSTART:20270201T080000", "2027-02-01T08:00:00+01:00", "Europe/Amsterdam"),
        (
            "DTSTART;TZID=America/New_York:20270201T080000",
            "2027-02-01T08:00:00-05:00",
            "America/New_York",
        ),
        (
            "DTSTART;TZID=GMT Standard Time:20270201T080000",
            "2027-02-01T08:00:00+00:00",
            "Europe/London",
        ),
    ],
)
def test_time_zones(line: str, start: str, zone: str) -> None:
    found = _one(line)
    assert (found.start, found.time_zone, found.confidence_pm) == (start, zone, 1000)


def test_a_time_zone_defined_in_the_file() -> None:
    data = calendar(event("Visit", "DTSTART;TZID=Office:20270201T080000"), zones=ZONE)
    (found,) = read([data], READING)
    assert (found.start, found.time_zone) == ("2027-02-01T06:00:00+01:00", "Europe/Amsterdam")


def test_a_time_zone_nobody_knows_is_a_maybe() -> None:
    assert _one("DTSTART;TZID=Mars/Base:20270201T080000").confidence_pm == 0


def test_a_duration_and_no_end() -> None:
    timed = _one(f"DTSTART{AMSTERDAM}:20270201T080000", "DURATION:PT45M")
    assert timed.end == "2027-02-01T08:45:00+01:00"
    assert _one(f"DTSTART{AMSTERDAM}:20270201T080000").end is None
    assert _one("DTSTART;VALUE=DATE:20270201").last_day is None


def test_a_meeting_link_and_a_place() -> None:
    start = "DTSTART:20270201T080000Z"
    meet = "https://meet.google.com/abc-defg-hij"
    found = _one(
        start, f"DESCRIPTION:Join here: {meet} and bring tea", "LOCATION:Room 2\\, Utrecht"
    )
    assert (found.place, (found.at_hand or {}).get("link")) == ("Room 2, Utrecht", meet)
    online = _one(start, "LOCATION:https://video.example.com/room")
    assert online.place is None
    assert (online.at_hand or {}).get("link") == "https://video.example.com/room"
    assert "link" not in (_one(start, "URL:javascript:alert(1)").at_hand or {})


def test_a_title_that_is_missing_or_long() -> None:
    assert _one("DTSTART:20270201T080000Z", title="").title == "The subject"
    assert len(_one("DTSTART:20270201T080000Z", title="long " * 60).title) == 120


def test_cancelled_by_its_status() -> None:
    assert _one("DTSTART:20270201T080000Z", "STATUS:CANCELLED").change == CANCELLED


@pytest.mark.parametrize(
    ("rule", "day"),
    [
        ("FREQ=WEEKLY;UNTIL=20270301T000000Z", "2027-01-18"),
        ("FREQ=WEEKLY;COUNT=2", "2027-01-04"),  # over before the mail: its very first date
        ("FREQ=MONTHLY;BYDAY=1MO", "2027-02-01"),
        ("FREQ=SECONDLY", "2027-01-04"),
        ("FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=30", "2027-01-04"),
    ],
)
def test_the_next_date_of_a_rule(rule: str, day: str) -> None:
    assert _one("DTSTART:20270104T080000Z", f"RRULE:{rule}").day == day


def test_a_repeating_day_and_one_date_of_it_moved() -> None:
    series = event("Market", "DTSTART;VALUE=DATE:20270113", "RRULE:FREQ=WEEKLY", uid="m")
    moved = event(
        "Market", "RECURRENCE-ID;VALUE=DATE:20270113", "DTSTART;VALUE=DATE:20270114", uid="m"
    )
    found = read([calendar(series, moved)], READING)
    assert [f.day for f in found] == ["2027-01-14", "2027-01-20"]


def test_a_wrong_event_costs_only_itself_and_twenty_at_most() -> None:
    good = [event("Match", f"DTSTART:202702{d:02}T080000Z", uid=f"m{d}") for d in range(1, 28)]
    wrong = [event("Match", "DTSTART:soon", uid="w"), event("No start", uid="n")]
    found = read([calendar(*wrong, *good)], READING)
    assert len(found) == EVENTS_MAX
    assert found[0].day == "2027-02-01"


@pytest.mark.parametrize("data", [b"", b"hello", b"\xff\xfe\x00", b"BEGIN:VCALENDAR\r\n"])
def test_a_file_that_is_not_a_calendar(data: bytes) -> None:
    assert read([data], READING) == []


def test_the_calendar_parts_of_a_mail() -> None:
    data = invitation("Visit", "DTSTART:20270201T080000Z", uid="one")
    mail = EmailMessage()
    mail["Subject"] = "Invitation"
    mail.set_content("You are invited.")
    mail.add_alternative(data.decode(), subtype="calendar", params={"method": "REQUEST"})
    mail.add_attachment(data, maintype="application", subtype="octet-stream", filename="Invite.ICS")
    mail.add_attachment(b"other", maintype="text", subtype="x-other", filename="notes.txt")
    parts = parse.calendars(mail.as_bytes())
    assert len(read(parts, READING)) == 1
