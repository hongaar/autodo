"""Events in the answers of the extraction workloads (MTR-031, MTR-032, ARC-031).

Core: the schema of an event in an answer, reading it back, and whether a mail's summary names a
date. No mail, document or storage code.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from autodo.core.events.rules import (
    AT_HAND_SCHEMA,
    EventRejected,
    check_place,
    check_title,
    clean_at_hand,
    parse_day,
    zone,
)
from autodo.ports.events import FileRef

MAX_EVENTS = 3
NEW, MOVED, CANCELLED = "new", "moved", "cancelled"
CHANGES = (NEW, MOVED, CANCELLED)

WRITTEN_AT_HAND_SCHEMA: dict[str, Any] = {
    "note": {"type": "string"},
    "copy": {
        "type": "array",
        "items": AT_HAND_SCHEMA["copy"]["items"]
        | {"properties": {"label": {"type": "string"}, "value": {"type": "string"}}},
    },
    "link": {"type": "string"},
    "link_label": {"type": "string"},
}
"""What to have at hand as a model writes it: checked one by one afterwards, and a wrong value is
left out on its own (MTR-040.b)."""

EVENT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "day": {"type": "string"},
        "last_day": {"type": "string"},
        "start": {"type": "string"},
        "end": {"type": "string"},
        "time_zone": {"type": "string"},
        "place": {"type": "string"},
        "change": {"type": "string", "enum": list(CHANGES)},
        "todo": {"type": "integer"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        **WRITTEN_AT_HAND_SCHEMA,
    },
    "required": ["title", "day", "start", "end", "change", "confidence"],
}
EVENTS_SCHEMA: dict[str, Any] = {
    "type": "array",
    "minItems": 0,
    "maxItems": MAX_EVENTS,
    "items": EVENT_SCHEMA,
}

INSTRUCTIONS = (
    "Also list the `events` it names, zero to three: appointments, meetings, deliveries, "
    "trips and other things that happen at a set date, also when the {source} only reminds of one. "
    "Each has a short title, its `day` (YYYY-MM-DD), its `start` and `end` as HH:MM, just as the "
    "{source} writes them, or both empty for an event that lasts all day; when only the start is "
    "given, leave `end` empty. Give the `time_zone` of those times as an IANA name like "
    "`Europe/Amsterdam` when the {source} names one ('CET', 'London time') or, for a flight or "
    "train, that of the place of departure, else leave it empty. Give its `place` when given, and "
    "a `confidence` from 0 to 1. Read "
    "relative dates like 'next Tuesday' against the date of the {source}. Set `change` to "
    "`new`, or to `moved` or `cancelled` when it moves or cancels an event named earlier, with "
    "that event's title. A due date is not an event. When a todo prepares for an event, give "
    "the todo's position in `todos` (from 0) as the event's `todo`. A stay, holiday or car hire "
    "lasts all day from its `day` to its `last_day`. Give each event what to have at hand on the "
    "day: a short `note` (when to be there, what to bring, an arrival in local time), `copy` with "
    "up to five values to copy, each a `label` and a `value` (a booking reference, flight or train "
    "number, seats, a tracking or pick-up code), and one web `link` with its `link_label` (check "
    "in, manage the booking, track the parcel). A flight or train is one event per leg, with "
    "times in the time of departure and the arrival's local time in the note. A title holds no "
    "codes."
)


@dataclass(frozen=True, slots=True)
class Found:
    """One event of an answer, checked."""

    title: str
    day: str
    start: str | None
    end: str | None
    place: str | None
    change: str
    confidence_pm: int
    todo: int | None
    last_day: str | None = None
    at_hand: Mapping[str, Any] | None = None
    """What to have at hand, as the tools' inputs; wrong values left out (MTR-040.b)."""
    time_zone: str | None = None
    """The time zone the source names for its times (MTR-055)."""
    file: FileRef | None = None
    """What a calendar file knows it by (EVT-017)."""


def _time_zone(raw: object) -> str | None:
    """A time zone that exists; a wrong one is left out on its own."""
    name = str(raw or "").strip()
    try:
        return zone(name).key if name else None
    except EventRejected:
        return None


def _per_mille(confidence: float) -> int:
    """A confidence from 0 to 1; one above 1 is a percentage (LLM-015)."""
    return round(confidence * (10 if confidence > 1 else 1000))


def found_events(output: Mapping[str, Any], answer_pm: int) -> list[Found]:
    """The events of an answer that are well formed, in order, at most three. One without its
    own confidence has the answer's."""
    raw = output.get("events")
    listed: list[Any] = raw if isinstance(raw, list) else []  # pyright: ignore[reportUnknownVariableType]
    kept: list[Found] = []
    for entry in listed:
        if len(kept) >= MAX_EVENTS or not isinstance(entry, dict):
            continue
        e: dict[str, Any] = entry  # pyright: ignore[reportUnknownVariableType]
        try:
            title = check_title(str(e.get("title") or ""))
            day = parse_day(str(e.get("day") or "")).isoformat()
            place = check_place(str(e.get("place") or ""))
            last = str(e.get("last_day") or "").strip()
            last_day = parse_day(last).isoformat() if last and last != day else None
        except EventRejected:
            continue
        own = e.get("confidence")
        pm = _per_mille(own) if isinstance(own, int | float) else answer_pm
        change = str(e.get("change") or NEW)
        todo = e.get("todo")
        kept.append(
            Found(
                title,
                day,
                str(e.get("start") or "").strip() or None,
                str(e.get("end") or "").strip() or None,
                place,
                change if change in CHANGES else NEW,
                pm,
                todo if isinstance(todo, int) and not isinstance(todo, bool) else None,
                last_day,
                clean_at_hand(e),
                _time_zone(e.get("time_zone")),
            )
        )
    return kept


_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december|"
    "januari|februari|maart|mei|juni|juli|augustus|oktober"
)
_SHORT = "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|okt|nov|dec|mrt"
_DAYS = (
    "monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    "maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag"
)
_RELATIVE = "today|tomorrow|tonight|next week|vandaag|morgen|vanavond|volgende week|overmorgen"
DATE = re.compile(
    rf"\b(\d{{4}}-\d{{2}}-\d{{2}}|\d{{1,2}}[-/.]\d{{1,2}}([-/.]\d{{2,4}})?|"
    rf"\d{{1,2}}\s+({_MONTHS}|{_SHORT})\b|({_MONTHS})\s+\d{{1,2}}|{_DAYS}|{_RELATIVE})\b",
    re.IGNORECASE,
)


def names_date(text: str | None) -> bool:
    """Whether a mail's summary names a date (MTR-032)."""
    return bool(text and DATE.search(text))
