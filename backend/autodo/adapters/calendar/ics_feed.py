"""iCalendar (RFC 5545) text for the calendar feed and download (CAL-003, CAL-004; design D6).

Written by hand: all-day ``VEVENT`` s with a display alarm, timed events in their own zone with a
``VTIMEZONE``, CRLF line ends, lines folded at 75 octets, and text escaped. Nothing but the
entry's fields goes in.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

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


def _local(moment: datetime) -> str:
    return moment.strftime("%Y%m%dT%H%M%S")


def _offset(delta: timedelta | None) -> str:
    seconds = int((delta or timedelta()).total_seconds())
    sign = "-" if seconds < 0 else "+"
    hours, rest = divmod(abs(seconds), 3600)
    return f"{sign}{hours:02d}{rest // 60:02d}"


def _transitions(tz: ZoneInfo, year: int) -> list[tuple[datetime, timedelta, timedelta]]:
    """The moments in ``year`` the zone's offset changes: (local time before, from, to)."""
    found: list[tuple[datetime, timedelta, timedelta]] = []
    moment = datetime(year, 1, 1, tzinfo=UTC)
    end = datetime(year + 1, 1, 1, tzinfo=UTC)
    before = moment.astimezone(tz).utcoffset()
    step = timedelta(hours=1)
    while moment < end:
        nxt = moment + step
        after = nxt.astimezone(tz).utcoffset()
        if after != before and before is not None and after is not None:
            found.append(((nxt + before).replace(tzinfo=None), before, after))
            before = after
        moment = nxt
    return found


def timezone_lines(name: str, years: set[int]) -> list[str]:
    """A ``VTIMEZONE`` with the zone's offsets in ``years`` (RFC 5545 3.6.5)."""
    tz = ZoneInfo(name)
    lines = ["BEGIN:VTIMEZONE", f"TZID:{name}"]
    parts: list[str] = []
    for year in sorted(years):
        for local, before, after in _transitions(tz, year):
            kind = "DAYLIGHT" if after > before else "STANDARD"
            parts += [
                f"BEGIN:{kind}",
                f"DTSTART:{_local(local)}",
                f"TZOFFSETFROM:{_offset(before)}",
                f"TZOFFSETTO:{_offset(after)}",
                f"END:{kind}",
            ]
    if not parts:
        offset = _offset(datetime(min(years), 1, 1, tzinfo=tz).utcoffset())
        parts = [
            "BEGIN:STANDARD",
            "DTSTART:19700101T000000",
            f"TZOFFSETFROM:{offset}",
            f"TZOFFSETTO:{offset}",
            "END:STANDARD",
        ]
    return [*lines, *parts, "END:VTIMEZONE"]


def _when(entry: CalendarEntry) -> list[str]:
    if entry.starts_at is None or entry.ends_at is None or entry.zone is None:
        return [
            f"DTSTART;VALUE=DATE:{_day(entry.day)}",
            f"DTEND;VALUE=DATE:{_day((entry.last_day or entry.day) + timedelta(days=1))}",
        ]
    tz = ZoneInfo(entry.zone)
    return [
        f"DTSTART;TZID={entry.zone}:{_local(entry.starts_at.astimezone(tz))}",
        f"DTEND;TZID={entry.zone}:{_local(entry.ends_at.astimezone(tz))}",
    ]


def _event(entry: CalendarEntry, stamp: str) -> list[str]:
    lines = [
        "BEGIN:VEVENT",
        f"UID:{escape(entry.uid)}",
        f"DTSTAMP:{stamp}",
        *_when(entry),
        f"SUMMARY:{escape(entry.summary)}",
    ]
    if entry.place:
        lines.append(f"LOCATION:{escape(entry.place)}")
    lines += [
        f"DESCRIPTION:{escape(f'{entry.scope}: {entry.url}')}",
        f"URL:{entry.url}",
        "TRANSP:TRANSPARENT" if entry.alarm_days is not None else "TRANSP:OPAQUE",
    ]
    if entry.alarm_days is not None:
        trigger = f"-P{entry.alarm_days}D" if entry.alarm_days > 0 else "PT0S"
        lines += [
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{escape(entry.summary)}",
            f"TRIGGER:{trigger}",
            "END:VALARM",
        ]
    return [*lines, "END:VEVENT"]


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
        zones: dict[str, set[int]] = {}
        for entry in entries:
            if entry.zone is not None and entry.starts_at is not None:
                zones.setdefault(entry.zone, set()).add(entry.day.year)
        for zone, years in sorted(zones.items()):
            lines += timezone_lines(zone, years)
        for entry in entries:
            lines += _event(entry, when)
        lines.append("END:VCALENDAR")
        return ("\r\n".join(fold(line) for line in lines) + "\r\n").encode()
