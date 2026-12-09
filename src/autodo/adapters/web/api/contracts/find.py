"""Find or ask (screens.md 7): matches in four groups, an answer with its sources, asked before."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from autodo.adapters.web.api.contracts import AreaQuery, Endpoint, Model
from autodo.adapters.web.api.contracts._common import Link


class FindQuery(Model):
    q: str
    area: int | None = None


class Match(Model):
    id: str
    area: int | None
    kind: Literal["subject", "mail", "papers", "money"]
    title: str
    line: str


class Matches(Model):
    subjects: list[Match]
    mail: list[Match]
    papers: list[Match]
    money: list[Match]
    can_ask: bool
    """Two or more words: offer "Ask me this as a question"."""


class Question(Model):
    question: str
    area: int | None = None


class Answered(Model):
    text: str
    """autodo's answer in prose; it says so when it does not know."""
    known: bool
    sources: list[Link]


class Asked(Model):
    question: str
    at: datetime


class AskedBefore(Model):
    asked: list[Asked]
    tries: list[str]


class Known(Model):
    text: str
    source: str


class Subject(Model):
    id: str
    area: int | None
    name: str
    knows: list[Known]


ENDPOINTS = [
    Endpoint("find.search", "GET", "/find", Matches, query=FindQuery),
    Endpoint("find.ask", "POST", "/find/ask", Answered, body=Question),
    Endpoint("find.asked", "GET", "/find/asked", AskedBefore, query=AreaQuery),
    Endpoint("find.subject", "GET", "/find/subjects/{subject}", Subject),
]
