"""The Back office (screens.md 8): seven sections, each with one line of state."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import Day, Place

Section = Literal["did", "may", "know", "connections", "privacy", "computer", "settings"]
Trust = Literal["ask_first", "when_sure", "whenever_can"]
"""How much I do on my own (AUT-009)."""
Level = Literal["ask", "do", "never"]


class SectionState(Model):
    id: Section
    state: Literal["fine", "needs_you"]
    count: int | None
    """A number the section's sentence uses (actions this week, things known…)."""


class Home(Model):
    sections: list[SectionState]


class DidQuery(Model):
    area: int | None = None
    place: Place | None = None
    how: Literal["on_my_own", "after_asking"] | None = None


class DidLine(Model):
    id: str
    how: Literal["on_my_own", "after_asking"]
    why: str


class Did(Model):
    days: list[Day]
    how: list[DidLine]
    """How and why for each line of ``days``, by line id."""


class Override(Model):
    """An area with its own level for a kind (AUT-003, design D2)."""

    area: int
    level: Literal["off", "ask", "do"]


class Kind(Model):
    id: str
    """The kind's tool name, used to change it; ``money.pay`` for the row that never happens."""
    code: str
    """The name code the frontend's words are found by."""
    place: Place
    level: Level
    by_hand: bool
    stepped_down: bool
    """Lowered to ``ask`` after put backs (AUT-007); counts as by hand until reset."""
    offered: bool
    """autodo offers to do this on its own (AUT-006)."""
    lock: Literal["always_ask", "never"] | None
    reason: Literal["cannot_undo", "no_money"] | None
    """For a locked kind: why it always asks or is never done."""
    overrides: list[Override]


class May(Model):
    trust: Trust
    kinds: list[Kind]


class TrustChoice(Model):
    trust: Trust


class LevelChoice(Model):
    level: Literal["ask", "do"] | None
    """``None`` follows the setting on top again."""


class OfferAnswer(Model):
    accept: bool


class Source(Model):
    kind: Literal["paper", "you", "learned", "mail"]
    ref: str | None
    count: int | None


class KnownItem(Model):
    id: str
    area: int | None
    text: str
    source: Source


class Know(Model):
    subjects: list[KnownItem]
    rules: list[KnownItem]
    facts: list[KnownItem]


class Remember(Model):
    text: str


class Connection(Model):
    id: str
    kind: Literal["mailbox", "bank", "model", "storage", "backup"]
    name: str
    state: Literal["fine", "needs_you"]
    action: Literal["sign_in", "make_backup"] | None


class Connections(Model):
    connections: list[Connection]


class Sent(Model):
    id: str
    at: datetime
    what: str
    masked: str
    """Exactly what left the computer, masked."""


class Privacy(Model):
    cost: Money
    limit: Money
    masking: bool
    sent: list[Sent]


class Masking(Model):
    masking: bool


class Health(Model):
    check: str
    ok: bool


class Computer(Model):
    name: str
    address: str
    certificate: str
    version: str
    newer: str | None
    health: list[Health]


ENDPOINTS = [
    Endpoint("office.home", "GET", "/office", Home),
    Endpoint("office.did", "GET", "/office/did", Did, query=DidQuery),
    Endpoint("office.may", "GET", "/office/may", May),
    Endpoint("office.trust", "PUT", "/office/may/trust", Done, body=TrustChoice),
    Endpoint("office.level", "PUT", "/office/may/kinds/{kind}", Done, body=LevelChoice),
    Endpoint("office.place", "PUT", "/office/may/places/{place}", Done, body=LevelChoice),
    Endpoint("office.reset", "POST", "/office/may/reset", Done),
    Endpoint("office.offer", "POST", "/office/may/kinds/{kind}/offer", Done, body=OfferAnswer),
    Endpoint("office.know", "GET", "/office/know", Know),
    Endpoint("office.remember", "POST", "/office/know", KnownItem, body=Remember),
    Endpoint("office.forget", "POST", "/office/know/{item}/forget", Done),
    Endpoint("office.unforget", "POST", "/office/know/{item}/undo", Done),
    Endpoint("office.connections", "GET", "/office/connections", Connections),
    Endpoint("office.privacy", "GET", "/office/privacy", Privacy),
    Endpoint("office.masking", "PUT", "/office/privacy/masking", Done, body=Masking),
    Endpoint("office.computer", "GET", "/office/computer", Computer),
    Endpoint("office.restart", "POST", "/office/computer/restart", Done),
]
