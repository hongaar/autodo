"""Today's rules (assistant/briefing, BRF-007, BRF-009, TDO-010): the weather word, the order of
the cards and when a put-off card comes back. Pure: no store, no clock, no language model."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Literal

Weather = Literal["clear", "mostly_clear", "cloudy", "rain", "fog"]
Kind = Literal["do", "question"]
Until = Literal["tomorrow", "next_week"]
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

JOB_PROBLEMS = {
    "sync": "I couldn't copy your data to cloud storage.",
    "memory-update": "I couldn't update what I remember about your areas.",
    "mail-sweep": "I couldn't read your new mail.",
    "inbox-sweep": "I couldn't read the papers you dropped in.",
    "deadlines": "I couldn't work out what is due.",
    "fx-rates-fetch": "I couldn't fetch the exchange rates.",
    "release-check": "I couldn't check for a new version of autodo.",
    "search-reindex": "I couldn't bring the search up to date.",
    "search-embed": "I couldn't bring the search up to date.",
    "paper-copy": "I couldn't copy your papers to your own folder.",
    "llm.evals": "I couldn't test the language model.",
}
"""A failed job as one plain sentence (guidelines §3); its message stays in the Back office."""
CHECK_PROBLEMS = {
    "cloud-storage": "Your data hasn't reached cloud storage lately.",
    "storage": "I can't reach the place your data is stored.",
    "disk-space": "This computer is almost out of space.",
    "mail": "I can't reach one of your mailboxes.",
}
"""A failing health check as one plain sentence; its summary stays in the Back office."""
SOMETHING_FAILED = "Something I do on my own stopped working."


def problem_words(kind: Literal["job", "check"], name: str) -> str:
    """The title of a problem card: one plain sentence, never the raw error (guidelines §3)."""
    table = JOB_PROBLEMS if kind == "job" else CHECK_PROBLEMS
    return table.get(name, SOMETHING_FAILED)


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
    light: bool = True
    """Nothing to copy or read first: the done button sits on the card, with "How"."""
    open_words: str | None = None
    done_words: str | None = None
    answers: tuple[Answer, ...] = ()
    stamp: str = "done"
    can_later: bool = True
    can_drop: bool = True
    goes_to: tuple[Place, str] | None = None
    """A card that opens another place instead of its own sheet (a mail to look at)."""
    fix: str | None = None
    """For a problem: the Back office section where it is fixed."""
    since: datetime | None = None
    """For a problem: since when."""
    details: dict[str, object] = field(default_factory=dict[str, object])
    """What the opened card shows (BRF-012), as the service found it."""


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


def back_at(now: datetime, until: Until) -> datetime:
    """When a card put off at ``now`` comes back: 08:00 the next day, or on the same weekday a
    week later (TDO-010)."""
    days = 1 if until == "tomorrow" else 7
    return datetime.combine(now.date() + timedelta(days=days), BACK_AT, tzinfo=now.tzinfo)


def stamp_for(done_words: str | None) -> str:
    """The stamp a done card gets: ``paid`` when its words say so, else ``done``."""
    return "paid" if done_words and " paid" in f" {done_words.lower()}" else "done"
