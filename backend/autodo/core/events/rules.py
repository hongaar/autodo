"""What an event may hold, its fingerprint and the weeks it falls in (EVT-001, EVT-003, EVT-010)."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime, time, timedelta
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from autodo.ports.events import AtHand, Event, EventState, When

EVENT_KIND = "event"
TITLE_MAX = 120
PLACE_MAX = 200
SPAN_MAX = 30
"""A last day comes at most this many days after the first (EVT-013)."""
NOTE_MAX = 160
COPY_MAX = 5
LABEL_MAX = 40
VALUE_MAX = 80
LINK_MAX = 200
CREATE, CHANGE, REMOVE = "event.create", "event.change", "event.remove"
CLOCK = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


class EventRejected(Exception):
    """An event that breaks EVT-001 or EVT-010. The message is user-facing; ``field`` names the
    value and ``code`` why, for a screen that holds its own sentences."""

    def __init__(self, message: str, field: str = "event", code: str = "invalid") -> None:
        super().__init__(message)
        self.field = field
        self.code = code


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise EventRejected(f"there is no time zone {name}", "time_zone") from None


def check_title(raw: str) -> str:
    title = " ".join(raw.split())
    if not title:
        raise EventRejected("an event needs a title", "title", "missing")
    if len(title) > TITLE_MAX:
        raise EventRejected(f"a title has at most {TITLE_MAX} characters", "title", "too_long")
    return title


def check_place(raw: str | None) -> str | None:
    place = " ".join((raw or "").split())
    if len(place) > PLACE_MAX:
        raise EventRejected(f"a place has at most {PLACE_MAX} characters", "place", "too_long")
    return place or None


def parse_day(raw: str) -> date:
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        raise EventRejected("a date looks like 2026-12-09", "day") from None


def _moment(raw: str, day: date, tz: ZoneInfo, field: str) -> datetime:
    """``16:00`` on ``day``, or a whole local time ``2026-12-10T09:00``, in ``tz``."""
    text = raw.strip()
    clock = CLOCK.match(text)
    if clock:
        local = datetime.combine(day, time(int(clock[1]), int(clock[2])))
    else:
        try:
            local = datetime.fromisoformat(text)
        except ValueError:
            raise EventRejected("a time looks like 16:00", field) from None
        if local.tzinfo is not None:
            return local.astimezone(tz)
    return local.replace(tzinfo=tz)


def check_when(
    day: str, start: str | None, end: str | None, zone_name: str, last_day: str | None = None
) -> When:
    """An all-day date, maybe to a last day, or a start and an end after it, in ``zone_name``
    (EVT-001, EVT-010, EVT-013)."""
    on = parse_day(day)
    tz = zone(zone_name)
    last = parse_day(last_day) if last_day and last_day.strip() else None
    if last is not None and (start or "").strip():
        raise EventRejected("only an event that lasts all day has a last day", "last_day")
    if last is not None and last <= on:
        raise EventRejected("the last day comes after the first day", "last_day", "too_small")
    if last is not None and (last - on).days > SPAN_MAX:
        raise EventRejected(f"an event lasts at most {SPAN_MAX + 1} days", "last_day", "too_large")
    if not (start or "").strip():
        if (end or "").strip():
            raise EventRejected("an event with an end time needs a start time", "start", "missing")
        return When(on, zone=zone_name, last=last)
    starts = _moment(str(start), on, tz, "start")
    ends = _moment(str(end), on, tz, "end") if (end or "").strip() else starts + timedelta(hours=1)
    if ends <= starts:
        raise EventRejected("an event ends after it starts", "end", "too_small")
    return When(starts.date(), starts, ends, zone_name)


def in_zone(when: When, zone_name: str) -> When:
    """The same moment on the clock of ``zone_name``; an all-day event keeps its days (EVT-010)."""
    if when.starts_at is None or when.ends_at is None:
        return when
    tz = zone(zone_name)
    starts = when.starts_at.astimezone(tz)
    return When(starts.date(), starts, when.ends_at.astimezone(tz), zone_name)


def _text(raw: object, name: str, field: str, limit: int) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise EventRejected(f"{name} is not text", field)
    text = " ".join(raw.split())
    if len(text) > limit:
        raise EventRejected(f"{name} has at most {limit} characters", field, "too_long")
    return text or None


def _link(raw: object) -> str | None:
    """A web address the person may open: ``http`` or ``https`` with a host (EVT-014.b)."""
    text = _text(raw, "the link", "link", LINK_MAX)
    if text is None:
        return None
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise EventRejected("the link is not a web address (http or https)", "link")
    return text


def _copy(raw: object) -> tuple[tuple[str, str], ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise EventRejected("the values to copy are not a list", "copy")
    entries: list[Any] = list(raw)  # pyright: ignore[reportUnknownArgumentType]
    if len(entries) > COPY_MAX:
        raise EventRejected(f"an event has at most {COPY_MAX} values to copy", "copy", "too_long")
    found: list[tuple[str, str]] = []
    for entry in entries:
        pair: Mapping[str, Any] = entry if isinstance(entry, Mapping) else {}  # pyright: ignore[reportUnknownVariableType]
        label = _text(pair.get("label"), "a value's label", "copy", LABEL_MAX)
        value = _text(pair.get("value"), "a value", "copy", VALUE_MAX)
        if not label or not value:
            raise EventRejected("a value to copy needs a label and a value", "copy", "missing")
        found.append((label, value))
    return tuple(found)


AT_HAND_FIELDS = ("note", "copy", "link", "link_label")


def _note(raw: object) -> str | None:
    return _text(raw, "the note", "note", NOTE_MAX)


def _link_label(raw: object) -> str | None:
    return _text(raw, "the link's label", "link_label", LABEL_MAX)


_CHECKS: dict[str, Callable[[object], object]] = {
    "note": _note,
    "copy": _copy,
    "link": _link,
    "link_label": _link_label,
}
AT_HAND_SCHEMA: dict[str, Any] = {
    "note": {"type": "string", "maxLength": NOTE_MAX},
    "copy": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "maxLength": LABEL_MAX},
                "value": {"type": "string", "maxLength": VALUE_MAX},
            },
            "required": ["label", "value"],
            "additionalProperties": False,
        },
        "maxItems": COPY_MAX,
    },
    "link": {"type": "string", "maxLength": LINK_MAX, "pattern": "^https?://[^\\s/]+"},
    "link_label": {"type": "string", "maxLength": LABEL_MAX},
}
"""What to have at hand, as properties of a JSON schema, for the event tools and the extraction."""


def check_at_hand(raw: Mapping[str, Any]) -> AtHand:
    """A note, values to copy and a link, checked; the first wrong one is refused by name."""
    return AtHand(
        note=_note(raw.get("note")),
        copy=_copy(raw.get("copy")),
        link=_link(raw.get("link")),
        link_label=_link_label(raw.get("link_label")),
    )


def clean_at_hand(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Only what passes its check; a wrong value is left out on its own (MTR-040.b)."""
    kept: dict[str, Any] = {}
    for name in AT_HAND_FIELDS:
        value = raw.get(name)
        if value is None or value in ("", []):
            continue
        if name == "copy" and isinstance(value, list):
            good: list[Any] = []
            entries: list[Any] = list(value)  # pyright: ignore[reportUnknownArgumentType]
            for entry in entries:
                try:
                    _copy([entry])
                except EventRejected:
                    continue
                good.append(entry)
            value = good[:COPY_MAX]
            if not value:
                continue
        try:
            _CHECKS[name](value)
        except EventRejected:
            continue
        kept[name] = value
    if "link" not in kept:
        kept.pop("link_label", None)
    return kept


def at_hand_inputs(at_hand: AtHand) -> dict[str, Any]:
    """An ``AtHand`` as the tools' inputs."""
    found: dict[str, Any] = {}
    if at_hand.note:
        found["note"] = at_hand.note
    if at_hand.copy:
        found["copy"] = [{"label": k, "value": v} for k, v in at_hand.copy]
    if at_hand.link:
        found["link"] = at_hand.link
        if at_hand.link_label:
            found["link_label"] = at_hand.link_label
    return found


def with_own_time(at_hand: Mapping[str, Any], own: When) -> dict[str, Any]:
    """What to have at hand, its note led by the time as the source wrote it: ``17:15 Amsterdam``
    (MTR-055)."""
    assert own.starts_at is not None  # noqa: S101 - only a timed event has a time of its own
    note = f"{own.starts_at:%H:%M} {own.zone.rsplit('/', 1)[-1].replace('_', ' ')}"
    if at_hand.get("note"):
        note += f" · {at_hand['note']}"
    if len(note) > NOTE_MAX:
        note = note[: NOTE_MAX - 1].rstrip() + "…"
    return {**at_hand, "note": note}


def normalise(title: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", title.casefold()).split())


def fingerprint(source_item: int, title: str, when: When) -> str:
    """One event per happening of a source (EVT-003)."""
    start = when.starts_at.isoformat() if when.starts_at is not None else when.day.isoformat()
    raw = f"{source_item}|{normalise(title)}|{start}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def week_of(year: int, week: int) -> date:
    """The Monday of ISO week ``week`` of ``year``."""
    try:
        return date.fromisocalendar(year, week, 1)
    except ValueError:
        raise EventRejected("there is no such week", "week") from None


MATCH_DAYS = 14


def same_happening(events: Iterable[Event], title: str, day: date) -> Event | None:
    """The live event that a later source moves or cancels: the same title within 14 days of its
    start (EVT-005)."""
    wanted = normalise(title)
    close = [
        e
        for e in events
        if e.state is not EventState.DISMISSED
        and normalise(e.title) == wanted
        and abs((e.when.day - day).days) <= MATCH_DAYS
    ]
    return min(close, key=lambda e: abs((e.when.day - day).days), default=None)


WORD_MIN = 5
"""A word this long, found in the other title or place, ties two events together (EVT-015)."""


def _words(text: str | None) -> set[str]:
    return {w for w in normalise(text or "").split() if len(w) >= WORD_MIN}


def _related(one: str | None, other: str | None) -> bool:
    """A long word of one inside the other, either way: ``Afspraak tandartspraktijk`` and
    ``Tandartsafspraak Zeist`` share ``afspraak``, compounds included (EVT-015)."""
    a, b = normalise(one or ""), normalise(other or "")
    return any(w in b for w in _words(a)) or any(w in a for w in _words(b))


def already_there(
    events: Iterable[Event], title: str, place: str | None, when: When
) -> Event | None:
    """The event a source names again, a reminder or a second confirmation: a planned, Maybe or
    dismissed event at the same start (an all-day one: the same day) whose title is related, or,
    when timed, whose place is (EVT-015)."""
    for e in events:
        if e.state is EventState.CANCELLED or e.when.all_day != when.all_day:
            continue
        if when.all_day:
            if e.when.day == when.day and _related(e.title, title):
                return e
        elif e.when.starts_at == when.starts_at and (
            _related(e.title, title) or (place and e.place and _related(e.place, place))
        ):
            return e
    return None
