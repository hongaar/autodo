"""Events that follow up a mail or paper (MTR-043.a, ARC-040.a). Synthetic only."""

from __future__ import annotations

from typing import TYPE_CHECKING

from autodo.core.assistant.links import CONFIRMED
from autodo.core.todos.rules import FOLLOWS_UP

if TYPE_CHECKING:
    from autodo.instance import Instance


def follow_up(instance: Instance, item_id: int, scope_id: int) -> dict[str, int]:
    """A planned all-day event, a Maybe and a dismissed event, each following up ``item_id``."""
    events = instance.events
    museum = events.add("alex", scope_id, "Museum trip", "2026-12-17", place="Rijksmuseum")
    asked = instance.assistant.request(
        "event.create",
        scope_id,
        {
            "title": "Christmas dinner at school",
            "day": "2026-12-17",
            "start": "17:30",
            "end": "19:00",
            "state": "proposed",
        },
        "the school wasn't sure of the date",
    )
    assert asked.result is not None
    dinner = int(asked.result["event_id"])
    tree = events.add("alex", scope_id, "Decorating the tree", "2026-12-08", "08:30", "09:00")
    other = events.add("alex", scope_id, "Swimming diploma A", "2026-12-12", "10:15", "11:00")
    at = instance.attribution("alex")
    with instance.store.session() as session:
        for event in (museum, dinner, tree):
            session.add_link(event, item_id, FOLLOWS_UP, 1000, CONFIRMED, at)
    events.not_right("alex", tree)
    return {"museum": museum, "dinner": dinner, "tree": tree, "other": other}
