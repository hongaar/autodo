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
    """One line on the receipt or in What I did: one thing autodo did (ACT-009). The frontend
    writes the sentence from ``code``, ``count`` and ``titles``."""

    id: str
    area: int | None
    place: Place | None
    at: datetime
    how: Literal["own", "asked"]
    """``own``: autodo did it on its own; ``asked``: after the person said yes."""
    code: str
    """What kind of thing it was: a kind's name code, ``backup`` or ``stepped_down``."""
    titles: list[str]
    """What it touched, as titled in the app (a paper, a mail); for ``stepped_down`` the kind's
    name code."""
    count: int = 1
    """More than one for a grouped line; "Show them" lists them."""
    reason: str
    """autodo's reason, in its own words, for Why?."""
    stamp: StampCode | None
    undo: Literal["can", "done", "never"]
    """``can``: Put it back; ``done``: put back (struck through); ``never``: nothing to put back."""
    error: Literal["put_back_failed", "gone"] | None = None
    """Why the last press on the line did not work."""


class Day(Model):
    day: date
    lines: list[Line]
