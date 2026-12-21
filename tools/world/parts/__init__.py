"""The world's parts, one per screen. ``areas``, ``mail``, ``papers`` and ``money`` run first, in
that order, so later parts find what they made; each has ``seed(instance, world)``."""

from __future__ import annotations

from typing import Any, Literal

Place = Literal["mail", "papers", "money", "calendar"]


def made(world: dict[str, Any], place: Place) -> dict[str, int]:
    """The item ids a part made for the world's mail, papers, payments or events, by the world's id.
    Each thing of the world is made once; the parts after it link to it."""
    return world.setdefault("made", {}).setdefault(place, {})
