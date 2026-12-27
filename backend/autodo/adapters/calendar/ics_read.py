"""Reading the calendar files of a mail (MTR-059, MTR-060): an invitation, a booking, a change.

Only on this computer, with ``icalendar``. The files come from anyone, so whatever does not read is
left out on its own: one event, or the whole file.
"""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from itertools import islice
from typing import Any, cast
from zoneinfo import ZoneInfo

from dateutil.rrule import rrule, rrulestr
from icalendar import Calendar

from autodo.core.events import rules
from autodo.core.events.extract import CANCELLED, MOVED, NEW, Found
from autodo.core.events.files import calendar_note
from autodo.ports.events import FileRef

log = logging.getLogger(__name__)

SIZE_MAX = 1_000_000
EVENTS_MAX = 20
AHEAD = timedelta(days=800)
"""How far ahead the next date of a repeating event is looked for."""
ANSWERS = frozenset({"REPLY", "REFRESH", "COUNTER", "DECLINECOUNTER"})
"""What a guest sends to the organiser: never an event of its own."""
REPEATS = frozenset({"DAILY", "WEEKLY", "MONTHLY", "YEARLY"})
MEETING = ("X-GOOGLE-CONFERENCE", "X-MICROSOFT-SKYPETEAMSMEETINGURL")
MEETING_LINK = re.compile(
    r"https://(?:[\w-]+\.)*(?:meet\.google\.com|teams\.microsoft\.com|teams\.live\.com|zoom\.us"
    r"|webex\.com|whereby\.com|meet\.jit\.si)/[^\s<>\"']+"
)
UNREADABLE = (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError)

Moment = date | datetime


@dataclass(frozen=True, slots=True)
class Reading:
    """What a mail's calendar files are read against."""

    zone: str
    """The instance's time zone, for times that name none."""
    sent: datetime
    """The mail's date: a repeating event is on its first date from then on."""
    title: str
    """The title of an event without one: the mail's subject."""
    language: str = "en"


def read(files: Iterable[bytes], reading: Reading) -> list[Found]:
    """The events of a mail's calendar files, by start, each id once, at most twenty."""
    found: dict[str, Found] = {}
    for data in files:
        for entry in _file(data, reading):
            key = entry.file.uid if entry.file else f"{entry.title}|{entry.day}|{entry.start}"
            known = found.get(key)
            if known is None or _sequence(known) < _sequence(entry):
                found[key] = entry
    return sorted(found.values(), key=lambda e: (e.day, e.start or ""))[:EVENTS_MAX]


def _sequence(entry: Found) -> int:
    return entry.file.sequence if entry.file else 0


def _file(data: bytes, reading: Reading) -> list[Found]:
    if len(data) > SIZE_MAX:
        return []
    try:
        calendar = cast(Any, Calendar.from_ical(data))
        method = str(calendar.get("METHOD") or "").strip().upper()
        entries = list(calendar.walk("VEVENT"))
    except UNREADABLE as exc:
        log.info("a calendar file could not be read: %s", type(exc).__name__)
        return []
    if method in ANSWERS:
        return []
    moved: dict[str, list[Moment]] = {}
    for e in entries:
        try:
            if "RECURRENCE-ID" in e:
                moved.setdefault(str(e.get("UID") or ""), []).append(e["RECURRENCE-ID"].dt)
        except UNREADABLE:
            continue
    found: list[Found] = []
    for e in entries:
        try:
            found.append(_event(e, method, moved.get(str(e.get("UID") or ""), []), reading))
        except UNREADABLE as exc:
            log.info("an event of a calendar file was left out: %s", type(exc).__name__)
    return found


def _event(e: Any, method: str, moved: Sequence[Moment], reading: Reading) -> Found:
    starts = _placed(e["DTSTART"].dt, reading.zone)
    ends = _end(e, starts, reading.zone)
    one_date = "RECURRENCE-ID" in e
    repeats: str | None = None
    if "RRULE" in e and not one_date:
        repeats = _frequency(e)
        first = _next(e, starts, moved, reading)
        ends = None if ends is None else _shifted(ends, starts, first)
        starts = first
    sequence = int(e.get("SEQUENCE") or 0)
    if method == "CANCEL" or str(e.get("STATUS") or "").upper() == "CANCELLED":
        change = CANCELLED
    else:
        change = MOVED if sequence > 0 else NEW
    place = " ".join(str(e.get("LOCATION") or "").split())
    web = place if place.startswith(("http://", "https://")) else ""
    entry = Found(
        title=_cut(str(e.get("SUMMARY") or ""), rules.TITLE_MAX)
        or _cut(reading.title, rules.TITLE_MAX),
        day="",
        start=None,
        end=None,
        place=None if web else _cut(place, rules.PLACE_MAX) or None,
        change=change,
        confidence_pm=0 if _unknown_zone(e["DTSTART"]) else 1000,
        todo=None,
        at_hand=rules.clean_at_hand(
            {
                "note": calendar_note(_organiser(e), repeats, reading.language),
                "link": _link(e, web),
            }
        ),
        file=_ref(e, sequence, change, reading.zone),
    )
    rules.check_title(entry.title)
    entry = _timed(entry, starts, ends, reading.zone)
    rules.check_when(
        entry.day, entry.start, entry.end, entry.time_zone or reading.zone, entry.last_day
    )
    return entry


def _timed(entry: Found, starts: Moment, ends: Moment | None, zone: str) -> Found:
    if not isinstance(starts, datetime):
        last = ends - timedelta(days=1) if ends is not None else starts
        return replace(
            entry,
            day=starts.isoformat(),
            last_day=last.isoformat() if last > starts else None,
        )
    # An end that is not after the start is left out later on (EVT-016).
    until = ends.isoformat() if isinstance(ends, datetime) and ends > starts else None
    own = getattr(starts.tzinfo, "key", zone)
    return replace(
        entry, day=starts.date().isoformat(), start=starts.isoformat(), end=until, time_zone=own
    )


def _placed(moment: Moment, zone: str) -> Moment:
    """A time in a time zone with a name keeps it; any other is put on the instance's clock."""
    if not isinstance(moment, datetime):
        return moment
    if moment.tzinfo is None:
        return moment.replace(tzinfo=ZoneInfo(zone))
    if getattr(moment.tzinfo, "key", "UTC") in ("UTC", "Etc/UTC", "GMT"):
        return moment.astimezone(ZoneInfo(zone))
    return moment


def _unknown_zone(prop: Any) -> bool:
    """A time that names a time zone nobody knows: its event is a Maybe."""
    moment = prop.dt
    return isinstance(moment, datetime) and moment.tzinfo is None and "TZID" in prop.params


def _end(e: Any, starts: Moment, zone: str) -> Moment | None:
    if "DTEND" in e:
        end = _placed(e["DTEND"].dt, zone)
        return end if isinstance(end, datetime) == isinstance(starts, datetime) else None
    if "DURATION" in e:
        return starts + e["DURATION"].dt
    return None


def _shifted(ends: Moment, starts: Moment, first: Moment) -> Moment:
    return first + (ends - starts)  # type: ignore[operator]


def _frequency(e: Any) -> str:
    rule = e["RRULE"]
    often = str((rule.get("FREQ") or [""])[0]).upper()
    every = int((rule.get("INTERVAL") or [1])[0])
    return often if often in REPEATS and every == 1 else "OTHER"


def _instant(moment: Moment, zone: str) -> datetime:
    """A date or time to compare with, a date at midnight."""
    if isinstance(moment, datetime):
        placed = _placed(moment, zone)
        assert isinstance(placed, datetime)  # noqa: S101 - a time stays a time
        return placed.astimezone(UTC)
    return datetime.combine(moment, time(), UTC)


def _next(e: Any, starts: Moment, moved: Sequence[Moment], reading: Reading) -> Moment:
    """The first date of a repeating event on or after the mail's, without the dates that were
    taken out or moved; its very first date when none is left (MTR-060)."""
    rule = e["RRULE"]
    if str((rule.get("FREQ") or [""])[0]).upper() not in REPEATS:
        return starts
    timed = isinstance(starts, datetime)
    begin = starts if timed else datetime.combine(starts, time())
    assert isinstance(begin, datetime)  # noqa: S101 - a date became a time above
    try:
        dates = rrulestr(rule.to_ical().decode(), dtstart=begin)
    except ValueError:
        return starts
    if not isinstance(dates, rrule):
        return starts
    sent = reading.sent.astimezone(ZoneInfo(reading.zone))
    limit = max(begin, sent if timed else datetime.combine(sent.date(), time())) + AHEAD
    until = cast("datetime | None", getattr(dates, "_until", None))
    count = cast("int | None", getattr(dates, "_count", None))
    dates = dates.replace(count=None, until=limit if until is None else min(until, limit))
    out = {_instant(m, reading.zone) for m in (*moved, *_left_out(e))}
    for one in islice(dates, count):
        day = one.date()
        if day < sent.date() or _instant(one if timed else day, reading.zone) in out:
            continue
        return one if timed else day
    return starts


def _left_out(e: Any) -> list[Moment]:
    raw: Any = e.get("EXDATE")
    if raw is None:
        return []
    lists = cast("list[Any]", raw if isinstance(raw, list) else [raw])
    return [d.dt for one in lists for d in one.dts]


def _ref(e: Any, sequence: int, change: str, zone: str) -> FileRef | None:
    uid = str(e.get("UID") or "").strip()
    if not uid:
        return None
    if "RECURRENCE-ID" in e:
        uid += f"|{_instant(e['RECURRENCE-ID'].dt, zone).isoformat()}"
    if change == CANCELLED:
        return FileRef(uid, sequence, CANCELLED)
    said = [
        f"{name}={e[name].to_ical()!r}"
        for name in ("DTSTART", "DTEND", "DURATION", "RRULE", "LOCATION")
        if name in e
    ]
    said += [f"{name}={e[name].params.to_ical()!r}" for name in ("DTSTART", "DTEND") if name in e]
    said += sorted(d.isoformat() for d in _left_out(e))
    return FileRef(uid, sequence, hashlib.sha256("|".join(said).encode()).hexdigest()[:32])


def _organiser(e: Any) -> str | None:
    who = e.get("ORGANIZER")
    if who is None:
        return None
    name = str(who.params.get("CN") or "").strip().strip('"')
    return name or re.sub(r"^mailto:", "", str(who), flags=re.IGNORECASE).strip() or None


def _link(e: Any, place: str) -> str | None:
    for name in MEETING:
        if name in e:
            return str(e[name]).strip()
    if place:
        return place
    words = MEETING_LINK.search(str(e.get("DESCRIPTION") or ""))
    return words[0] if words else str(e.get("URL") or "").strip() or None


def _cut(raw: str, limit: int) -> str:
    text = " ".join(raw.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"
