"""The receipt (screens.md 3): everything autodo put away, by day, with Put it back."""

from __future__ import annotations

from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model
from autodo.adapters.web.api.contracts._common import Day, Line


class ReceiptQuery(Model):
    area: int | None = None
    place: Literal["mail", "papers", "money"] | None = None
    how: Literal["own", "asked"] | None = None
    """How a line came about: on autodo's own, or after the person said yes."""


class Counts(Model):
    """What was put away and not put back, per place, in the area in view."""

    all: int
    mail: int
    papers: int
    money: int


class Receipt(Model):
    counts: Counts
    """Of every line, for the tabs."""
    since_yesterday: Counts
    """Of what was applied since the start of yesterday, for the summary."""
    days: list[Day]


class Members(Model):
    lines: list[Line]


ENDPOINTS = [
    Endpoint("receipt.list", "GET", "/receipt", Receipt, query=ReceiptQuery),
    Endpoint("receipt.members", "GET", "/receipt/lines/{line}/members", Members),
    Endpoint("receipt.put_back", "POST", "/receipt/lines/{line}/put-back", Done),
    Endpoint("receipt.undo", "POST", "/receipt/lines/{line}/undo", Done),
]
