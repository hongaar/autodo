"""Events on the Calendar in the instance database (tasks/events)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Row, func, insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.events import AtHand, Event, EventState, EventValues, FileRef, When
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy import Connection


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _local(value: datetime | None) -> str | None:
    """A start or end as local time with its offset, so a later zone change moves nothing."""
    return None if value is None else value.isoformat()


def _when(m: Any) -> When:
    starts = m["starts_at"]
    ends = m["ends_at"]
    return When(
        date.fromisoformat(m["day"]),
        None if starts is None else datetime.fromisoformat(starts),
        None if ends is None else datetime.fromisoformat(ends),
        str(m["time_zone"]),
        None if m["last_day"] is None else date.fromisoformat(m["last_day"]),
    )


def _at_hand(raw: str | None) -> AtHand:
    if not raw:
        return AtHand()
    m: dict[str, Any] = json.loads(raw)
    pairs: list[list[str]] = m.get("copy") or []
    return AtHand(
        m.get("note"),
        tuple((str(k), str(v)) for k, v in pairs),
        m.get("link"),
        m.get("link_label"),
    )


def _at_hand_json(at_hand: AtHand) -> str | None:
    if not at_hand:
        return None
    return json.dumps(
        {
            "note": at_hand.note,
            "copy": [list(pair) for pair in at_hand.copy],
            "link": at_hand.link,
            "link_label": at_hand.link_label,
        }
    )


def _file(m: Any) -> FileRef | None:
    if m["file_uid"] is None:
        return None
    return FileRef(str(m["file_uid"]), int(m["file_sequence"]), str(m["file_content"]))


def _event(row: Row[Any]) -> Event:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    return Event(
        item_id=int(m["item_id"]),
        scope_id=int(m["scope_id"]),
        title=str(m["title"]),
        when=_when(m),
        place=m["place"],
        state=EventState(str(m["state"])),
        source=str(m["source"]),
        fingerprint=m["fingerprint"],
        created_at=datetime.fromisoformat(m["created_at"]),
        updated_at=datetime.fromisoformat(m["updated_at"]),
        call_id=m["call_id"],
        todo_id=None if m["todo_id"] is None else int(m["todo_id"]),
        at_hand=_at_hand(m["at_hand"]),
        file=_file(m),
    )


class EventStoreMixin:
    c: Connection

    def _events(self) -> Any:
        return (
            select(t.calendar_event, t.item.c.scope_id)
            .join(t.item, t.item.c.id == t.calendar_event.c.item_id)
            .where(t.item.c.deleted_at.is_(None))
        )

    def add_calendar_event(
        self,
        item_id: int,
        values: EventValues,
        source: str,
        call_id: str | None,
        fingerprint: str | None,
        by: Attribution,
    ) -> None:
        self.c.execute(
            insert(t.calendar_event).values(
                item_id=item_id,
                source=source,
                call_id=call_id,
                fingerprint=fingerprint,
                created_at=_ts(by.at),
                **self._event_values(values, by),
            )
        )

    @staticmethod
    def _event_values(values: EventValues, by: Attribution) -> dict[str, Any]:
        w = values.when
        return {
            "title": values.title,
            "day": w.day.isoformat(),
            "last_day": None if w.last is None else w.last.isoformat(),
            "starts_at": _local(w.starts_at),
            "ends_at": _local(w.ends_at),
            "time_zone": w.zone,
            "place": values.place,
            "state": values.state.value,
            "todo_id": values.todo_id,
            "at_hand": _at_hand_json(values.at_hand),
            "file_uid": values.file and values.file.uid,
            "file_sequence": values.file and values.file.sequence,
            "file_content": values.file and values.file.content,
            "updated_at": _ts(by.at),
            "updated_by": by.actor,
        }

    def change_calendar_event(self, item_id: int, values: EventValues, by: Attribution) -> None:
        self.c.execute(
            update(t.calendar_event)
            .where(t.calendar_event.c.item_id == item_id)
            .values(**self._event_values(values, by))
        )
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(title=values.title))

    def forget_event_fingerprint(self, item_id: int) -> None:
        self.c.execute(
            update(t.calendar_event)
            .where(t.calendar_event.c.item_id == item_id)
            .values(fingerprint=None, file_uid=None)
        )

    def get_calendar_event(self, item_id: int) -> Event | None:
        row = self.c.execute(self._events().where(t.calendar_event.c.item_id == item_id)).first()
        return None if row is None else _event(row)

    def event_by_fingerprint(self, fingerprint: str) -> int | None:
        """The event with ``fingerprint``, dismissed or removed ones too (EVT-003)."""
        e = t.calendar_event.c
        found = self.c.execute(select(e.item_id).where(e.fingerprint == fingerprint)).first()
        return None if found is None else int(found[0])

    def event_by_file(self, uid: str, scope_id: int) -> int | None:
        """The newest event of an area a calendar file knows by ``uid``, dismissed or removed ones
        too (EVT-017, EVT-018)."""
        e = t.calendar_event.c
        found = self.c.execute(
            select(e.item_id)
            .join(t.item, t.item.c.id == e.item_id)
            .where(e.file_uid == uid, t.item.c.scope_id == scope_id)
            .order_by(e.item_id.desc())
        ).first()
        return None if found is None else int(found[0])

    def calendar_events(
        self,
        first: date | None = None,
        last: date | None = None,
        scope_ids: Sequence[int] | None = None,
        states: Sequence[EventState] | None = None,
    ) -> list[Event]:
        e = t.calendar_event.c
        query = self._events()
        if first is not None:
            query = query.where(func.coalesce(e.last_day, e.day) >= first.isoformat())
        if last is not None:
            query = query.where(e.day <= last.isoformat())
        if scope_ids is not None:
            query = query.where(t.item.c.scope_id.in_(list(scope_ids)))
        if states is not None:
            query = query.where(e.state.in_([s.value for s in states]))
        rows = self.c.execute(
            query.order_by(e.day, e.starts_at.is_not(None), e.starts_at, e.item_id)
        )
        return [_event(r) for r in rows]
