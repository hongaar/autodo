"""First run (screens.md 10): five questions, then the first report."""

from __future__ import annotations

from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model

Step = Literal["hello", "name", "mailbox", "backup", "papers", "trust", "report"]


class State(Model):
    step: Step
    name: str | None
    language: Literal["en", "nl"]
    mailbox: bool
    backup: Literal["google_drive", "dropbox", "proton_drive"] | None
    papers: Literal["storage", "folder"] | None
    trust: Literal["ask", "sure", "always"]


class Name(Model):
    name: str
    language: Literal["en", "nl"]


class Papers(Model):
    where: Literal["storage", "folder"]
    path: str | None = None


class TrustChoice(Model):
    trust: Literal["ask", "sure", "always"]


class Skip(Model):
    step: Literal["mailbox", "backup"]


class Report(Model):
    lines: list[str]
    """autodo's first report, read out line by line."""
    weather: Literal["clear", "mostly_clear", "cloudy", "rain", "fog"]


ENDPOINTS = [
    Endpoint("firstrun.state", "GET", "/firstrun", State),
    Endpoint("firstrun.name", "PUT", "/firstrun/name", Done, body=Name),
    Endpoint("firstrun.papers", "PUT", "/firstrun/papers", Done, body=Papers),
    Endpoint("firstrun.trust", "PUT", "/firstrun/trust", Done, body=TrustChoice),
    Endpoint("firstrun.skip", "POST", "/firstrun/skip", Done, body=Skip),
    Endpoint("firstrun.report", "GET", "/firstrun/report", Report),
]
