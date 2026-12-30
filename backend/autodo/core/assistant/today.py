"""Today's rules (assistant/briefing, BRF-007, BRF-009, TDO-010): the weather word, the order of
the cards and when a put-off card comes back. Pure: no store, no clock, no language model."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Literal, cast

Weather = Literal["clear", "mostly_clear", "cloudy", "rain", "fog"]
Kind = Literal["do", "question"]
Until = Literal["tomorrow", "three_days", "next_week"]
Place = Literal["mail", "papers", "money"]

SHOWN = 3
"""Cards shown before "and N more" (BRF-009)."""
BACK_AT = time(8, 0)
"""The hour a put-off card comes back (TDO-010); a setting of #203 later."""
SOON_DAYS = 7
"""What "due within 7 days" means for the headline (BRF-007)."""
OUTLOOK_DAYS = 14
"""How far the outlook looks ahead (BRF-013); a setting of #203 later."""
OUTLOOK_MAX = 5

CauseKind = Literal["mailbox", "model", "job", "check", "newest", "kept", "folder"]


@dataclass(frozen=True, slots=True)
class Proposal:
    """What a proposed action's card asks (BRF-018): the frontend writes the question from the
    kind of action and its facts."""

    code: str
    """The kind of action's name code, e.g. ``make_card``."""
    facts: dict[str, str]


@dataclass(frozen=True, slots=True)
class Cause:
    """What a problem card is about (BRF-015): the frontend writes its sentence and next step in
    the person's language from these, never from the raw error."""

    kind: CauseKind
    name: str
    """The job or check, the mailbox's address, the AI service's or the other computer's name; a
    paper's title (``kept``) or a folder of the papers copy (``folder``)."""
    until: str | None = None
    """For ``kept``: the business record's keep-until date (ARC-035.b)."""


@dataclass(frozen=True, slots=True)
class Ask:
    """What a question card asks about two things (LNG-002.e): the frontend writes the question in
    the person's language from these."""

    kind: Literal["belongs_with", "same", "area", "interest"]
    """``area``: which area the mail from ``one`` is for (MTR-034). ``interest``: whether
    ``amount`` is interest on the account ``one`` at the bank ``other`` (LED-041)."""
    one: str
    other: str
    amount: tuple[int, str] | None = None
    """Minor units and currency."""


@dataclass(frozen=True, slots=True)
class Answer:
    """A fixed answer on a question card: a stable id, and the person's words when the data has
    them (``None``: the frontend names the id)."""

    id: str
    label: str | None = None


@dataclass(frozen=True, slots=True)
class Card:
    """One thing that waits for the person (BRF-008), named ``<kind>:<id>`` (design D3)."""

    id: str
    kind: Kind
    area: int | None
    title: str
    why: str | None
    due: date | None
    at: datetime
    """When it came in: the newest undated card comes first."""
    problem: bool = False
    """A fog card (BRF-015)."""
    open_words: str | None = None
    done_words: str | None = None
    answers: tuple[Answer, ...] = ()
    stamp: str = "done"
    can_later: bool = True
    can_drop: bool = True
    can_skip: bool = False
    """A todo with one thing to do, which may not be needed (BRF-030)."""
    goes_to: tuple[Place, str] | None = None
    """A card that opens another place instead of its own sheet (a mail to look at)."""
    fix: str | None = None
    """For a problem: the Back office section where it is fixed."""
    since: datetime | None = None
    """For a problem: since when."""
    cause: Cause | None = None
    """For a problem: what it is about."""
    proposal: Proposal | None = None
    """For a proposed action: what it asks."""
    asks: Ask | None = None
    """For a question about two things: what it asks."""
    details: dict[str, object] = field(default_factory=dict[str, object])
    """What the opened card shows (BRF-012), as the service found it."""
    later: date | None = None
    """For a todo not on Today yet: the day it comes (MTR-045)."""
    about: frozenset[int] = frozenset()
    """For a question: the items it is about, whose sheets show it too (BRF-025)."""

    def asks_about(self, item_id: int) -> bool:
        return self.kind == "question" and item_id in self.about


def _plain(cards: Sequence[Card], today: date, dues: Iterable[date]) -> Weather:
    if any(c.due is not None and c.due <= today for c in cards):
        return "rain"
    tomorrow = today + timedelta(days=1)
    if len(cards) >= SHOWN or any(c.due == tomorrow for c in cards):
        return "cloudy"
    soon = today + timedelta(days=SOON_DAYS)
    if cards or any(today <= d <= soon for d in dues):
        return "mostly_clear"
    return "clear"


def headline(
    cards: Sequence[Card], today: date, dues: Iterable[date] = ()
) -> tuple[Weather, Weather | None]:
    """The weather word of the cards in view, and with fog the word without it (BRF-007).

    ``dues`` are the due dates of open todos and of deadlines without a todo in view, cards or
    not: one of them within 7 days keeps the sky from being all clear.
    """
    rest = [c for c in cards if not c.problem]
    plain = _plain(rest, today, list(dues))
    if len(rest) < len(cards):
        return "fog", plain
    return plain, None


def order(cards: Iterable[Card]) -> list[Card]:
    """Fog first, then by due date with overdue first, then undated, newest first (BRF-009)."""
    found = list(cards)
    problems = [c for c in found if c.problem]
    dated = sorted(
        (c for c in found if not c.problem and c.due is not None),
        key=lambda c: (c.due, c.at, c.id),
    )
    undated = sorted(
        (c for c in found if not c.problem and c.due is None),
        key=lambda c: (c.at, c.id),
        reverse=True,
    )
    return [*problems, *dated, *undated]


ITEM_INPUTS = ("item_id", "event_id", "document_id", "subscription_id", "follows_up")
"""The inputs of an action that name an item it changes or follows up (BRF-025)."""


def items_named(inputs: Mapping[str, object]) -> frozenset[int]:
    """The items an action's inputs name (BRF-025)."""
    found: set[int] = set()
    for key in ITEM_INPUTS:
        value = inputs.get(key)
        many = cast("list[object]", value) if isinstance(value, list) else [value]
        found.update(v for v in many if isinstance(v, int))
    return frozenset(found)


def back_at(now: datetime, until: Until) -> datetime:
    """When a card put off at ``now`` comes back: 08:00 the next day, three days later, or on the
    same weekday a week later (TDO-010)."""
    days = {"tomorrow": 1, "three_days": 3, "next_week": 7}[until]
    return datetime.combine(now.date() + timedelta(days=days), BACK_AT, tzinfo=now.tzinfo)


def stamp_for(done_words: str | None) -> str:
    """The stamp a done card gets: ``paid`` when its words say so, else ``done``."""
    said = f" {(done_words or '').lower()}"
    return "paid" if " paid" in said or " betaald" in said else "done"
