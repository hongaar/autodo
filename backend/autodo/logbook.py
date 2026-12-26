"""The logbook: what changed in autodo itself and what people did, by day (USR-015 to USR-018).

A query over the audit events and the runs of the ``sync`` job; nothing of its own is stored.
"""

from __future__ import annotations

import heapq
from collections.abc import Iterator
from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from autodo.core import logbook as rules
from autodo.core.generations import PUBLISHED
from autodo.core.logbook import Entry, Kind
from autodo.core.scheduler import SYNC_JOB
from autodo.ports.jobs import JobStatus
from autodo.ports.store import CHANGE_CODES
from autodo.settings.region import time_zone

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession as Session
    from autodo.instance import Instance

ENOUGH = 100
"""An answer holds whole days until it has this many lines (USR-017)."""
CHUNK = 500

Days = list[tuple[date, list[Entry]]]


class Logbook:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    def view(self, kind: Kind | None = None, before: date | None = None) -> tuple[Days, bool]:
        """Whole days, newest first, from the day before ``before``, and whether older days
        follow (USR-017)."""
        days: Days = []
        with self.instance.store.session() as session:
            for day, lines in rules.by_day(self._entries(session, kind, before)):
                if sum(len(found) for _, found in days) >= ENOUGH:
                    return days, True
                days.append((day, lines))
        return days, False

    def since_yesterday(self) -> tuple[int, datetime | None]:
        """How many lines yesterday and today have, and when the last one of all was (CFG-007)."""
        count, last = 0, None
        with self.instance.store.session() as session:
            today = self.instance.clock().astimezone(ZoneInfo(time_zone(session))).date()
            for day, lines in rules.by_day(self._entries(session, None, None)):
                last = last or lines[0].at
                if day < today - timedelta(days=1):
                    break
                count += len(lines)
        return count, last

    def _entries(self, session: Session, kind: Kind | None, before: date | None) -> Iterator[Entry]:
        zone = ZoneInfo(time_zone(session))
        until = None if before is None else datetime.combine(before, time(), zone)
        return heapq.merge(
            self._events(session, zone, kind, until),
            self._backups(session, zone, until) if kind in (None, rules.BACKUPS) else (),
            key=lambda e: e.at,
            reverse=True,
        )

    @staticmethod
    def _events(
        session: Session, zone: ZoneInfo, kind: Kind | None, until: datetime | None
    ) -> Iterator[Entry]:
        codes = rules.codes_of(CHANGE_CODES, kind)
        offset = 0
        while codes:
            events = session.list_events(
                offset, CHUNK, codes=codes, people_only=rules.people_only(codes), before=until
            )
            for e in events:
                if (found := rules.kind_of(e.code)) is not None:
                    at = e.at.astimezone(zone)
                    yield Entry(f"e{e.id}", at, e.actor, found, e.code, dict(e.facts))
            if len(events) < CHUNK:
                return
            offset += CHUNK

    @staticmethod
    def _backups(session: Session, zone: ZoneInfo, until: datetime | None) -> Iterator[Entry]:
        """The runs that made a backup or failed to; one that found nothing changed is none
        (ACT-009.d)."""
        for run in reversed(session.list_job_runs()):
            at = run.finished_at or run.started_at
            if run.job != SYNC_JOB or (until is not None and at >= until):
                continue
            if run.status is JobStatus.FAILED:
                code = rules.BACKUP_FAILED
            elif run.status is JobStatus.SUCCEEDED and run.message.startswith(PUBLISHED):
                code = rules.BACKUP_MADE
            else:
                continue
            yield Entry(f"b{run.id}", at.astimezone(zone), run.actor, rules.BACKUPS, code)
