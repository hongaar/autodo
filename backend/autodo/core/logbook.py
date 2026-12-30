"""The logbook's rules: what kind each audit code is, what is left out, and one line a day for
what repeats (USR-015 to USR-018). Pure: lines in, lines out."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from itertools import groupby
from typing import Literal

Kind = Literal["settings", "connections", "logins", "backups", "items"]
SETTINGS: Kind = "settings"
CONNECTIONS: Kind = "connections"
LOGINS: Kind = "logins"
BACKUPS: Kind = "backups"
ITEMS: Kind = "items"

BACKUP_MADE = "backup.made"
BACKUP_FAILED = "backup.failed"
"""Codes of the runs that made or missed a backup; they are job runs, not audit events."""

FAMILIES: Mapping[str, Kind] = {
    "action": ITEMS,
    "ai": CONNECTIONS,
    "area": SETTINGS,
    "autonomy": SETTINGS,
    "bank": CONNECTIONS,
    "calendar": CONNECTIONS,
    "card": ITEMS,
    "charter": SETTINGS,
    "cloud": CONNECTIONS,
    "computer": CONNECTIONS,
    "document": ITEMS,
    "fact": ITEMS,
    "first_run": SETTINGS,
    "fork": CONNECTIONS,
    "fx": SETTINGS,
    "hostnames": SETTINGS,
    "inbox": ITEMS,
    "interest": ITEMS,
    "item": ITEMS,
    "lan": SETTINGS,
    "language": SETTINGS,
    "lease": CONNECTIONS,
    "link": ITEMS,
    "login": LOGINS,
    "logout": LOGINS,
    "mail": ITEMS,
    "mailbox": CONNECTIONS,
    "match": ITEMS,
    "paper_copy": CONNECTIONS,
    "passkey": LOGINS,
    "phone": LOGINS,
    "picture": SETTINGS,
    "proposal": ITEMS,
    "question": ITEMS,
    "recovery_key": LOGINS,
    "release_check": SETTINGS,
    "rule": ITEMS,
    "set_aside": CONNECTIONS,
    "setting": SETTINGS,
    "statement": ITEMS,
    "subject": ITEMS,
    "todo": ITEMS,
    "tuning": SETTINGS,
    "update": SETTINGS,
    "user": LOGINS,
    "vat": ITEMS,
}
"""The kind of every code of a family: the part of the code before the dot."""

CODES: Mapping[str, Kind] = {
    "ai.recorder_ended": SETTINGS,
    "ai.recorder_off": SETTINGS,
    "ai.recorder_on": SETTINGS,
    "computer.renamed": SETTINGS,
    "computer.restored": LOGINS,
    "computer.set_up": SETTINGS,
    "inbox.area": SETTINGS,
    "mail.backfill": CONNECTIONS,
    "mail.backfill_tidy": CONNECTIONS,
    "mail.interval": SETTINGS,
    "vat.period": SETTINGS,
}
"""Codes that are of another kind than their family."""

LEFT_OUT = frozenset({"action.proposed"})
"""Only autodo proposes, and the proposal is a card on Today (USR-018)."""

PER_DAY = frozenset({BACKUP_MADE, BACKUP_FAILED, "calendar.fetched", "calendar.fetched_public"})
"""Codes whose lines of one day, with the same actor and facts, are one line (USR-016)."""


def kind_of(code: str) -> Kind | None:
    """The kind of an audit code; ``None`` when it is left out by name (USR-018)."""
    if code in LEFT_OUT:
        return None
    return CODES.get(code) or FAMILIES[code.partition(".")[0]]


def codes_of(codes: Iterable[str], kind: Kind | None) -> frozenset[str]:
    """The codes the logbook shows for ``kind``, or for every kind."""
    return frozenset(c for c in codes if (k := kind_of(c)) is not None and kind in (None, k))


def people_only(codes: Iterable[str]) -> frozenset[str]:
    """The codes that are a line only when a person did it: what autodo itself did with an item is
    on the receipt (ACT-009, USR-018)."""
    return codes_of(codes, ITEMS)


@dataclass(frozen=True, slots=True)
class Entry:
    id: str
    at: datetime
    """In the user's time zone: its date is the day it shows under."""
    actor: str
    kind: Kind
    code: str
    facts: dict[str, str] = field(default_factory=dict[str, str])
    count: int = 1
    """How many times it happened that day (USR-016); ``at`` is the last one."""


def one_a_day(entries: Iterable[Entry]) -> list[Entry]:
    """A day's entries, newest first, with what repeats as one line at its last time (USR-016)."""
    lines: list[Entry] = []
    place: dict[tuple[object, ...], int] = {}
    for entry in entries:
        if entry.code in PER_DAY:
            key = (entry.code, entry.actor, *sorted(entry.facts.items()))
            if key in place:
                first = lines[place[key]]
                lines[place[key]] = replace(first, count=first.count + entry.count)
                continue
            place[key] = len(lines)
        lines.append(entry)
    return lines


def by_day(entries: Iterable[Entry]) -> Iterator[tuple[date, list[Entry]]]:
    """Entries, newest first, as whole days with their lines (USR-017). Reads one day at a time."""
    for day, found in groupby(entries, key=lambda e: e.at.date()):
        yield day, one_a_day(found)
