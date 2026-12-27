"""Events as the Calendar, Today and an opened mail or paper show them (EVT-006, MTR-030)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from autodo.adapters.web.api._deps import Areas
from autodo.adapters.web.api.contracts._common import EventLine, Link
from autodo.core.events.rules import in_zone
from autodo.today import PLACES

if TYPE_CHECKING:
    from autodo.instance import Instance
    from autodo.ports.events import Event


def _clock(moment: datetime | None) -> str | None:
    return None if moment is None else moment.strftime("%H:%M")


def sources(instance: Instance, event_id: int) -> list[Link]:
    """The mail and papers an event came from, oldest link first."""
    found: list[Link] = []
    with instance.store.session() as session:
        for item_id in instance.events.sources(event_id):
            item = session.get_item(item_id)
            place = PLACES.get(item.kind) if item is not None else None
            if item is not None and item.deleted_at is None and place is not None:
                found.append(Link(place=place, id=str(item.id), title=item.title))
    return found


def event_line(instance: Instance, e: Event, areas: Areas) -> EventLine:
    w = in_zone(e.when, instance.events.zone())
    ends = w.ends_at.date() if w.ends_at is not None else None
    links = sources(instance, e.item_id)
    return EventLine.model_validate(
        {
            "id": str(e.item_id),
            "title": e.title,
            "day": w.day,
            "all_day": w.all_day,
            "start": _clock(w.starts_at),
            "end": _clock(w.ends_at),
            "end_day": ends if ends is not None and ends != w.day else None,
            "last_day": w.last,
            "place": e.place,
            "state": e.state.value,
            "area": areas.area_of(e.scope_id),
            "link": links[0] if links else None,
        }
    )


def events_following(instance: Instance, item_id: int) -> list[EventLine]:
    """The events that follow up a mail or paper, as the Calendar shows them (MTR-043.a)."""
    every = Areas(frozenset(s.id for s in instance.scopes.scopes()), None)
    return [event_line(instance, e, every) for e in instance.events.following(item_id)]
