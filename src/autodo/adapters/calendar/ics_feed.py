"""iCalendar (RFC 5545) text for the calendar feed and download (CAL-003, CAL-004; design D6).

Written by hand: all-day ``VEVENT`` s with a display alarm, CRLF line ends, lines folded at 75
octets, and text escaped. Nothing but the entry's fields goes in.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from autodo.ports.calendar import CalendarEntry

PRODID = "-//autodo//autodo calendar//EN"
LIMIT = 75


def escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def fold(line: str) -> str:
    """Fold a content line at 75 octets, never inside a UTF-8 character (RFC 5545 3.1)."""
    data = line.encode()
    if len(data) <= LIMIT:
        return line
    parts: list[str] = []
    start, room = 0, LIMIT
    while start < len(data):
        end = min(start + room, len(data))
        while end < len(data) and (data[end] & 0xC0) == 0x80:
            end -= 1
        parts.append(data[start:end].decode())
        start, room = end, LIMIT - 1
    return "\r\n ".join(parts)


def _day(value: date) -> str:
    return value.strftime("%Y%m%d")


def _event(entry: CalendarEntry, stamp: str) -> list[str]:
    trigger = f"-P{entry.alarm_days}D" if entry.alarm_days > 0 else "PT0S"
    return [
        "BEGIN:VEVENT",
        f"UID:{escape(entry.uid)}",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{_day(entry.day)}",
        f"DTEND;VALUE=DATE:{_day(entry.day + timedelta(days=1))}",
        f"SUMMARY:{escape(entry.summary)}",
        f"DESCRIPTION:{escape(f'{entry.scope}: {entry.url}')}",
        f"URL:{entry.url}",
        "TRANSP:TRANSPARENT",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{escape(entry.summary)}",
        f"TRIGGER:{trigger}",
        "END:VALARM",
        "END:VEVENT",
    ]


class IcsFeed:
    """The ``ics_feed`` calendar sink."""

    def render(self, entries: list[CalendarEntry], name: str, stamp: datetime) -> bytes:
        when = stamp.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            f"PRODID:{PRODID}",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH",
            f"X-WR-CALNAME:{escape(name)}",
        ]
        for entry in entries:
            lines += _event(entry, when)
        lines.append("END:VCALENDAR")
        return ("\r\n".join(fold(line) for line in lines) + "\r\n").encode()
