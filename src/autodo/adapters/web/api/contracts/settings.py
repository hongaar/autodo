"""Settings (screens.md 9): one store, the short list, all settings, and edit as text."""

from __future__ import annotations

from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model

Value = str | int | bool


class Setting(Model):
    key: str
    group: str
    kind: Literal["text", "number", "choice", "switch"]
    value: Value
    default: Value
    choices: list[str]
    low: int | None
    high: int | None
    short: bool
    """On the short list as a sentence."""


class Settings(Model):
    settings: list[Setting]


class NewValue(Model):
    value: Value


class Text(Model):
    text: str


class Problem(Model):
    line: int
    code: str
    suggestion: str | None


class Checked(Model):
    problems: list[Problem]
    changes: int


ENDPOINTS = [
    Endpoint("settings.list", "GET", "/settings", Settings),
    Endpoint("settings.set", "PUT", "/settings/{key}", Setting, body=NewValue),
    Endpoint("settings.reset", "DELETE", "/settings/{key}", Setting),
    Endpoint("settings.text", "GET", "/settings/text", Text),
    Endpoint("settings.check", "POST", "/settings/text/check", Checked, body=Text),
    Endpoint("settings.save", "PUT", "/settings/text", Done, body=Text),
]
