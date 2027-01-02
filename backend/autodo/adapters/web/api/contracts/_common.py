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


FactWord = Literal["from", "due", "date", "amount", "folder", "says", "matched_to", "paper"]
"""A fact's key in a fixed word; the frontend's catalogue holds the text (``fact.<word>``)."""

FACT_WORDS: dict[str, FactWord] = {
    "From": "from",
    "Due": "due",
    "Date": "date",
    "Amount": "amount",
    "Folder": "folder",
    "Says": "says",
    "Matched to": "matched_to",
    "Paper": "paper",
}


class Update(Model):
    """A newer version of autodo, and how this page can get it (REL-024 to REL-026)."""

    version: str
    changelog: str | None
    """The address of its What's new."""
    way: Literal["link", "tonight", "steps"]
    """``link``: open the launcher's link; ``tonight``: ask the task on the host; ``steps``: say how
    to do it on the computer autodo runs on."""
    wanted: bool
    """A user asked for it, and the task has not done it yet."""
    went_back: bool
    """The task tried it, and it did not start."""


class Fact(Model):
    """One line of a small table: what autodo read or knows."""

    key: str
    """The key as autodo wrote it; ``word`` names it in the page's language when it is fixed."""
    value: str
    """A value as autodo wrote it (an amount, a name), already formatted; empty for none."""
    word: FactWord | None = None
    day: date | None = None
    """A date value, for the frontend to write in the page's language."""

    @classmethod
    def of(cls, key: str, value: str) -> Fact:
        """A fact from autodo's (key, value); a date value is an ISO date."""
        try:
            day = date.fromisoformat(value) if len(value) == 10 else None
        except ValueError:
            day = None
        return cls(key=key, value=value, word=FACT_WORDS.get(key), day=day)


class Link(Model):
    """A link to another thing in the app."""

    place: Place
    id: str
    title: str


class WhereAndWhy(Model):
    """Where autodo put a thing, and why, in its own words."""

    where: str
    """The area, and for a paper its folder."""
    why: str
    labels: list[str]
    """For a mail: the labels its mailbox got, for the frontend to name in the page's language."""
    moved_to: str | None
    """For a mail: the mailbox folder it was moved to."""


class Line(Model):
    """One line on the receipt: one thing autodo did (ACT-009). The frontend
    writes the sentence from ``code``, ``count`` and ``titles``."""

    id: str
    area: int | None
    place: Place | None
    at: datetime
    how: Literal["own", "asked"]
    """``own``: autodo did it on its own; ``asked``: after the person said yes."""
    code: str
    """What kind of thing it was: a kind's name code, ``bank_fetch`` or ``stepped_down``."""
    titles: list[str]
    """What it touched, as titled in the app (a paper, a mail); for ``stepped_down`` the kind's
    name code."""
    count: int = 1
    """More than one for a grouped line; "Show them" lists them."""
    payments: int | None = None
    """For ``bank_fetch``: how many new payments it brought in."""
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


class Run(Model):
    """Words, or a link's own words with its address."""

    text: str
    href: str | None = None


class Block(Model):
    """One block of a mail for reading (MIN-014): shown as text, never as HTML."""

    kind: Literal["heading", "paragraph", "item", "quote", "pair"]
    runs: list[Run]
    label: str = ""
    """The label of a ``pair``; its runs are the value."""


class Webmail(Model):
    """Where the mail opens on the web (MTR-026)."""

    name: Literal["Proton Mail", "Gmail"]
    url: str


class FromMail(Model):
    """The mail a todo follows up, shown inside the todo (BRF-019)."""

    id: str
    sender: str
    """The sender's name, or the site of the address."""
    address: str
    """The reply address: ``Answer in your mail app`` starts a new message to it (``mailto:``)."""
    at: datetime
    subject: str
    body: list[Block]
    """The mail for reading, never HTML (MIN-014)."""
    webmail: Webmail | None


EventState = Literal["planned", "proposed", "cancelled"]
"""An event as the Calendar and Today show it; ``proposed`` is a Maybe (EVT-004)."""


class EventLine(Model):
    """One event on the Calendar or on Today (EVT-006, BRF-020)."""

    id: str
    title: str
    day: date
    all_day: bool
    start: str | None
    """The local start, ``16:00``, in the event's own time zone; ``None`` all day."""
    end: str | None
    end_day: date | None
    """The day it ends, when that is a later day."""
    last_day: date | None
    """The last day of an all-day event over several days (EVT-013); it shows on each day."""
    place: str | None
    state: EventState
    area: int | None
    link: Link | None
    """The mail or paper it came from."""
