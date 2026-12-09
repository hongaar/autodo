"""Today (screens.md 1 and 2): the weather word, the cards, the outlook and put away."""

from __future__ import annotations

from datetime import date
from typing import Literal

from autodo.adapters.web.api.contracts import AreaQuery, Done, Endpoint, Model
from autodo.adapters.web.api.contracts._common import Fact, Link, StampCode

Weather = Literal["clear", "mostly_clear", "cloudy", "rain", "fog"]


class Answer(Model):
    id: str
    label: str
    """An answer on a question card ("Home", "Business"): the person's words, from the data."""


class Card(Model):
    id: str
    area: int | None
    kind: Literal["question", "task", "failure"]
    title: str
    why: str
    due: date | None
    detailed: bool
    """``True`` opens full screen with an arrow button; ``False`` finishes on the card with "How"."""
    detail_label: str | None
    """The arrow button's words ("How to sign"), written by autodo for this card."""
    done_label: str | None
    """The yellow button's words in the card's own words ("I've paid it")."""
    answers: list[Answer]
    stamp: StampCode
    can_later: bool


class Copyable(Model):
    key: str
    value: str


class CardDetail(Model):
    card: Card
    meta: str
    body: str
    facts: list[Fact]
    steps: list[str]
    go: str | None
    """A go-there address outside the app, for the person to open."""
    copy_values: list[Copyable]
    sources: list[Link]


class OutlookItem(Model):
    day: date
    text: str
    link: Link | None


class PutAway(Model):
    mail: int
    papers: int
    money: int


class Today(Model):
    weather: Weather
    cards: list[Card]
    """Most urgent first; the frontend shows three and "and N more"."""
    outlook: list[OutlookItem]
    put_away: PutAway


class AnswerChoice(Model):
    answer: str


class Later(Model):
    until: Literal["tomorrow", "next_week"]


ENDPOINTS = [
    Endpoint("today.get", "GET", "/today", Today, query=AreaQuery),
    Endpoint("today.card", "GET", "/today/cards/{card}", CardDetail),
    Endpoint("today.done", "POST", "/today/cards/{card}/done", Done),
    Endpoint("today.answer", "POST", "/today/cards/{card}/answer", Done, body=AnswerChoice),
    Endpoint("today.later", "POST", "/today/cards/{card}/later", Done, body=Later),
    Endpoint("today.not_for_me", "POST", "/today/cards/{card}/not-for-me", Done),
    Endpoint("today.undo", "POST", "/today/cards/{card}/undo", Done),
]
