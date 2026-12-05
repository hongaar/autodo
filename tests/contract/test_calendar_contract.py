"""The ``ics_feed`` calendar sink writes valid RFC 5545 text and nothing else (design D6)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from autodo.adapters.calendar.ics_feed import IcsFeed, fold
from autodo.ports.calendar import CalendarEntry, CalendarSink
from tests.fixtures.ics import events

STAMP = datetime(2027, 2, 10, 9, 0, tzinfo=UTC)


def entry(summary: str, alarm: int = 3) -> CalendarEntry:
    return CalendarEntry(
        "todo-1@instance",
        date(2027, 2, 15),
        summary,
        "Household",
        "https://autodo.example.com/todos/1",
        alarm,
    )


def test_it_is_a_calendar_sink() -> None:
    sink: CalendarSink = IcsFeed()
    assert sink.render([], "autodo", STAMP).startswith(b"BEGIN:VCALENDAR\r\n")


def test_lines_end_in_crlf_and_fold_at_75_octets() -> None:
    long = "Renew the parking permit; also ask, kindly, about €uro prices " * 4
    data = IcsFeed().render([entry(long)], "autodo", STAMP)
    assert data.endswith(b"END:VCALENDAR\r\n")
    assert b"\n" not in data.replace(b"\r\n", b"")
    assert all(len(line) <= 75 for line in data.split(b"\r\n"))
    (event,) = events(data)
    assert event.summary == long


def test_fold_never_splits_a_character() -> None:
    folded = fold("SUMMARY:" + "€" * 40)
    for piece in folded.split("\r\n "):
        assert len(piece.encode()) <= 75


def test_all_day_events_with_an_alarm_and_nothing_more() -> None:
    data = IcsFeed().render([entry("Pay the plumber"), entry("Today", 0)], "autodo", STAMP)
    first, second = events(data)
    assert (first.start, first.end) == (date(2027, 2, 15), date(2027, 2, 16))
    assert first.alarms == (-timedelta(days=3),)
    assert second.alarms == (timedelta(0),)
    assert first.keys == {
        "UID", "DTSTAMP", "DTSTART", "DTEND", "SUMMARY", "DESCRIPTION", "URL", "TRANSP"
    }  # fmt: skip
