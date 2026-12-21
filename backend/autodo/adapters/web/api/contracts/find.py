"""Find or ask (screens.md 7): matches in four groups, a match opened in place, what autodo knows
about a person or thing, an answer with its sources, and the questions asked before."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from autodo.adapters.web.api.contracts import Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import Fact, Link, Place
from autodo.adapters.web.api.contracts.today import Card

MatchKind = Literal["subject", "mail", "papers", "money"]


class FindQuery(Model):
    q: str = ""
    area: int | None = None
    place: Place | None = None
    """Find in one place only, from the field on Mail, Papers or Money (SRH-014)."""


class Match(Model):
    id: str
    area: int | None
    kind: MatchKind
    title: str
    line: str
    """One short line: a mail's sender, a paper's folder, a payment's description, a subject's
    kind."""
    day: date | None
    amount: Money | None
    """A paper's or a payment's amount; a payment that went out is negative."""


class Group(Model):
    matches: list[Match]
    more: int
    """How many further matches there are in this group."""


class Matches(Model):
    subjects: Group
    mail: Group
    papers: Group
    money: Group
    can_ask: bool
    """Two or more words: offer "Ask me this as a question"."""


class Opened(Model):
    """A mail, paper or payment opened in place: its short version and where it lives (SRH-016)."""

    id: str
    area: int | None
    place: Place
    title: str
    short: str | None
    """The mail's gist or the start of its text; ``None`` when the facts say it all."""
    questions: list[Card]
    """The question cards on Today about it, answered in place (BRF-025)."""
    facts: list[Fact]
    link: Link


class Known(Model):
    id: str
    label: str | None
    """The label of a fact with a well-known key ("Contract end"); ``None`` for a plain fact."""
    text: str
    """The value of a keyed fact, or the plain fact's text."""
    sensitive: bool
    """Shown marked, with ``text`` hidden until the user asks for it (SRH-015)."""


class Subject(Model):
    """What autodo knows about a person or thing (SRH-015)."""

    id: str
    area: int | None
    name: str
    kind: str
    knows: list[Known]
    mail: int
    papers: int
    money: int
    """How many mails, papers and payments are linked to it."""


class Question(Model):
    question: str
    area: int | None = None
    """The area in view; ``None`` (All areas) asks in the default area (design D2)."""


class Step(Model):
    """One step of an answer: a tool it used, what about, and what came of it (CHT-022)."""

    tool: str
    about: str
    summary: str
    """``2 found``, ``proposed``, or why it failed."""
    failed: bool


class Turn(Model):
    """One question of the conversation and its answer (CHT-025)."""

    question: str
    state: Literal["running", "answered", "stopped", "waiting"]
    """``running``: follow it live; ``stopped``: the user stopped it (CHT-024); ``waiting``: no
    model could answer now, ``text`` says why."""
    text: str
    """autodo's answer in prose."""
    known: bool
    """``False`` when autodo said it does not know (CHT-020)."""
    sources: list[Link]
    """Where I got this: only items the answer saw (CHT-018)."""
    steps: list[Step]
    """How I found this, kept with the reply (CHT-022)."""


class Answered(Model):
    id: str
    """The conversation the question started (CHT-017)."""
    area: int | None
    question: str
    """The first question: how Asked before lists it (CHT-019)."""
    turns: list[Turn]


class AskOn(Model):
    question: str


class Asked(Model):
    id: str
    question: str
    at: datetime


class AskedQuery(Model):
    all: bool = False
    """Every chat, for Show all, rather than the 5 most recent (CHT-019)."""


class AskedBefore(Model):
    asked: list[Asked]
    """The user's own chats from Find, newest first: the 5 most recent, or all of them (CHT-019)."""
    more: int
    """How many earlier chats Show all would add."""
    tries: list[str]
    """A few things to try: names of people and things autodo knows."""


ENDPOINTS = [
    Endpoint("find.search", "GET", "/find", Matches, query=FindQuery),
    Endpoint("find.item", "GET", "/find/items/{item}", Opened),
    Endpoint("find.subject", "GET", "/find/subjects/{subject}", Subject),
    Endpoint("find.ask", "POST", "/find/ask", Answered, body=Question),
    Endpoint("find.answer", "GET", "/find/answers/{conversation}", Answered),
    Endpoint("find.ask_on", "POST", "/find/answers/{conversation}/ask", Answered, body=AskOn),
    Endpoint("find.stop", "POST", "/find/answers/{conversation}/stop", Answered),
    Endpoint("find.events", "GET", "/find/answers/{conversation}/events", None),
    Endpoint("find.asked", "GET", "/find/asked", AskedBefore, query=AskedQuery),
]
