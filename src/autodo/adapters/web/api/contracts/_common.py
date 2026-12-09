"""Pieces several screens share. A screen's own models live in its own contract."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from autodo.adapters.web.api.contracts import Model

Place = Literal["mail", "papers", "money"]
"""Where a thing lives in the daily app."""

StampCode = Literal[
    "done", "paid", "filed", "put_away", "put_back", "later", "noted", "fixed", "connected", "saved"
]
"""The word on a stamp; the frontend's catalogue holds the text (``stamp.<code>``)."""


class Fact(Model):
    """One line of a small table: what autodo read or knows."""

    key: str
    value: str
    """A value as autodo wrote it (an amount, a date, a name), already formatted."""


class Link(Model):
    """A link to another thing in the app."""

    place: Place
    id: str
    title: str


class WhereAndWhy(Model):
    """Where autodo put a thing, and why, in its own words."""

    where: str
    why: str


class Line(Model):
    """One line on the receipt or in What I did: one thing autodo did (receipt and office)."""

    id: str
    area: int | None
    place: Place | None
    at: datetime
    text: str
    """autodo's sentence ("Filed 14 newsletters")."""
    count: int = 1
    """More than one for a grouped line; "Show them" lists them."""
    stamp: StampCode | None
    undo: Literal["can", "done", "never"]
    """``can``: Put it back; ``done``: was put back (struck through); ``never``: Nothing to put back."""


class Day(Model):
    day: date
    lines: list[Line]
