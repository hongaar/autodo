"""Today (screens.md 1 and 2; BRF-006 to BRF-015): the weather word, the cards, the outlook and
put away. Every press answers with Today as it is now, for the area in view (BRF-006)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from autodo.adapters.web.api.contracts import AreaQuery, Done, Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import (
    EventLine,
    Fact,
    FromMail,
    Link,
    Place,
    StampCode,
    Update,
)

Weather = Literal["clear", "mostly_clear", "cloudy", "rain", "fog"]


class Answer(Model):
    id: str
    """``yes`` and ``no`` for a proposal, a link or a possible duplicate; otherwise the label."""
    label: str | None
    """The person's words from the data ("Home", "Business"); ``None``: the frontend names
    ``answer.<id>``."""


class GoesTo(Model):
    """A card that opens another place instead of its own sheet (a mail to look at)."""

    place: Place
    id: str


class Cause(Model):
    """What a problem card is about (BRF-015); the frontend writes the sentence and the next step
    in the page's language."""

    kind: Literal["mailbox", "model", "job", "check", "newest", "kept", "folder"]
    name: str
    """The job or check, the mailbox's address, the AI service's or the other computer's name; a
    paper's title (``kept``) or a folder of the papers copy (``folder``)."""
    until: date | None = None
    """For ``kept``: the business record's keep-until date (ARC-035.b)."""


class Proposal(Model):
    """What a proposed action's card asks (BRF-018); the frontend writes the question in the page's
    language."""

    code: str
    """The kind of action's name code, e.g. ``make_card``."""
    facts: dict[str, str]
    """What it is about, e.g. ``{"title": "Pay the rent"}``."""


class Ask(Model):
    """What a question card asks about two things, which area the mail from ``one`` is for
    (MTR-034), or whether ``amount`` is interest on the account ``one`` at the bank ``other``
    (LED-041); the frontend writes the question in the page's language (``today.ask.<kind>``)."""

    kind: Literal["belongs_with", "same", "area", "interest"]
    one: str
    other: str
    amount: Money | None = None


class Card(Model):
    id: str
    """``<kind>:<item id>``, e.g. ``todo:12`` (design D3)."""
    area: int | None
    kind: Literal["do", "question"]
    problem: bool
    """A fog card (BRF-015): no Later, no "This isn't for me"; done checks again."""
    title: str
    """For a problem: the name in ``cause``; for a proposed action: its kind in ``proposal``; for a
    question about two things: the first of them. The frontend writes the sentence for each."""
    why: str | None
    """One line of why or when, as autodo wrote it; ``None``: the frontend writes one from
    ``due`` or ``since``."""
    due: date | None
    since: datetime | None
    """For a problem: since when."""
    open_label: str | None
    """The words of the button that opens it ("How to sign"); ``None``: plain words from the
    frontend (BRF-010)."""
    done_label: str | None
    """The done words, in the card's own words ("I've paid it"): second on the card, first on the
    opened card."""
    answers: list[Answer]
    stamp: StampCode
    can_later: bool
    can_drop: bool
    can_skip: bool
    """Whether it has "Not needed" beside its done words (BRF-030)."""
    goes_to: GoesTo | None
    fix: Literal["connections", "installation"] | None
    """For a problem: the Back office section where it is fixed."""
    cause: Cause | None
    proposal: Proposal | None
    asks: Ask | None
    later: date | None = None
    """A todo not on Today yet, shown on its mail, paper or payment: the day it comes there
    (MTR-045)."""


class Copyable(Model):
    key: str
    value: str


class Draft(Model):
    """A drafted message, opened as a new message in the person's own mail app (BRF-012.b)."""

    to: str | None
    subject: str
    body: str


class GoThere(Model):
    url: str
    label: str | None


ChangeWhat = Literal["mute", "forget"]


class Choices(Model):
    """``Improve this`` on the card of a todo made from mail (BRF-029)."""

    sender: str
    """The address of the mail it was made from, for ``No more todos from this sender``."""


class Change(Model):
    """One choice: ``mute`` (no value), or ``forget`` with the id of the line it added."""

    what: ChangeWhat
    value: str = ""


class Changed(Model):
    """A choice made: the change that undoes it."""

    undo: Change


class StepAction(Model):
    """A button on a step (BRF-026): ``open`` a web address, ``copy`` a value, ``call`` a number,
    ``write`` to a mail address, or open a ``paper``."""

    kind: Literal["open", "copy", "call", "write", "paper"]
    value: str
    """The address, the value, the number, or the paper's id."""
    label: str
    """What the button names: the site, the value, or the paper's title."""
    came_from: str | None
    """The site of the sender's address, when a link goes to another one."""


class Step(Model):
    text: str
    actions: list[StepAction]


class CardDetail(Model):
    card: Card
    body: str | None
    """autodo's explanation in prose."""
    facts: list[Fact]
    steps: list[Step]
    go: GoThere | None
    """A go-there address outside the app, for the person's browser to open."""
    copy_values: list[Copyable]
    draft: Draft | None
    sources: list[Link]
    """The items it came from, under ``Related``; not the mail it shows (BRF-019)."""
    mail: FromMail | None
    """The mail it follows up, shown inside it (BRF-019)."""
    writes_how: bool
    """``True``: a todo without steps, which ``today.how`` writes (TDO-012)."""
    choices: Choices | None
    """What ``Improve this`` offers on the card (BRF-029); ``None`` for other cards."""


class Wrote(Model):
    """The answer of ``today.how``: the card as it is now, and whether steps were written."""

    detail: CardDetail
    written: bool


class OutlookItem(Model):
    day: date
    kind: Literal["todo", "deadline", "vat", "event"]
    title: str
    what: str | None
    """A deadline's label ("Inspection due"), or the VAT period's key (``2026-Q4``, ``2026-11``
    or ``2026``) for the frontend to write in the page's language."""
    key: str | None
    """A deadline's fact key; the frontend names a well-known one in its own words."""
    area: int | None
    vat: Money | None
    """For the VAT return: the VAT of the period so far."""
    link: Link | None
    """The mail or paper it comes from; the VAT return links to Money without one."""
    event: str | None
    """For an event: its id, which opens it on the Calendar."""


class PutAway(Model):
    mail: int
    papers: int
    money: int
    noise: int
    """Mails that did not need the person (BRF-014.b)."""


class Today(Model):
    today: date
    weather: Weather
    without_fog: Weather | None
    """With fog, the state the rest is in (BRF-007.e)."""
    cards: list[Card]
    """Most urgent first; the frontend shows three and "and N more"."""
    outlook: list[OutlookItem]
    outlook_more: int
    put_away: PutAway
    events: list[EventLine]
    """Today's events in view, all day first (BRF-020); none: no Today block."""
    update: Update | None
    """A newer version of autodo, under the cards and never one of them (REL-024)."""


class Pressed(Model):
    """The answer of a press: Today as it is now, and whether the press did what it said
    (``False``: a problem is still there, BRF-015.b)."""

    today: Today
    done: bool = True


class AnswerChoice(Model):
    answer: str


class ShowUpdate(Model):
    show: bool
    """``False`` is Not now: not on this user's Today until a newer version; ``True`` its Undo."""


class Later(Model):
    until: Literal["tomorrow", "three_days", "next_week"]


ENDPOINTS = [
    Endpoint("today.get", "GET", "/today", Today, query=AreaQuery),
    Endpoint("today.card", "GET", "/today/cards/{card}", CardDetail),
    Endpoint("today.done", "POST", "/today/cards/{card}/done", Pressed, query=AreaQuery),
    Endpoint(
        "today.answer",
        "POST",
        "/today/cards/{card}/answer",
        Pressed,
        query=AreaQuery,
        body=AnswerChoice,
    ),
    Endpoint(
        "today.later", "POST", "/today/cards/{card}/later", Pressed, query=AreaQuery, body=Later
    ),
    Endpoint(
        "today.not_for_me", "POST", "/today/cards/{card}/not-for-me", Pressed, query=AreaQuery
    ),
    Endpoint(
        "today.not_needed", "POST", "/today/cards/{card}/not-needed", Pressed, query=AreaQuery
    ),
    Endpoint("today.undo", "POST", "/today/cards/{card}/undo", Pressed, query=AreaQuery),
    Endpoint("today.how", "POST", "/today/cards/{card}/how", Wrote),
    Endpoint("today.update", "PUT", "/today/update", Done, body=ShowUpdate),
    Endpoint("today.change", "POST", "/today/cards/{card}/change", Changed, body=Change),
]
