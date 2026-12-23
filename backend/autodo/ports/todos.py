"""Todo records (tasks/todos)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

DEFAULT_LEAD_DAYS = 7


class RepeatUnit(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


@dataclass(frozen=True, slots=True)
class Repeat:
    """A todo repeats every ``every`` ``unit`` s, counted from ``start`` (TDO-007)."""

    unit: RepeatUnit
    every: int
    start: date
    n: int = 0
    """Which todo of the series this is: the first is 0."""


class ActionKind(StrEnum):
    """What a step offers the person to press (TDO-013); autodo itself does none of them."""

    OPEN = "open"
    """An ``http`` or ``https`` address."""
    COPY = "copy"
    CALL = "call"
    WRITE = "write"
    """A new message to a mail address, in the person's own mail app."""
    PAPER = "paper"
    """The paper made from an attachment of the followed mail, by its place in the message."""


@dataclass(frozen=True, slots=True)
class StepAction:
    kind: ActionKind
    value: str


@dataclass(frozen=True, slots=True)
class CardDetails:
    """What a todo's card on Today shows besides its title (TDO-011), all optional."""

    why: str | None = None
    """One line of why or when, at most 120 characters."""
    explanation: str | None = None
    steps: tuple[str, ...] = ()
    link: str | None = None
    """An ``http`` or ``https`` address for the person to open."""
    link_label: str | None = None
    copy: tuple[tuple[str, str], ...] = ()
    """Details to copy, as label and value."""
    draft: str | None = None
    """A drafted message for the person to send from their own mail app."""
    draft_to: str | None = None
    done_words: str | None = None
    """The words of the done button ("I've paid it")."""
    open_words: str | None = None
    """The words of the button that opens the card ("Payment details")."""
    actions: tuple[tuple[StepAction, ...], ...] = ()
    """What each step offers, in the order of ``steps``; empty when no step offers anything."""

    @property
    def empty(self) -> bool:
        return self == CardDetails()


class TodoState(StrEnum):
    OPEN = "open"
    DONE = "done"
    DISMISSED = "dismissed"


@dataclass(frozen=True, slots=True)
class Todo:
    item_id: int
    scope_id: int
    title: str
    notes: str | None
    due: date | None
    state: TodoState
    source: str
    """``user``, or the workload that proposed it (TDO-001)."""
    call_id: str | None
    created_at: datetime
    closed_at: datetime | None = None
    lead_days: int = DEFAULT_LEAD_DAYS
    """How many days before its due date the todo comes up (TDO-006)."""
    repeat: Repeat | None = None
    next_todo: int | None = None
    """The next todo of its series, created when this one was marked done (TDO-008)."""
    updated_at: datetime | None = None
    dismiss_reason: str | None = None
    """Why a user dismissed it (TDO-009): a key of ``DISMISS_REASONS``, or none."""
    details: CardDetails = CardDetails()
    """What its card on Today shows (TDO-011)."""

    @property
    def closed(self) -> bool:
        return self.state is not TodoState.OPEN


@dataclass(frozen=True, slots=True)
class CardPress:
    """The last press on a card of Today that can be undone (BRF-011): ``done``, ``answer``,
    ``later`` (with ``until``, TDO-010) or ``drop``. A card is named ``<kind>:<id>``."""

    card: str
    press: str
    until: datetime | None
    data: dict[str, Any] = field(default_factory=dict[str, Any])
    at: datetime | None = None
    by: str = ""
